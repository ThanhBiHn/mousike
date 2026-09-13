from PySide6.QtCore import (
    QAbstractListModel,
    QModelIndex,
    QObject,
    QSize,
    Qt,
    QThread,
    Signal,
    Slot,
)
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListView,
    QPushButton,
    QStackedWidget,
    QStyle,
    QStyledItemDelegate,
    QVBoxLayout,
    QWidget,
)

from musicplayer.config import load_config
from musicplayer.library import Library
from musicplayer.paths import duong_deno, duong_ffmpeg
from musicplayer.ui.empty_state import TrangThaiRong
from musicplayer.ui.row import DuLieuDong, ve_dong
from musicplayer.ui.theme import SO_DO
from musicplayer.youtube_source import YouTubeSource, filter_results

VAI_TRO_KET_QUA = Qt.ItemDataRole.UserRole + 1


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
        # Nhan duoc ca mot nguon san co lan mot ham dung nguon. Dung ham thi
        # nguon chi duoc dung o lan tim dau tien, VA dung tren luong nay chu
        # khong phai luong giao dien.
        #
        # Ly do: YouTubeSource goi build() cua googleapiclient, thu nay cham
        # sau. Dung no ngay trong __init__ cua trang lam cua so chinh khong mo
        # duoc khi khong co mang - da xay ra that, ca bo test dung 94 giay roi
        # do hang loat voi google.auth.exceptions.
        self._tao_source = source if callable(source) else (lambda: source)
        self.source = None if callable(source) else source

    def _lay_source(self):
        if self.source is None:
            self.source = self._tao_source()
        return self.source

    @Slot(str)
    def tim(self, query: str) -> None:
        try:
            self.ket_qua_tim.emit(filter_results(self._lay_source().search(query)))
        except Exception as exc:
            self.that_bai.emit("tim_that_bai", str(exc))


class _ModelKetQua(QAbstractListModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._ket_qua: list = []

    def rowCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._ket_qua)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not 0 <= index.row() < len(self._ket_qua):
            return None
        r = self._ket_qua[index.row()]
        if role == VAI_TRO_KET_QUA:
            return r
        if role == Qt.ItemDataRole.DisplayRole:
            return f"{r.title} - {r.channel}"
        return None

    def dat_ket_qua(self, ket_qua: list) -> None:
        self.beginResetModel()
        self._ket_qua = list(ket_qua)
        self.endResetModel()

    def ket_qua_tai(self, hang: int):
        if not 0 <= hang < len(self._ket_qua):
            return None
        return self._ket_qua[hang]


class _DelegateKetQua(QStyledItemDelegate):
    def sizeHint(self, option, index) -> QSize:
        return QSize(0, SO_DO["dong_cao"])

    def paint(self, painter, option, index) -> None:
        r = index.data(VAI_TRO_KET_QUA)
        if r is None:
            return
        phut, giay = divmod(r.duration_sec, 60)
        ve_dong(
            painter,
            option.rect,
            DuLieuDong(
                ten=r.title,
                phu=f"{r.channel} · {r.view_count:,} lượt xem",
                chu_phai=f"{phut}:{giay:02d}",
                chu_dau=(r.title or "?")[:1].upper(),
            ),
            di_qua=bool(option.state & QStyle.StateFlag.State_MouseOver),
            dang_chon=bool(option.state & QStyle.StateFlag.State_Selected),
        )


