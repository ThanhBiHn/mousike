"""Thong bao nhanh dang Toast o goc duoi-phai, ho tro nut Hoan tac (Undo)."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget

from musicplayer.ui.motion import NutCoPhanHoi
from musicplayer.ui.theme import SO_DO


class ThanhThongBao(QWidget):
    """Thanh thong bao tu an o goc duoi-phai cua so, khong che thong ke trang."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("toast_card")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._hoan_tac: Callable[[], None] | None = None

        self.nhan_noi_dung = QLabel("")
        self.nhan_noi_dung.setWordWrap(False)
        self.nhan_noi_dung.setMaximumWidth(340)

        self.nut_hoan_tac = NutCoPhanHoi("Hoàn tác")
        self.nut_hoan_tac.setObjectName("nut_loc_nho")
        self.nut_hoan_tac.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_hoan_tac.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.nut_hoan_tac.setAccessibleName("Hoàn tác thao tác vừa thực hiện")
        self.nut_hoan_tac.clicked.connect(self._on_hoan_tac)
        self.nut_hoan_tac.setVisible(False)

        self.nut_dong = QPushButton("✕")
        self.nut_dong.setObjectName("nut_phang")
        self.nut_dong.setFixedSize(24, 24)
        self.nut_dong.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_dong.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.nut_dong.setAccessibleName("Đóng thông báo")
        self.nut_dong.clicked.connect(self.an)

        hang = QHBoxLayout(self)
        hang.setContentsMargins(14, 9, 10, 9)
        hang.setSpacing(10)
        hang.addWidget(self.nhan_noi_dung, 1)
        hang.addWidget(self.nut_hoan_tac)
        hang.addWidget(self.nut_dong)

        self._dong_ho = QTimer(self)
        self._dong_ho.setSingleShot(True)
        self._dong_ho.timeout.connect(self.an)

        self.hide()

    def hien(
        self,
        thong_diep: str,
        hoan_tac: Callable[[], None] | None = None,
        nhan_nut: str = "Hoàn tác",
        thoi_gian_ms: int = 4500,
    ) -> None:
        self._dong_ho.stop()
        self._hoan_tac = hoan_tac
        self.nhan_noi_dung.setText(thong_diep)
        self.nut_hoan_tac.setText(nhan_nut)
        self.nut_hoan_tac.setVisible(hoan_tac is not None)
        self.adjustSize()
        self.cap_nhat_vi_tri()
        self.show()
        self.raise_()
        if thoi_gian_ms > 0:
            self._dong_ho.start(thoi_gian_ms)

    def cap_nhat_vi_tri(self) -> None:
        cha = self.parentWidget()
        if cha is None:
            return
        self.adjustSize()
        x = max(16, cha.width() - self.width() - 20)
        y = max(16, cha.height() - SO_DO["thanh_duoi_cao"] - self.height() - 12)
        self.move(x, y)

    def _on_hoan_tac(self) -> None:
        cb = self._hoan_tac
        self.an()
        if cb is not None:
            cb()

    def an(self) -> None:
        self._dong_ho.stop()
        self._hoan_tac = None
        self.hide()
