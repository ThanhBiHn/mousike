import logging
import shutil
import time

from PySide6.QtCore import QObject, QThread, QTimer, Signal, Slot

from musicplayer.config import load_config
from musicplayer.library import Library, NewTrack
from musicplayer.queue_store import QueueStore
from musicplayer.url_parse import ma_video_nguon_ngoai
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

    def __init__(
        self,
        source,
        music_dir,
        covers_dir,
        clients,
        parent=None,
        muc_id: int | None = None,
        video_id: str | None = None,
    ):
        super().__init__(parent)
        self.source = source
        self.music_dir = music_dir
        self.covers_dir = covers_dir
        self.clients = clients
        self._muc_id = muc_id
        self._video_id = video_id
        self._da_huy = False

    def huy(self) -> None:
        self._da_huy = True

    @Slot()
    def chay(self) -> None:
        if self._muc_id is not None and self._video_id is not None:
            self.tai(self._muc_id, self._video_id)

    @Slot(int, str)
    def tai(self, muc_id: int, video_id: str) -> None:
        phan_tram_cu = -1
        lan_gui_cu = -1.0

        def bao_tien_trinh(d: dict) -> None:
            nonlocal phan_tram_cu, lan_gui_cu
            if self._da_huy:
                raise DownloadFailed(video_id, "da_huy", "Da huy boi nguoi dung")
            if d.get("status") != "downloading":
                return
            tong = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            da = d.get("downloaded_bytes") or 0
            if not tong:
                return
            pt = max(0, min(100, int(da * 100 / tong)))
            if pt == phan_tram_cu:
                return
            # Giam tan suat ban tin hieu ve UI de tranh nghen luong chinh khi
            # yt-dlp goi progress hook hang chuc lan moi giay.
            bay_gio = time.monotonic()
            if pt not in (0, 100) and bay_gio - lan_gui_cu < 0.15:
                return
            phan_tram_cu = pt
            lan_gui_cu = bay_gio
            self.tien_trinh.emit(muc_id, pt)

        try:
            ket_qua = self.source.download(
                video_id,
                self.music_dir,
                self.covers_dir,
                self.clients,
                [bao_tien_trinh],
            )
        except DownloadFailed as exc:
            if exc.error_code == "da_huy" or self._da_huy:
                return
            self.hong.emit(muc_id, exc.error_code, exc.message)
            return
        except Exception as exc:
            if self._da_huy:
                return
            self.hong.emit(muc_id, "khong_ro", str(exc))
            return
        if not self._da_huy:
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
    tam_dung_thu_cong_doi = Signal(bool)

    def __init__(
        self, library: Library, queue_store: QueueStore, tao_source, parent=None
    ):
        super().__init__(parent)
        self.library = library
        self.queue_store = queue_store
        self._tao_source = tao_source
        self._dang_chay: dict[int, tuple[QThread, TaiWorker]] = {}
        self._luong_dang_don: dict[int, tuple[QThread, TaiWorker]] = {}
        self._tam_dung_toi = None
        self._tam_dung_thu_cong = False
        self._da_dung = False

        self._dong_ho = QTimer(self)
        self._dong_ho.timeout.connect(self.dieu_phoi)

    def bat_dau(self) -> None:
        self._da_dung = False
        # Don file tai do con sot trong music/.tmp tu phien truoc tat dot ngot.
        shutil.rmtree(self.library.paths.music_dir / ".tmp", ignore_errors=True)
        so_don = self.queue_store.don_dang_tai_mo_coi()
        if so_don:
            log.info("Don %d ban ghi mac ket o downloading", so_don)
        # Chi giu timer 10s lam luoi an toan; viec dieu phoi chinh chay theo su kien.
        self._dong_ho.start(10000)
        self.dieu_phoi()

    def dung(self) -> None:
        self._da_dung = True
        self._dong_ho.stop()
        cac_cap = list(self._dang_chay.values()) + list(self._luong_dang_don.values())
        self._dang_chay.clear()
        self._luong_dang_don.clear()
        for luong, worker in cac_cap:
            luong.quit()
            luong.wait(2000)
            worker.deleteLater()
            luong.deleteLater()

    def dang_tam_dung(self) -> bool:
        return self._tam_dung_toi is not None or self._tam_dung_thu_cong

    def dang_tam_dung_thu_cong(self) -> bool:
        return self._tam_dung_thu_cong

    def dat_tam_dung_thu_cong(self, bat: bool) -> None:
        moi = bool(bat)
        if moi == self._tam_dung_thu_cong:
            return
        self._tam_dung_thu_cong = moi
        self.tam_dung_thu_cong_doi.emit(moi)
        if not moi and self._dong_ho.isActive():
            self.dieu_phoi()

    def doi_tam_dung(self) -> bool:
        self.dat_tam_dung_thu_cong(not self._tam_dung_thu_cong)
        return self._tam_dung_thu_cong

    @staticmethod
    def _ma_trong_thu_vien(video_id: str) -> str:
        if video_id.startswith(("http://", "https://")):
            return ma_video_nguon_ngoai(video_id)
        return video_id

    def them_tra_id(self, video_id: str, title_hint: str) -> int | None:
        if self.library.exists(self._ma_trong_thu_vien(video_id)):
            log.info("Bo qua %s: da co trong thu vien", video_id)
            return None
        muc_id = self.queue_store.them(video_id, title_hint)
        if muc_id is not None:
            log.info("Xep hang %s (%s)", video_id, title_hint)
            self.hang_doi_doi.emit()
            if self._dong_ho.isActive():
                self.dieu_phoi()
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
        if not muc:
            return 0, 0
        da_co = self.library.tat_ca_video_id()
        can_them = [
            (vid, hint)
            for vid, hint in muc
            if self._ma_trong_thu_vien(vid) not in da_co
        ]
        da_xep = self.queue_store.them_nhieu(can_them)
        if da_xep:
            log.info("Xep hang loat %d bai", da_xep)
            self.hang_doi_doi.emit()
            if self._dong_ho.isActive():
                self.dieu_phoi()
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
        cap = self._dang_chay.get(muc_id)
        if cap is not None:
            _, worker = cap
            worker.huy()
            # Ngat tin hieu truoc khi don de bai vua bi huy khong bao xong/hong muot.
            for tin_hieu, khe in (
                (worker.xong, self._on_xong),
                (worker.hong, self._on_hong),
                (worker.tien_trinh, self.tien_trinh),
            ):
                try:
                    tin_hieu.disconnect(khe)
                except (RuntimeError, TypeError):
                    pass
            self._don_luong(muc_id)
        self.queue_store.xoa(muc_id)
        self.hang_doi_doi.emit()
        if cap is not None and self._dong_ho.isActive():
            self.dieu_phoi()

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
        if self._da_dung or self.dang_tam_dung():
            return
        con_cho = self.SO_SONG_SONG - len(self._dang_chay)
        if con_cho <= 0:
            return

        muc_moi = self.queue_store.lay_cho_xu_ly(con_cho)
        if not muc_moi:
            return

        config = load_config(self.library.paths)
        for muc in muc_moi:
            luong = QThread(self)
            worker = TaiWorker(
                self._tao_source(),
                self.library.paths.music_dir,
                self.library.paths.covers_dir,
                config["player_clients"],
                muc_id=muc.id,
                video_id=muc.video_id,
            )
            worker.moveToThread(luong)
            worker.xong.connect(self._on_xong)
            worker.hong.connect(self._on_hong)
            worker.tien_trinh.connect(self.tien_trinh)
            # Noi thang vao slot chay() cua worker (da moveToThread) de code
            # tai nam tren luong worker, khong phai luong giao dien.
            luong.started.connect(worker.chay)
            self._dang_chay[muc.id] = (luong, worker)
            log.info("Bat dau tai %s (lan thu %d)", muc.video_id, muc.attempts + 1)
            luong.start()
        self.hang_doi_doi.emit()

    def _don_luong(self, muc_id: int) -> None:
        cap = self._dang_chay.pop(muc_id, None)
        if cap is None:
            return
        luong, _ = cap
        khoa = id(luong)
        self._luong_dang_don[khoa] = cap
        luong.finished.connect(self._on_luong_dung_xong)
        luong.quit()
        # Khong goi luong.wait() tren luong chinh de tranh giat UI luc bai vua
        # xong; neu luong da dung han roi thi don ngay.
        if not luong.isRunning():
            cap_da_pop = self._luong_dang_don.pop(khoa, None)
            if cap_da_pop is not None:
                cap_da_pop[1].deleteLater()
                cap_da_pop[0].deleteLater()

    @Slot()
    def _on_luong_dung_xong(self) -> None:
        luong = self.sender()
        if luong is None:
            return
        cap = self._luong_dang_don.pop(id(luong), None)
        if cap is None:
            return
        cap[1].deleteLater()
        cap[0].deleteLater()

    @Slot(int, object)
    def _on_xong(self, muc_id: int, ket_qua) -> None:
        if self._da_dung:
            return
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
        if self._da_dung:
            return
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
