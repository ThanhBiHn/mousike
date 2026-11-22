from PySide6.QtCore import Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from musicplayer.ui.logo import icon_app
from musicplayer.ui.style import sinh_qss

# Ten san pham la Mousike. Package Python van la musicplayer - ten san pham
# khac ten goi la chuyen binh thuong, va doi package se churn moi import.
TOOLTIP_MAC_DINH = "Mousike"


class TrayIcon(QSystemTrayIcon):
    """Icon khay he thong.

    Chi phat tin hieu, khong nhan Playback - dung khuon PlayerBar da dung o
    2b-1. Cho no cam thang Playback se thanh hai kieu noi day khac nhau trong
    cung mot du an, va kho test hon vi phai dung Playback that moi thu duoc
    cai menu.
    """

    yeu_cau_phat_dung = Signal()
    yeu_cau_bai_sau = Signal()
    yeu_cau_bai_truoc = Signal()
    yeu_cau_hien_cua_so = Signal()
    yeu_cau_thoat = Signal()
    yeu_cau_sao_chep_token = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setIcon(icon_app())
        self.setToolTip(TOOLTIP_MAC_DINH)

        menu = QMenu()
        menu.setStyleSheet(sinh_qss())
        self.hanh_dong_phat = QAction("Phát", menu)
        self.hanh_dong_truoc = QAction("Bài trước", menu)
        self.hanh_dong_sau = QAction("Bài sau", menu)
        self.hanh_dong_hien = QAction("Hiện cửa sổ", menu)
        self.hanh_dong_token = QAction("Sao chép token cho extension", menu)
        self.hanh_dong_thoat = QAction("Thoát", menu)

        menu.addAction(self.hanh_dong_phat)
        menu.addAction(self.hanh_dong_truoc)
        menu.addAction(self.hanh_dong_sau)
        menu.addSeparator()
        menu.addAction(self.hanh_dong_hien)
        menu.addAction(self.hanh_dong_token)
        menu.addSeparator()
        menu.addAction(self.hanh_dong_thoat)
        self.setContextMenu(menu)
        self._menu = menu

        self.hanh_dong_phat.triggered.connect(self.yeu_cau_phat_dung)
        self.hanh_dong_truoc.triggered.connect(self.yeu_cau_bai_truoc)
        self.hanh_dong_sau.triggered.connect(self.yeu_cau_bai_sau)
        self.hanh_dong_hien.triggered.connect(self.yeu_cau_hien_cua_so)
        self.hanh_dong_thoat.triggered.connect(self.yeu_cau_thoat)
        self.hanh_dong_token.triggered.connect(self.yeu_cau_sao_chep_token)
        self.activated.connect(self._on_bam_icon)

    def _on_bam_icon(self, ly_do) -> None:
        # Chuot phai la de mo menu, khong duoc keo ca cua so len.
        if ly_do == QSystemTrayIcon.ActivationReason.Trigger:
            self.yeu_cau_hien_cua_so.emit()

    def cap_nhat_bai(self, track) -> None:
        if track is None:
            self.setToolTip(TOOLTIP_MAC_DINH)
            return
        self.setToolTip(f"{track.artist} — {track.title}")

    def cap_nhat_trang_thai(self, trang_thai: str) -> None:
        self.hanh_dong_phat.setText("Dừng" if trang_thai == "playing" else "Phát")