class SearchPage(QWidget):
    """Tim bai roi xep vao hang doi tai.

    Trang nay KHONG tu tai. Co hang doi roi ma van giu duong tai rieng o day
    thi du an se co hai duong tai song song, va moi loi phai sua hai cho.
    Tien trinh hien o muc "Dang tai".

    Truoc ban nay day la QDialog, nen Windows cap cho no mot thanh tieu de
    rieng - hai lop chrome long nhau trong cung mot app. Thanh trang thi khong.
    """

    da_xep_hang = Signal()

    # Tin hieu nay la cach DUY NHAT dung de nho worker lam viec.
    # Goi thang self.worker.tim(...) se chay ngay tren luong giao dien du
    # worker da moveToThread - luc do QThread chi la trang tri va cua so van
    # do y nhu cu. Noi qua tin hieu thi Qt tu dung ket noi kieu hang doi.
    yeu_cau_tim = Signal(str)

    def __init__(self, library: Library, parent=None, tao_source=None, xep_hang=None):
        super().__init__(parent)
        self.library = library
        self._xep_hang = xep_hang

        self.o_tim = QLineEdit()
        self.o_tim.setPlaceholderText("Tên bài hát...")
        self.o_tim.returnPressed.connect(self._on_tim)
        self.nut_tim = QPushButton("Tìm")
        self.nut_tim.setObjectName("nut_chinh")
        self.nut_tim.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_tim.clicked.connect(self._on_tim)

        hang_tim = QHBoxLayout()
        hang_tim.setContentsMargins(0, 0, 0, 0)
        hang_tim.setSpacing(SO_DO["le_nho"])
        hang_tim.addWidget(self.o_tim, 1)
        hang_tim.addWidget(self.nut_tim)

        self.danh_sach = QListView()
        self._model = _ModelKetQua()
        self.danh_sach.setModel(self._model)
        self.danh_sach.setItemDelegate(_DelegateKetQua(self))
        self.danh_sach.setMouseTracking(True)
        self.danh_sach.setSelectionMode(QListView.SelectionMode.SingleSelection)
        self.danh_sach.setVerticalScrollMode(QListView.ScrollMode.ScrollPerPixel)
        self.danh_sach.doubleClicked.connect(lambda _i: self._on_tai())

        self.rong = TrangThaiRong(
            "Gõ tên bài hát rồi Enter", "Kết quả sẽ hiện ở đây"
        )
        self.chong = QStackedWidget()
        self.chong.addWidget(self.danh_sach)
        self.chong.addWidget(self.rong)
        self.chong.setCurrentWidget(self.rong)

        self.nut_tai = QPushButton("Xếp vào hàng đợi tải")
        self.nut_tai.setObjectName("nut_chinh")
        self.nut_tai.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_tai.clicked.connect(self._on_tai)

        self.nhan_trang_thai = QLabel("")
        self.nhan_trang_thai.setObjectName("chu_mo")

        hang_duoi = QHBoxLayout()
        hang_duoi.setContentsMargins(0, 0, 0, 0)
        hang_duoi.addWidget(self.nhan_trang_thai, 1)
        hang_duoi.addWidget(self.nut_tai)

        goc = QVBoxLayout(self)
        goc.setContentsMargins(0, 0, 0, 0)
        goc.setSpacing(SO_DO["le"])
        goc.addLayout(hang_tim)
        goc.addWidget(self.chong, 1)
        goc.addLayout(hang_duoi)

        # Truyen HAM dung nguon, khong truyen nguon da dung san: xem ghi chu
        # trong YouTubeWorker.__init__.
        self._tao_source = tao_source or (lambda: _tao_source_that(library))
        self.luong: QThread | None = None
        self.worker: YouTubeWorker | None = None

    def _dam_bao_luong(self) -> None:
        """Dung luong o lan tim dau tien, khong dung trong __init__.

        Trang nay nam san trong cua so chinh nen no duoc dung moi lan mo cua
        so - ke ca khi nguoi dung khong bao gio tim gi. Dung luong ngay tu dau
        thi moi cua so de mot QThread khong ai dung, va khi widget bi thu gom
        thi Qt xoa QThread dang chay: treo cung.

        Da xay ra that - mot test dung hai MainWindow lien tiep treo vinh vien.
        """
        if self.luong is not None:
            return
        self.luong = QThread(self)
        self.worker = YouTubeWorker(self._tao_source)
        self.worker.moveToThread(self.luong)
        self.worker.ket_qua_tim.connect(self._on_co_ket_qua)
        self.worker.that_bai.connect(self._on_that_bai)
        # Noi qua tin hieu de ham chay o luong worker, khong phai luong giao dien.
        self.yeu_cau_tim.connect(self.worker.tim)
        self.luong.start()

    @property
    def _ket_qua(self) -> list:
        return self._model._ket_qua

    def _cap_nhat_rong(self, da_tim: bool) -> None:
        if self._model.rowCount():
            self.chong.setCurrentWidget(self.danh_sach)
            return
        if da_tim:
            self.rong.dat_chu("Không tìm thấy kết quả nào", "Thử từ khoá khác")
        else:
            self.rong.dat_chu("Gõ tên bài hát rồi Enter", "Kết quả sẽ hiện ở đây")
        self.chong.setCurrentWidget(self.rong)

    def _on_tim(self) -> None:
        chu = self.o_tim.text().strip()
        if not chu:
            return
        self._dam_bao_luong()
        self._model.dat_ket_qua([])
        self.rong.dat_chu("Đang tìm...", chu)
        self.chong.setCurrentWidget(self.rong)
        self.nhan_trang_thai.setText("Đang tìm...")
        self.yeu_cau_tim.emit(chu)

    def _on_co_ket_qua(self, ket_qua: list) -> None:
        self._model.dat_ket_qua(ket_qua)
        self.nhan_trang_thai.setText(f"{len(ket_qua)} kết quả")
        self._cap_nhat_rong(da_tim=True)

    def _on_tai(self) -> None:
        hang = self.danh_sach.currentIndex().row()
        chon = self._model.ket_qua_tai(hang)
        if chon is None:
            return
        if self._xep_hang is None or not self._xep_hang(chon.video_id, chon.title):
            self.nhan_trang_thai.setText("Bài này đã có trong thư viện hoặc hàng đợi.")
            return
        self.nhan_trang_thai.setText(f"Đã xếp hàng: {chon.title}")
        self.da_xep_hang.emit()

    def _on_that_bai(self, ma_loi: str, thong_bao: str) -> None:
        self.nhan_trang_thai.setText(f"Thất bại [{ma_loi}]: {thong_bao[:120]}")
        self.rong.dat_chu("Tìm thất bại", thong_bao[:120])
        self.chong.setCurrentWidget(self.rong)

    def dat_xep_hang(self, xep_hang) -> None:
        self._xep_hang = xep_hang

    def dung(self) -> None:
        """Dung luong worker. Goi tu MainWindow luc dong app.

        Chua tim lan nao thi chua co luong nao de dung - do la truong hop
        thuong gap nhat, vi trang nay duoc dung moi lan mo cua so.
        """
        if self.luong is None:
            return
        self.luong.quit()
        self.luong.wait(2000)
        self.luong = None
        self.worker = None

    def closeEvent(self, event) -> None:
        self.dung()
        super().closeEvent(event)
