import logging
import shutil

from PySide6.QtCore import QObject, QThread, QTimer, Signal, Slot

from musicplayer.config import load_config
from musicplayer.library import Library, NewTrack
from musicplayer.queue_store import QueueStore
from musicplayer.youtube_source import FATAL_ERRORS, DownloadFailed

log = logging.getLogger("musicplayer.downloader")


class TaiWorker(QObject):
    """Tai mot bai o luong rieng.

    Hai quy tac cung, lop nay KHONG duoc pham:

    1. Khong cham database. Ket noi SQLite bi rang vao luong tao ra no, dung
       o luong khac se nem ProgrammingError.
    2. Khong cham widget. Vi pham thi Qt sap hoac hong ngam tuy hom.

    Vi ca hai ly do do, lop nay chi nhan gia tri thuan va chi phat tin hieu.
    """

    xong = Signal(int, object)
    hong = Signal(int, str, str)
    tien_trinh = Signal(int, int)

    def __init__(self, source, music_dir, covers_dir, clients, parent=None):
        super().__init__(parent)
        self.source = source
        self.music_dir = music_dir
        self.covers_dir = covers_dir
        self.clients = clients

    @Slot(int, str)
    def tai(self, muc_id: int, video_id: str) -> None:
        def bao_tien_trinh(d: dict) -> None:
            if d.get("status") != "downloading":
                return
            tong = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            da = d.get("downloaded_bytes") or 0
            if tong:
                self.tien_trinh.emit(muc_id, int(da * 100 / tong))

        try:
            ket_qua = self.source.download(
                video_id,
                self.music_dir,
                self.covers_dir,
                self.clients,
                [bao_tien_trinh],
            )
        except DownloadFailed as exc:
            self.hong.emit(muc_id, exc.error_code, exc.message)
            return
        except Exception as exc:
            self.hong.emit(muc_id, "khong_ro", str(exc))
            return
        self.xong.emit(muc_id, ket_qua)


