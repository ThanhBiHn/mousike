"""Thanh ben.

Truoc ban nay day la mot QListWidget voi ba dong chu tran: khong bieu tuong,
khong dau, khong phan nhom.

Moi muc la mot QPushButton chua hai QLabel - mot cho glyph, mot cho chu. Ly do
khong nhet ca hai vao text() cua nut: glyph MDL2 va chu thuong can HAI ho font
khac nhau, ma mot QPushButton chi co mot font. Ghep chung se ra chu dung va
glyph la o vuong rong.

Mau cua muc dang chon dat bang code chu khong bang QSS: QSS khong noi duoc
"khi nut cha dang checked thi doi mau con", va lam vong qua thuoc tinh dong
thi phai goi polish lai tay - phuc tap hon chinh viec no thay the.
"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from musicplayer.ui.icons import font_icon
from musicplayer.ui.icons import nhan as nhan_icon
from musicplayer.ui.logo import pixmap_logo
from musicplayer.ui.theme import CO_CHU, MAU, SO_DO

# (khoa, nhan hien ra, ten bieu tuong)
MUC = (
    ("tat_ca", "Tất cả bài hát", "nhac"),
    ("gan_day", "Nghe gần đây", "gan_day"),
    ("dang_tai", "Đang tải", "tai"),
    ("cai_dat", "Cài đặt", "cai_dat"),
)

CO_DAU = 28


class Sidebar(QWidget):
    da_chon = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setFixedWidth(SO_DO["sidebar_rong"])

        self.nhan_logo = QLabel()
        self.nhan_logo.setPixmap(pixmap_logo(CO_DAU))
        self.nhan_logo.setFixedSize(CO_DAU, CO_DAU)

        self.nhan_ten_app = QLabel("Mousike")
        self.nhan_ten_app.setObjectName("ten_app")

        hang_dau = QHBoxLayout()
        hang_dau.setContentsMargins(
            SO_DO["le"], SO_DO["le"], SO_DO["le"], SO_DO["le"]
        )
        hang_dau.setSpacing(SO_DO["le_nho"])
        hang_dau.addWidget(self.nhan_logo)
        hang_dau.addWidget(self.nhan_ten_app, 1)

        self._nut: dict[str, QPushButton] = {}
        self._nhan_icon: dict[str, QLabel] = {}
        self._nhan_chu: dict[str, QLabel] = {}
        self._khoa_dang_chon = MUC[0][0]

        cot_muc = QVBoxLayout()
        cot_muc.setContentsMargins(SO_DO["le_nho"], 0, SO_DO["le_nho"], 0)
        cot_muc.setSpacing(2)
        for khoa, nhan, ten_icon in MUC[:-1]:
            cot_muc.addWidget(self._tao_muc(khoa, nhan, ten_icon))

        # Cai dat tach khoi ba muc kia va day xuong day: no khong phai mot cho
        # de xem nhac, gop chung vao la bat mat tim moi lan.
        cot_duoi = QVBoxLayout()
        cot_duoi.setContentsMargins(
            SO_DO["le_nho"], 0, SO_DO["le_nho"], SO_DO["le_nho"]
        )
        khoa, nhan, ten_icon = MUC[-1]
        cot_duoi.addWidget(self._tao_muc(khoa, nhan, ten_icon))

        goc = QVBoxLayout(self)
        goc.setContentsMargins(0, 0, 0, 0)
        goc.setSpacing(SO_DO["le_nho"])
        goc.addLayout(hang_dau)
        goc.addLayout(cot_muc)
        goc.addStretch(1)
        goc.addLayout(cot_duoi)

        self._to_mau()

    def _tao_muc(self, khoa: str, nhan: str, ten_icon: str) -> QPushButton:
        nut = QPushButton()
        nut.setObjectName("muc_sidebar")
        nut.setCheckable(True)
        nut.setCursor(Qt.CursorShape.PointingHandCursor)
        nut.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        nut.setChecked(khoa == self._khoa_dang_chon)

        nhan_bt = QLabel(nhan_icon(ten_icon))
        nhan_bt.setObjectName("nhan_icon")
        nhan_bt.setFont(font_icon(CO_CHU["nho"]))
        nhan_bt.setFixedWidth(22)
        nhan_bt.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        nhan_chu = QLabel(nhan)
        nhan_chu.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        hang = QHBoxLayout(nut)
        hang.setContentsMargins(SO_DO["le"], 9, SO_DO["le"], 9)
        hang.setSpacing(SO_DO["le_nho"])
        hang.addWidget(nhan_bt)
        hang.addWidget(nhan_chu, 1)

        nut.clicked.connect(lambda _=False, k=khoa: self._on_bam(k))
        self._nut[khoa] = nut
        self._nhan_icon[khoa] = nhan_bt
        self._nhan_chu[khoa] = nhan_chu
        return nut

    def _on_bam(self, khoa: str) -> None:
        self.chon(khoa)
        self.da_chon.emit(khoa)

    def _to_mau(self) -> None:
        for khoa in self._nut:
            mau = MAU["nhan"] if khoa == self._khoa_dang_chon else MAU["chu_vua"]
            for nhan in (self._nhan_icon[khoa], self._nhan_chu[khoa]):
                bang = QPalette(nhan.palette())
                bang.setColor(QPalette.ColorRole.WindowText, QColor(mau))
                nhan.setPalette(bang)

    def chon(self, khoa: str) -> None:
        """Dat muc dang chon ma KHONG phat tin hieu.

        Cua so chinh goi ham nay de dong bo giao dien sau khi tu doi trang.
        Phat tin hieu o day se thanh mot lan bam gia va goi vong lai doi_muc.
        """
        if khoa not in self._nut:
            return
        self._khoa_dang_chon = khoa
        for k, nut in self._nut.items():
            nut.blockSignals(True)
            nut.setChecked(k == khoa)
            nut.blockSignals(False)
        self._to_mau()

    def bo_chon_het(self) -> None:
        """Khong muc nao sang. Dung khi dang o trang Tim nhac."""
        self._khoa_dang_chon = ""
        for nut in self._nut.values():
            nut.blockSignals(True)
            nut.setChecked(False)
            nut.blockSignals(False)
        self._to_mau()

    def khoa_dang_chon(self) -> str:
        return self._khoa_dang_chon

    def khoa_cac_muc(self) -> list[str]:
        return [khoa for khoa, _, _ in MUC]
