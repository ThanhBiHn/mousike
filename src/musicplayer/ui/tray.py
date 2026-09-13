from PySide6.QtCore import QPointF, Qt, Signal
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPixmap, QPolygonF
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from musicplayer.ui.theme import MAU

TOOLTIP_MAC_DINH = "MusicPlayer"


def ve_icon(kich_thuoc: int = 64) -> QIcon:
    """Ve icon khay bang code, khong kem file anh.

    Ba ly do: dung bang mau san co trong theme.py, khong phai lo duong dan
    file luc dong goi portable o Ke hoach 3, va khong them tai san nao vao
    repo. Hinh don gian: mot hinh tron mau nhan voi tam giac phat o giua.
    """
    pm = QPixmap(kich_thuoc, kich_thuoc)
    pm.fill(QColor(0, 0, 0, 0))

    ho = QPainter(pm)
    ho.setRenderHint(QPainter.RenderHint.Antialiasing)
    ho.setPen(Qt.PenStyle.NoPen)

    ho.setBrush(QColor(MAU["nhan"]))
    le = kich_thuoc * 0.06
    ho.drawEllipse(le, le, kich_thuoc - 2 * le, kich_thuoc - 2 * le)

    ho.setBrush(QColor(MAU["nen"]))
    c = kich_thuoc
    tam_giac = QPolygonF(
        [
            QPointF(c * 0.40, c * 0.30),
            QPointF(c * 0.40, c * 0.70),
            QPointF(c * 0.72, c * 0.50),
        ]
    )
    ho.drawPolygon(tam_giac)
    ho.end()

    return QIcon(pm)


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
        self.setIcon(ve_icon())
        self.setToolTip(TOOLTIP_MAC_DINH)

        menu = QMenu()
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
