from pathlib import Path

from PySide6.QtCore import QObject, QThread, Signal, Slot
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
)

from musicplayer.config import load_config
from musicplayer.library import Library, NewTrack
from musicplayer.youtube_source import DownloadFailed, YouTubeSource, filter_results


def _tao_source_that(library: Library) -> YouTubeSource:
    config = load_config(library.paths)
    return YouTubeSource(
        config["youtube_api_key"], Path("ffmpeg"), config.get("js_runtimes")
    )


class YouTubeWorker(QObject):
    """Chay tim va tai o luong rieng.

    yt-dlp chan luong: tai mot bai mat vai giay toi vai phut, goi API tim kiem
    mat khoang mot giay. Goi thang tren luong giao dien thi cua so do va
    Windows bao Not Responding.

    Hai quy tac cung, lop nay KHONG duoc pham:

    1. Khong cham vao bat ky widget nao. Vi pham thi Qt sap hoac hong ngam tuy
       hom, va loai loi do rat kho lan ra.
    2. Khong cham vao Library. Ket noi SQLite bi rang vao luong tao ra no, dung
       o luong khac se nem ProgrammingError. Worker chi tai ve roi phat
       DownloadResult; ghi vao thu vien la viec cua luong chinh.

    Vi ca hai ly do do, lop nay chi nhan gia tri thuan va chi phat tin hieu.
    """

    ket_qua_tim = Signal(list)
    tien_trinh = Signal(int)
    tai_xong = Signal(object)
    that_bai = Signal(str, str)

    def __init__(
        self,
        source,
        music_dir: Path,
        covers_dir: Path,
        clients: list[str],
        parent=None,
    ):
        super().__init__(parent)
        self.source = source
        self.music_dir = music_dir
        self.covers_dir = covers_dir
        self.clients = clients

    @Slot(str)
    def tim(self, query: str) -> None:
        try:
            self.ket_qua_tim.emit(filter_results(self.source.search(query)))
        except Exception as exc:
            self.that_bai.emit("tim_that_bai", str(exc))

    def _bao_tien_trinh(self, d: dict) -> None:
        if d.get("status") != "downloading":
            return
        tong = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
        da = d.get("downloaded_bytes") or 0
        if tong:
            self.tien_trinh.emit(int(da * 100 / tong))

    @Slot(str)
    def tai(self, video_id: str) -> None:
        try:
            ket_qua = self.source.download(
                video_id,
                self.music_dir,
                self.covers_dir,
                self.clients,
                [self._bao_tien_trinh],
            )
        except DownloadFailed as exc:
            self.that_bai.emit(exc.error_code, exc.message)
            return
        except Exception as exc:
            self.that_bai.emit("khong_ro", str(exc))
            return

        self.tien_trinh.emit(100)
        self.tai_xong.emit(ket_qua)


