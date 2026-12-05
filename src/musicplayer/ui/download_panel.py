from PySide6.QtCore import QAbstractListModel, QModelIndex, QSize, Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QListView,
    QStackedWidget,
    QStyle,
    QStyledItemDelegate,
    QVBoxLayout,
    QWidget,
)

from musicplayer.queue_store import MucHangDoi, TrangThai
from musicplayer.ui.empty_state import TrangThaiRong
from musicplayer.ui.motion import BoCucChayDong, NutCoPhanHoi
from musicplayer.ui.row import DuLieuDong, ve_dong
from musicplayer.ui.theme import SO_DO

VAI_TRO_MUC = Qt.ItemDataRole.UserRole + 1
VAI_TRO_PHAN_TRAM = Qt.ItemDataRole.UserRole + 2

NHAN_CHUA_BIET_TEN = "Đang lấy tên…"


def mo_ta_trang_thai(muc: MucHangDoi, phan_tram: int | None = None) -> str:
    """Doi mot muc hang doi thanh dong chu doc duoc."""
    if muc.status == TrangThai.CHO:
        chinh = "đang chờ"
    elif muc.status == TrangThai.DANG_TAI:
        chinh = f"đang tải {phan_tram}%" if phan_tram is not None else "đang tải"
    elif muc.status == TrangThai.THAT_BAI:
        ma = muc.error_code or "không rõ"
        if ma in ("unknown", "khong_ro") and muc.error_message:
            tom_tat = muc.error_message.strip().splitlines()[-1][:68]
            chinh = f"thất bại: {tom_tat}"
        else:
            chinh = f"thất bại: {ma}"
    else:
        chinh = "xong"

    if muc.attempts > 0:
        chinh += f" ({muc.attempts} lần thử)"
    return chinh


def ten_hien_thi(muc: MucHangDoi) -> str:
    """Bai them tu URL chi co ma video lam ten - khong phai ten that.

    Truoc ban nay hang doi hien thang ma tho jNQXAC9IVRw, va MOI bai them tu
    extension deu vay.

    Khong goi them API chi de lay ten: them mot lan goi mang co the hong, de
    doi lay vai giay hien nhan dep hon. Downloader biet ten that khi metadata
    ve, va dat_muc se hien no luc do.
    """
    if not muc.title_hint or muc.title_hint == muc.video_id:
        return NHAN_CHUA_BIET_TEN
    return muc.title_hint


class _ModelHangDoi(QAbstractListModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._muc: list[MucHangDoi] = []
        self._phan_tram: dict[int, int] = {}
        self._vi_tri_theo_id: dict[int, int] = {}

    def rowCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._muc)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not 0 <= index.row() < len(self._muc):
            return None
        muc = self._muc[index.row()]
        if role == VAI_TRO_MUC:
            return muc
        if role == VAI_TRO_PHAN_TRAM:
            return self._phan_tram.get(muc.id)
        if role == Qt.ItemDataRole.ToolTipRole and muc.error_message:
            return f"{muc.error_code or 'lỗi'}: {muc.error_message}"
        if role == Qt.ItemDataRole.DisplayRole:
            return f"{ten_hien_thi(muc)} — {mo_ta_trang_thai(muc, self._phan_tram.get(muc.id))}"
        return None

    def dat_muc(self, danh_sach: list[MucHangDoi]) -> None:
        self.beginResetModel()
        self._muc = list(danh_sach)
        self._vi_tri_theo_id = {m.id: i for i, m in enumerate(self._muc)}
        # Giu lai phan tram cua cac muc con ton tai de tranh phinh bo nho.
        self._phan_tram = {
            k: v for k, v in self._phan_tram.items() if k in self._vi_tri_theo_id
        }
        self.endResetModel()

    def dat_tien_trinh(self, muc_id: int, phan_tram: int) -> None:
        if self._phan_tram.get(muc_id) == phan_tram:
            return
        self._phan_tram[muc_id] = phan_tram
        hang = self._vi_tri_theo_id.get(muc_id)
        if hang is not None:
            idx = self.index(hang, 0)
            self.dataChanged.emit(
                idx, idx, [VAI_TRO_PHAN_TRAM, Qt.ItemDataRole.DisplayRole]
            )

    def muc_tai(self, hang: int) -> MucHangDoi | None:
        if not 0 <= hang < len(self._muc):
            return None
        return self._muc[hang]


class _DelegateHangDoi(QStyledItemDelegate):
    def sizeHint(self, option, index) -> QSize:
        return QSize(0, SO_DO["dong_cao"])

    def paint(self, painter, option, index) -> None:
        muc = index.data(VAI_TRO_MUC)
        if muc is None:
            return
        phan_tram = index.data(VAI_TRO_PHAN_TRAM)
        ten = ten_hien_thi(muc)
        ve_dong(
            painter,
            option.rect,
            DuLieuDong(
                ten=ten,
                phu=mo_ta_trang_thai(muc, phan_tram),
                chu_dau=(ten or "?")[:1].upper(),
                phan_tram=phan_tram if muc.status == TrangThai.DANG_TAI else None,
                # Dong phu la cho nguoi dung doc trang thai, nen loi phai
                # hien ra o day chu khong phai o cot phai von dang trong.
                mau_phu="loi" if muc.status == TrangThai.THAT_BAI else "chu_vua",
            ),
            di_qua=bool(option.state & QStyle.StateFlag.State_MouseOver),
            dang_chon=bool(option.state & QStyle.StateFlag.State_Selected),
        )


