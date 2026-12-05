"""Trang thai rong.

Truoc ban nay khong cho nao co: mo "Them nhac" ra la mot o den rong co vien,
trong nhu hong chu khong trong nhu dang cho go.
"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QLabel, QSizePolicy, QVBoxLayout, QWidget

from musicplayer.ui.logo import pixmap_logo
from musicplayer.ui.motion import NutCoPhanHoi
from musicplayer.ui.theme import SO_DO

CO_LOGO = 64


class TrangThaiRong(QWidget):
    da_bam = Signal()

    def __init__(
        self,
        tieu_de: str,
        phu: str = "",
        nhan_nut: str = "",
        co_logo: bool = False,
        parent=None,
    ):
        super().__init__(parent)

        self.nhan_logo = QLabel()
        self.nhan_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.nhan_logo.setPixmap(pixmap_logo(CO_LOGO))
        self.nhan_logo.setVisible(co_logo)

        self.nhan_tieu_de = QLabel(tieu_de)
        self.nhan_tieu_de.setObjectName("rong_tieu_de")
        self.nhan_tieu_de.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.nhan_tieu_de.setWordWrap(True)
        self.nhan_tieu_de.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )

        self.nhan_phu = QLabel(phu)
        self.nhan_phu.setObjectName("chu_mo")
        self.nhan_phu.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.nhan_phu.setWordWrap(True)
        self.nhan_phu.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        self.nhan_phu.setVisible(bool(phu))

        self.nut = NutCoPhanHoi(nhan_nut)
        self.nut.setObjectName("nut_chinh")
        self.nut.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.nut.clicked.connect(self.da_bam)
        self.nut.setVisible(bool(nhan_nut))

        goc = QVBoxLayout(self)
        le = SO_DO["le_lon"]
        goc.setContentsMargins(le, le, le, le)
        goc.setSpacing(SO_DO["le"])
        goc.addStretch(1)
        goc.addWidget(self.nhan_logo)
        goc.addWidget(self.nhan_tieu_de)
        goc.addWidget(self.nhan_phu)
        goc.addWidget(self.nut, 0, Qt.AlignmentFlag.AlignCenter)
        goc.addStretch(1)

    def dat_chu(self, tieu_de: str, phu: str = "") -> None:
        self.nhan_tieu_de.setText(tieu_de)
        self.nhan_phu.setText(phu)
        self.nhan_phu.setVisible(bool(phu))

    def hien_nut(self, hien: bool) -> None:
        """Cung mot widget dung cho hai canh.

        Thu vien trong thi nut "Them nhac" co nghia. Loc khong khop thi khong
        - bam Them nhac luc do la vo nghia.
        """
        self.nut.setVisible(bool(hien))
