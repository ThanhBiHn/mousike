from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from musicplayer.queue_store import MucHangDoi, TrangThai
from musicplayer.ui.theme import SO_DO

VAI_TRO_ID = Qt.ItemDataRole.UserRole + 1


def mo_ta_trang_thai(muc: MucHangDoi, phan_tram: int | None = None) -> str:
    """Doi mot muc hang doi thanh dong chu doc duoc."""
    if muc.status == TrangThai.CHO:
        chinh = "đang chờ"
    elif muc.status == TrangThai.DANG_TAI:
        chinh = f"đang tải {phan_tram}%" if phan_tram is not None else "đang tải"
    elif muc.status == TrangThai.THAT_BAI:
        chinh = f"thất bại: {muc.error_code or 'không rõ'}"
    else:
        chinh = "xong"

    if muc.attempts > 0:
        chinh += f" ({muc.attempts} lần thử)"
    return chinh


class DownloadPanel(QWidget):
    """Muc "Dang tai".

    Ban ghi hang doi KHONG phai Track - no co title_hint, status, error_code,
    attempts, va chua chac co file. Nen dung view rieng, khong dung lai
    TrackListView; ep hang doi vao khuon Track se phai bia ra thoi luong va
    duong dan khong ton tai.
    """

    yeu_cau_thu_lai = Signal(int)
    yeu_cau_xoa = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._muc: list[MucHangDoi] = []
        self._phan_tram: dict[int, int] = {}

        self.danh_sach = QListWidget()
        self.nhan_trong = QLabel("Hàng đợi trống.")
        self.nhan_trong.setObjectName("chu_mo")

        # Nut dat o duoi, tac dong len dong dang chon - khong phai moi dong mot
        # nut. Nut nhung trong tung dong cua QListView rat phien khi ve lai, va
        # cach chon-roi-bam da dung o SearchDialog nen nguoi dung quen roi.
        self.nut_thu_lai = QPushButton("Thử lại")
        self.nut_xoa = QPushButton("Xoá khỏi danh sách")
        self.nut_thu_lai.clicked.connect(self._on_thu_lai)
        self.nut_xoa.clicked.connect(self._on_xoa)

        hang_nut = QHBoxLayout()
        hang_nut.addWidget(self.nut_thu_lai)
        hang_nut.addWidget(self.nut_xoa)
        hang_nut.addStretch(1)

        goc = QVBoxLayout(self)
        goc.setContentsMargins(0, 0, 0, 0)
        goc.setSpacing(SO_DO["le"])
        goc.addWidget(self.nhan_trong)
        goc.addWidget(self.danh_sach, 1)
        goc.addLayout(hang_nut)

    def _id_dang_chon(self) -> int | None:
        muc = self.danh_sach.currentItem()
        if muc is None:
            return None
        return muc.data(VAI_TRO_ID)

    def _on_thu_lai(self) -> None:
        muc_id = self._id_dang_chon()
        if muc_id is not None:
            self.yeu_cau_thu_lai.emit(muc_id)

    def _on_xoa(self) -> None:
        muc_id = self._id_dang_chon()
        if muc_id is not None:
            self.yeu_cau_xoa.emit(muc_id)

    def _chu_cho_muc(self, muc: MucHangDoi) -> str:
        mo_ta = mo_ta_trang_thai(muc, self._phan_tram.get(muc.id))
        return f"{muc.title_hint} — {mo_ta}"

    def dat_muc(self, danh_sach: list[MucHangDoi]) -> None:
        self._muc = list(danh_sach)
        self.danh_sach.clear()
        for muc in self._muc:
            dong = QListWidgetItem(self._chu_cho_muc(muc))
            dong.setData(VAI_TRO_ID, muc.id)
            self.danh_sach.addItem(dong)
        self.nhan_trong.setVisible(not self._muc)

    def dat_tien_trinh(self, muc_id: int, phan_tram: int) -> None:
        self._phan_tram[muc_id] = phan_tram
        for hang, muc in enumerate(self._muc):
            if muc.id == muc_id:
                self.danh_sach.item(hang).setText(self._chu_cho_muc(muc))
                return