class SearchDialog(QDialog):
    da_them = Signal()

    # Hai tin hieu nay la cach DUY NHAT dung de nho worker lam viec.
    # Goi thang self.worker.tim(...) se chay ngay tren luong giao dien du
    # worker da moveToThread - luc do QThread chi la trang tri va cua so van
    # do y nhu cu. Noi qua tin hieu thi Qt tu dung ket noi kieu hang doi va
    # ham that su chay o luong worker.
    yeu_cau_tim = Signal(str)
    yeu_cau_tai = Signal(str)

    def __init__(self, library: Library, parent=None, tao_source=None):
        super().__init__(parent)
        self.library = library
        self.setWindowTitle("Them nhac")
        self.resize(520, 420)

        self.o_tim = QLineEdit()
        self.o_tim.setPlaceholderText("Ten bai hat...")
        self.o_tim.returnPressed.connect(self._on_tim)
        self.nut_tim = QPushButton("Tim")
        self.nut_tim.clicked.connect(self._on_tim)

        hang_tim = QHBoxLayout()
        hang_tim.addWidget(self.o_tim, 1)
        hang_tim.addWidget(self.nut_tim)

        self.danh_sach = QListWidget()
        self.nut_tai = QPushButton("Tai bai da chon")
        self.nut_tai.clicked.connect(self._on_tai)

        self.thanh_tien_trinh = QProgressBar()
        self.thanh_tien_trinh.setRange(0, 100)
        self.thanh_tien_trinh.setValue(0)
        self.thanh_tien_trinh.hide()

        self.nhan_trang_thai = QLabel("")
        self.nhan_trang_thai.setObjectName("chu_mo")

        goc = QVBoxLayout(self)
        goc.addLayout(hang_tim)
        goc.addWidget(self.danh_sach, 1)
        goc.addWidget(self.thanh_tien_trinh)
        goc.addWidget(self.nhan_trang_thai)
        goc.addWidget(self.nut_tai)

        self._ket_qua = []
        config = load_config(library.paths)
        nguon = (tao_source or (lambda: _tao_source_that(library)))()
        self.luong = QThread(self)
        self.worker = YouTubeWorker(
            nguon,
            library.paths.music_dir,
            library.paths.covers_dir,
            config["player_clients"],
        )
        self.worker.moveToThread(self.luong)
        self.worker.ket_qua_tim.connect(self._on_co_ket_qua)
        self.worker.tien_trinh.connect(self._on_tien_trinh)
        self.worker.tai_xong.connect(self._on_tai_xong)
        self.worker.that_bai.connect(self._on_that_bai)
        # Noi qua tin hieu de ham chay o luong worker, khong phai luong giao dien.
        self.yeu_cau_tim.connect(self.worker.tim)
        self.yeu_cau_tai.connect(self.worker.tai)
        self.luong.start()

    def _on_tim(self) -> None:
        chu = self.o_tim.text().strip()
        if not chu:
            return
        self.danh_sach.clear()
        self.nhan_trang_thai.setText("Dang tim...")
        self.yeu_cau_tim.emit(chu)

    def _on_co_ket_qua(self, ket_qua: list) -> None:
        self._ket_qua = ket_qua
        self.danh_sach.clear()
        for r in ket_qua:
            phut, giay = divmod(r.duration_sec, 60)
            self.danh_sach.addItem(
                f"{r.title} - {r.channel} [{phut}:{giay:02d}] {r.view_count:,} luot xem"
            )
        self.nhan_trang_thai.setText(f"{len(ket_qua)} ket qua")

    def _on_tai(self) -> None:
        hang = self.danh_sach.currentRow()
        if not 0 <= hang < len(self._ket_qua):
            return
        chon = self._ket_qua[hang]
        if self.library.exists(chon.video_id):
            self.nhan_trang_thai.setText("Bai nay da co trong thu vien.")
            return
        self.thanh_tien_trinh.setValue(0)
        self.thanh_tien_trinh.show()
        self.nhan_trang_thai.setText(f"Dang tai {chon.title}...")
        self.nut_tai.setEnabled(False)
        self.yeu_cau_tai.emit(chon.video_id)

    def _on_tien_trinh(self, phan_tram: int) -> None:
        self.thanh_tien_trinh.setValue(phan_tram)

    def _on_tai_xong(self, ket_qua) -> None:
        # Ghi vao thu vien o day, tren luong chinh. Ket noi SQLite bi rang vao
        # luong tao ra no nen worker khong duoc lam viec nay.
        self.nut_tai.setEnabled(True)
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
                    source="search",
                )
            )
        except ValueError:
            pass  # da co trong thu vien
        self.nhan_trang_thai.setText(f"Da them: {ket_qua.artist} - {ket_qua.title}")
        self.da_them.emit()

    def _on_that_bai(self, ma_loi: str, thong_bao: str) -> None:
        self.thanh_tien_trinh.hide()
        self.nut_tai.setEnabled(True)
        self.nhan_trang_thai.setText(f"That bai [{ma_loi}]: {thong_bao[:120]}")

    def closeEvent(self, event) -> None:
        self.luong.quit()
        self.luong.wait(2000)
        super().closeEvent(event)