class DownloadManager(QObject):
    """Dieu phoi hang doi tai.

    Song o luong chinh va la NOI DUY NHAT ghi vao QueueStore lan Library.
    Worker xong viec thi phat tin hieu, manager moi ghi.
    """

    SO_SONG_SONG = 2
    SO_LAN_THU = 3
    NGHI_KHI_429_GIAY = 300

    hang_doi_doi = Signal()
    # Signal(int, int) chu khong phai "qlonglong": hai gia tri nay la ma muc va
    # phan tram, khong phai mili giay. Khai bao lech kieu voi TaiWorker.tien_trinh
    # se lam Qt tu choi noi tin hieu sang tin hieu.
    tien_trinh = Signal(int, int)
    tai_xong = Signal(object)
    tam_dung = Signal(int)

    def __init__(
        self, library: Library, queue_store: QueueStore, tao_source, parent=None
    ):
        super().__init__(parent)
        self.library = library
        self.queue_store = queue_store
        self._tao_source = tao_source
        self._dang_chay: dict[int, tuple[QThread, TaiWorker]] = {}
        self._tam_dung_toi = None

        self._dong_ho = QTimer(self)
        self._dong_ho.timeout.connect(self.dieu_phoi)

    def bat_dau(self) -> None:
        # Don file tai do con sot trong music/.tmp tu phien truoc tat dot ngot.
        shutil.rmtree(self.library.paths.music_dir / ".tmp", ignore_errors=True)
        so_don = self.queue_store.don_dang_tai_mo_coi()
        if so_don:
            log.info("Don %d ban ghi mac ket o downloading", so_don)
        self._dong_ho.start(2000)
        self.dieu_phoi()

    def dung(self) -> None:
        self._dong_ho.stop()
        for luong, _ in list(self._dang_chay.values()):
            luong.quit()
            luong.wait(2000)
        self._dang_chay.clear()

    def dang_tam_dung(self) -> bool:
        return self._tam_dung_toi is not None

    def them_tra_id(self, video_id: str, title_hint: str) -> int | None:
        if self.library.exists(video_id):
            log.info("Bo qua %s: da co trong thu vien", video_id)
            return None
        muc_id = self.queue_store.them(video_id, title_hint)
        if muc_id is not None:
            log.info("Xep hang %s (%s)", video_id, title_hint)
            self.hang_doi_doi.emit()
        return muc_id

    def them(self, video_id: str, title_hint: str) -> bool:
        return self.them_tra_id(video_id, title_hint) is not None

    def them_nhieu(self, muc: list[tuple[str, str]]) -> tuple[int, int]:
        """Xep ca loat. Tra ve (so da xep, so bo qua).

        Bo qua bai da co trong thu vien va bai dang cho hoac dang tai. Lo trung
        nhau trong cung danh sach cung duoc xu ly: bai thu hai bi QueueStore
        tu choi vi bai thu nhat da vao hang. Phat tin hieu mot lan thay vi
        moi bai, de giao dien khong nhay lien tuc khi xep 100 bai.
        """
        da_xep = 0
        for video_id, title_hint in muc:
            if self.library.exists(video_id):
                continue
            if self.queue_store.them(video_id, title_hint) is not None:
                da_xep += 1
        if da_xep:
            log.info("Xep hang loat %d bai", da_xep)
            self.hang_doi_doi.emit()
        return da_xep, len(muc) - da_xep

    def thu_lai(self, muc_id: int) -> None:
        self.queue_store.thu_lai(muc_id)
        self.hang_doi_doi.emit()
        if self._dong_ho.isActive():
            self.dieu_phoi()

    def thu_lai_tat_ca_loi(self) -> int:
        so = self.queue_store.thu_lai_tat_ca_loi()
        if so:
            self.hang_doi_doi.emit()
            if self._dong_ho.isActive():
                self.dieu_phoi()
        return so

    def xoa(self, muc_id: int) -> None:
        self.queue_store.xoa(muc_id)
        self.hang_doi_doi.emit()

    def xoa_da_xong(self) -> int:
        so = self.queue_store.xoa_da_xong()
        if so:
            self.hang_doi_doi.emit()
        return so

    def _het_tam_dung(self) -> None:
        self._tam_dung_toi = None
        log.info("Het tam dung, chay tiep hang doi")
        self.dieu_phoi()

    def dieu_phoi(self) -> None:
        if self.dang_tam_dung():
            return
        con_cho = self.SO_SONG_SONG - len(self._dang_chay)
        if con_cho <= 0:
            return

        config = load_config(self.library.paths)
        for muc in self.queue_store.lay_cho_xu_ly(con_cho):
            luong = QThread(self)
            worker = TaiWorker(
                self._tao_source(),
                self.library.paths.music_dir,
                self.library.paths.covers_dir,
                config["player_clients"],
            )
            worker.moveToThread(luong)
            worker.xong.connect(self._on_xong)
            worker.hong.connect(self._on_hong)
            worker.tien_trinh.connect(self.tien_trinh)
            # QThread.started phat ra TRONG luong moi, nen lambda noi truc tiep
            # vao no se chay o luong worker chu khong phai luong chinh. Day la
            # ngoai le duy nhat cho quy tac "goi thang thi chay o luong goi" -
            # va no dung chinh vi ly do do.
            luong.started.connect(lambda w=worker, m=muc: w.tai(m.id, m.video_id))
            self._dang_chay[muc.id] = (luong, worker)
            log.info("Bat dau tai %s (lan thu %d)", muc.video_id, muc.attempts + 1)
            luong.start()
        self.hang_doi_doi.emit()

    def _don_luong(self, muc_id: int) -> None:
        cap = self._dang_chay.pop(muc_id, None)
        if cap is None:
            return
        luong, _ = cap
        luong.quit()
        luong.wait(2000)

    @Slot(int, object)
    def _on_xong(self, muc_id: int, ket_qua) -> None:
        self._don_luong(muc_id)
        try:
            self.library.add(
                NewTrack(
                    video_id=ket_qua.video_id,
                    title=ket_qua.title,
                    artist=ket_qua.artist,
                    duration_sec=ket_qua.duration_sec,
                    file_path=str(
                        ket_qua.file_path.relative_to(self.library.paths.music_dir)
                    ),
                    cover_path=ket_qua.cover_path.name if ket_qua.cover_path else None,
                    source="queue",
                )
            )
        except ValueError:
            pass  # da co trong thu vien
        self.queue_store.danh_dau_xong(muc_id)
        log.info("Tai xong %s", ket_qua.video_id)
        self.tai_xong.emit(ket_qua)
        self.hang_doi_doi.emit()
        self.dieu_phoi()

    @Slot(int, str, str)
    def _on_hong(self, muc_id: int, ma_loi: str, thong_bao: str) -> None:
        self._don_luong(muc_id)
        log.warning("Tai hong muc %d: %s - %s", muc_id, ma_loi, thong_bao[:200])

        if ma_loi == "rate_limited":
            # 429 khong tinh la mot lan thu: do khong phai loi cua bai hat ma
            # la ca hang doi bi chan. Tinh vao attempts se giet oan dung ba
            # bai xui xeo gap no dau tien.
            self.queue_store.tra_ve_cho(muc_id, tang_attempts=False)
            self._tam_dung_toi = True
            QTimer.singleShot(self.NGHI_KHI_429_GIAY * 1000, self._het_tam_dung)
            self.tam_dung.emit(self.NGHI_KHI_429_GIAY)
            self.hang_doi_doi.emit()
            return

        if ma_loi in FATAL_ERRORS:
            self.queue_store.danh_dau_that_bai(muc_id, ma_loi, thong_bao)
            self.hang_doi_doi.emit()
            return

        muc = next((m for m in self.queue_store.tat_ca() if m.id == muc_id), None)
        da_thu = (muc.attempts if muc else 0) + 1
        if da_thu >= self.SO_LAN_THU:
            self.queue_store.danh_dau_that_bai(muc_id, ma_loi, thong_bao)
        else:
            self.queue_store.tra_ve_cho(muc_id)
        self.hang_doi_doi.emit()
        self.dieu_phoi()