class DownloadPanel(QWidget):
    """Muc "Dang tai".

    Ban ghi hang doi KHONG phai Track - no co title_hint, status, error_code,
    attempts, va chua chac co file. Nen dung model rieng, khong dung lai
    TrackListModel; ep hang doi vao khuon Track se phai bia ra thoi luong va
    duong dan khong ton tai.

    Nhung CACH VE dong thi dung chung voi hai man hinh kia qua row.ve_dong -
    khac du lieu thi khong co nghia la phai khac hinh hai.
    """

    yeu_cau_thu_lai = Signal(int)
    yeu_cau_xoa = Signal(int)
    yeu_cau_thu_lai_tat_ca = Signal()
    yeu_cau_xoa_da_xong = Signal()
    yeu_cau_doi_tam_dung = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self._model = _ModelHangDoi()
        self.danh_sach = QListView()
        self.danh_sach.setModel(self._model)
        self.danh_sach.setItemDelegate(_DelegateHangDoi(self))
        self.danh_sach.setMouseTracking(True)
        self.danh_sach.setSelectionMode(QListView.SelectionMode.SingleSelection)
        self.danh_sach.setVerticalScrollMode(QListView.ScrollMode.ScrollPerPixel)

        self.rong = TrangThaiRong("Hàng đợi trống", "Bài bạn thêm sẽ hiện ở đây")
        self.chong = QStackedWidget()
        self.chong.addWidget(self.danh_sach)
        self.chong.addWidget(self.rong)
        self.chong.setCurrentWidget(self.rong)

        # Nut dat o duoi, tac dong len dong dang chon - khong phai moi dong mot
        # nut. Nut nhung trong tung dong cua QListView rat phien khi ve lai, va
        # cach chon-roi-bam da dung o trang Tim nhac nen nguoi dung quen roi.
        self.nut_thu_lai = NutCoPhanHoi("Thử lại")
        self.nut_xoa = NutCoPhanHoi("Xoá / Huỷ")
        self.nut_tam_dung = NutCoPhanHoi("Tạm dừng")
        self.nut_thu_lai_tat_ca = NutCoPhanHoi("Thử lại lỗi")
        self.nut_thu_lai_tat_ca.setObjectName("nut_chinh")
        self.nut_xoa_da_xong = NutCoPhanHoi("Dọn đã xong")
        for nut in (
            self.nut_thu_lai,
            self.nut_xoa,
            self.nut_tam_dung,
            self.nut_thu_lai_tat_ca,
            self.nut_xoa_da_xong,
        ):
            nut.setCursor(Qt.CursorShape.PointingHandCursor)
            nut.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.nut_thu_lai_tat_ca.setEnabled(False)
        self.nut_xoa_da_xong.setEnabled(False)

        self.nut_thu_lai.clicked.connect(self._on_thu_lai)
        self.nut_xoa.clicked.connect(self._on_xoa)
        self.nut_tam_dung.clicked.connect(self.yeu_cau_doi_tam_dung)
        self.nut_thu_lai_tat_ca.clicked.connect(self.yeu_cau_thu_lai_tat_ca)
        self.nut_xoa_da_xong.clicked.connect(self.yeu_cau_xoa_da_xong)

        hang_nut = BoCucChayDong(khoang_ngang=SO_DO["le_nho"], khoang_doc=6)
        hang_nut.addWidget(self.nut_thu_lai)
        hang_nut.addWidget(self.nut_xoa)
        hang_nut.addWidget(self.nut_tam_dung)
        hang_nut.addWidget(self.nut_thu_lai_tat_ca)
        hang_nut.addWidget(self.nut_xoa_da_xong)

        goc = QVBoxLayout(self)
        goc.setContentsMargins(0, 0, 0, 0)
        goc.setSpacing(SO_DO["le"])
        goc.addWidget(self.chong, 1)
        goc.addLayout(hang_nut)

    @property
    def _muc(self) -> list[MucHangDoi]:
        return self._model._muc

    def ten_hien_thi(self, muc: MucHangDoi) -> str:
        return ten_hien_thi(muc)

    def _id_dang_chon(self) -> int | None:
        index = self.danh_sach.currentIndex()
        if not index.isValid():
            return None
        muc = index.data(VAI_TRO_MUC)
        return None if muc is None else muc.id

    def _on_thu_lai(self) -> None:
        muc_id = self._id_dang_chon()
        if muc_id is not None:
            self.yeu_cau_thu_lai.emit(muc_id)

    def _on_xoa(self) -> None:
        muc_id = self._id_dang_chon()
        if muc_id is not None:
            self.yeu_cau_xoa.emit(muc_id)

    def chu_cho_hang(self, hang: int) -> str:
        """Dong chu cua mot hang. Chi de test doc duoc cai dang hien ra."""
        return self._model.data(self._model.index(hang, 0)) or ""

    def dat_muc(self, danh_sach: list[MucHangDoi]) -> None:
        self._model.dat_muc(danh_sach)
        self.chong.setCurrentWidget(
            self.danh_sach if danh_sach else self.rong
        )
        co_loi = any(m.status == TrangThai.THAT_BAI for m in danh_sach)
        co_xong = any(m.status == TrangThai.XONG for m in danh_sach)
        self.nut_thu_lai_tat_ca.setEnabled(co_loi)
        self.nut_xoa_da_xong.setEnabled(co_xong)

    def dat_tien_trinh(self, muc_id: int, phan_tram: int) -> None:
        self._model.dat_tien_trinh(muc_id, phan_tram)

    def dat_tam_dung(self, dang_tam_dung: bool) -> None:
        self.nut_tam_dung.setText("Tiếp tục" if dang_tam_dung else "Tạm dừng")
