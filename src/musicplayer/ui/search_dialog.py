from PySide6.QtCore import QObject, QThread, Signal, Slot
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QVBoxLayout,
)

from musicplayer.config import load_config
from musicplayer.library import Library
from musicplayer.paths import duong_deno, duong_ffmpeg
from musicplayer.youtube_source import YouTubeSource, filter_results


def _tao_source_that(library: Library) -> YouTubeSource:
    config = load_config(library.paths)
    return YouTubeSource(
        config["youtube_api_key"],
        duong_ffmpeg(),
        config.get("js_runtimes"),
        duong_deno(),
    )


class YouTubeWorker(QObject):
    """Chi con tim kiem. Viec tai da chuyen sang DownloadManager.

    Tim van can luong rieng vi goi mang: goi thang tren luong giao dien thi
    cua so do va Windows bao Not Responding.

    Hai quy tac cung: khong cham widget (Qt se sap hoac hong ngam tuy hom) va
    khong cham database (ket noi SQLite rang vao luong tao ra no). Chi nhan
    gia tri thuan va chi phat tin hieu.
    """

    ket_qua_tim = Signal(list)
    that_bai = Signal(str, str)

    def __init__(self, source, parent=None):
        super().__init__(parent)
        self.source = source

    @Slot(str)
    def tim(self, query: str) -> None:
        try:
            self.ket_qua_tim.emit(filter_results(self.source.search(query)))
        except Exception as exc:
            self.that_bai.emit("tim_that_bai", str(exc))


class SearchDialog(QDialog):
    """Tim bai roi xep vao hang doi tai.

    Hop thoai nay KHONG tu tai nua. Co hang doi roi ma van giu duong tai rieng
    o day thi du an se co hai duong tai song song, va moi loi phai sua hai cho.
    Tien trinh hien o muc "Dang tai".
    """

    da_xep_hang = Signal()

    # Tin hieu nay la cach DUY NHAT dung de nho worker lam viec.
    # Goi thang self.worker.tim(...) se chay ngay tren luong giao dien du
    # worker da moveToThread - luc do QThread chi la trang tri va cua so van
    # do y nhu cu. Noi qua tin hieu thi Qt tu dung ket noi kieu hang doi.
    yeu_cau_tim = Signal(str)

    def __init__(self, library: Library, parent=None, tao_source=None,
                 xep_hang=None):
        super().__init__(parent)
        self.library = library
        self._xep_hang = xep_hang
        self.setWindowTitle("Thêm nhạc")
        self.resize(520, 420)

        self.o_tim = QLineEdit()
        self.o_tim.setPlaceholderText("Tên bài hát...")
        self.o_tim.returnPressed.connect(self._on_tim)
        self.nut_tim = QPushButton("Tìm")
        self.nut_tim.clicked.connect(self._on_tim)

        hang_tim = QHBoxLayout()
        hang_tim.addWidget(self.o_tim, 1)
        hang_tim.addWidget(self.nut_tim)

        self.danh_sach = QListWidget()
        self.nut_tai = QPushButton("Xếp vào hàng đợi tải")
        self.nut_tai.clicked.connect(self._on_tai)

        self.nhan_trang_thai = QLabel("")
        self.nhan_trang_thai.setObjectName("chu_mo")

        goc = QVBoxLayout(self)
        goc.addLayout(hang_tim)
        goc.addWidget(self.danh_sach, 1)
        goc.addWidget(self.nhan_trang_thai)
        goc.addWidget(self.nut_tai)

        self._ket_qua = []
        nguon = (tao_source or (lambda: _tao_source_that(library)))()
        self.luong = QThread(self)
        self.worker = YouTubeWorker(nguon)
        self.worker.moveToThread(self.luong)
        self.worker.ket_qua_tim.connect(self._on_co_ket_qua)
        self.worker.that_bai.connect(self._on_that_bai)
        # Noi qua tin hieu de ham chay o luong worker, khong phai luong giao dien.
        self.yeu_cau_tim.connect(self.worker.tim)
        self.luong.start()

    def _on_tim(self) -> None:
        chu = self.o_tim.text().strip()
        if not chu:
            return
        self.danh_sach.clear()
        self.nhan_trang_thai.setText("Đang tìm...")
        self.yeu_cau_tim.emit(chu)

    def _on_co_ket_qua(self, ket_qua: list) -> None:
        self._ket_qua = ket_qua
        self.danh_sach.clear()
        for r in ket_qua:
            phut, giay = divmod(r.duration_sec, 60)
            self.danh_sach.addItem(
                f"{r.title} — {r.channel} [{phut}:{giay:02d}] {r.view_count:,} lượt xem"
            )
        self.nhan_trang_thai.setText(f"{len(ket_qua)} kết quả")

    def _on_tai(self) -> None:
        hang = self.danh_sach.currentRow()
        if not 0 <= hang < len(self._ket_qua):
            return
        chon = self._ket_qua[hang]
        if self._xep_hang is None or not self._xep_hang(chon.video_id, chon.title):
            self.nhan_trang_thai.setText("Bài này đã có trong thư viện hoặc hàng đợi.")
            return
        self.nhan_trang_thai.setText(f"Đã xếp hàng: {chon.title}")
        self.da_xep_hang.emit()

    def _on_that_bai(self, ma_loi: str, thong_bao: str) -> None:
        self.nhan_trang_thai.setText(f"Thất bại [{ma_loi}]: {thong_bao[:120]}")

    def closeEvent(self, event) -> None:
        self.luong.quit()
        self.luong.wait(2000)
        super().closeEvent(event)
