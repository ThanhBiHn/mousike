"""Thanh dieu khien noi nho gon (Mini Overlay) kieu dai ngang toi gian giong ytm-rs."""

import math

from PySide6.QtCore import (
    QPoint,
    QPointF,
    QRectF,
    Qt,
    QTimer,
    QVariantAnimation,
    Signal,
)
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QGuiApplication,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QGraphicsBlurEffect,
    QGraphicsPixmapItem,
    QGraphicsScene,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from musicplayer.ui.ambient_canvas import _tao_nen_bia_mo_song, ve_nen_dong_len_buffer
from musicplayer.ui.covers import BoNhoDemAnhBia, bang_mau_anh_bia
from musicplayer.ui.motion import (
    THOI_LUONG_TRANG_THAI_MS,
    NutCoPhanHoi,
    ThanhTruotMuot,
    _tron_mau,
    duong_cong_ease_out,
    thoi_luong_ms,
)
from musicplayer.ui.theme import MAU
from musicplayer.ui.vector_icons import ve_icon_vector

RONG_THE = 360
CAO_THE = 96
LE_BONG = 10
BO_GOC_THE = 14.0
CO_BIA = 72
BO_GOC_BIA = 8.0
LE_GOC_MAN_HINH_X = 14
LE_GOC_MAN_HINH_Y = 12


def _lam_mo_nen_anh_bia(pm: QPixmap, rong: int, cao: int) -> QPixmap:
    """Tao nen mo (Gaussian blur) toi uu hieu nang bang bo dem thu nho."""
    rong = max(16, int(rong))
    cao = max(16, int(cao))
    w_nho = min(rong, 240)
    h_nho = max(16, int(round(w_nho * cao / max(1, rong))))
    pad = 14

    phong = pm.scaled(
        w_nho + 2 * pad,
        h_nho + 2 * pad,
        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        Qt.TransformationMode.SmoothTransformation,
    )
    x0 = max(0, (phong.width() - (w_nho + 2 * pad)) // 2)
    y0 = max(0, (phong.height() - (h_nho + 2 * pad)) // 2)
    cat = phong.copy(x0, y0, w_nho + 2 * pad, h_nho + 2 * pad)

    canh = QGraphicsScene()
    muc = QGraphicsPixmapItem(cat)
    mo = QGraphicsBlurEffect()
    mo.setBlurRadius(20.0)
    mo.setBlurHints(QGraphicsBlurEffect.BlurHint.PerformanceHint)
    muc.setGraphicsEffect(mo)
    canh.addItem(muc)

    nho_mo = QPixmap(w_nho, h_nho)
    nho_mo.fill(QColor(MAU["nen_phu"]))
    p = QPainter(nho_mo)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    canh.render(
        p,
        QRectF(0, 0, w_nho, h_nho),
        QRectF(pad, pad, w_nho, h_nho),
    )
    p.end()

    if w_nho == rong and h_nho == cao:
        return nho_mo
    return nho_mo.scaled(
        rong,
        cao,
        Qt.AspectRatioMode.IgnoreAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )


def _bia_mac_dinh(canh: int, chu: str = "") -> QPixmap:
    pm = QPixmap(canh, canh)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    duong = QPainterPath()
    duong.addRoundedRect(QRectF(0, 0, canh, canh), BO_GOC_BIA, BO_GOC_BIA)
    g = QLinearGradient(0, 0, canh, canh)
    g.setColorAt(0.0, QColor(MAU["nen_chon"]))
    g.setColorAt(1.0, QColor(MAU["nen_phu"]))
    p.fillPath(duong, QBrush(g))
    vien = QColor(255, 255, 255, 38)
    p.setPen(QPen(vien, 1.0))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRoundedRect(
        QRectF(0.5, 0.5, canh - 1.0, canh - 1.0), BO_GOC_BIA, BO_GOC_BIA
    )
    p.setPen(QColor(MAU["nhan_sang"]))
    f = QFont("Segoe UI")
    f.setPixelSize(22)
    f.setWeight(QFont.Weight.DemiBold)
    p.setFont(f)
    p.drawText(
        pm.rect(),
        Qt.AlignmentFlag.AlignCenter,
        chu[:1].upper() if chu else "♪",
    )
    p.end()
    return pm


class _AnhBiaOverlay(QLabel):
    """Anh bia bo goc sac net tren MiniOverlay."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(CO_BIA, CO_BIA)
        self.setStyleSheet("background: transparent;")

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(255, 255, 255, 42), 1.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(
            QRectF(0.5, 0.5, CO_BIA - 1.0, CO_BIA - 1.0), BO_GOC_BIA, BO_GOC_BIA
        )
        p.end()


class _NutOverlay(NutCoPhanHoi):
    """Nut vector gon tren MiniOverlay co phan hoi nhan va hover em ai."""

    def __init__(
        self,
        ten_icon: str,
        co_icon: float = 13.0,
        la_chinh: bool = False,
        mo_khi_nghi: bool = False,
        parent=None,
    ):
        super().__init__(ti_le_nhan=0.91 if la_chinh else 0.93, parent=parent)
        self._ten_icon = ten_icon
        self._co_icon = co_icon
        self._la_chinh = la_chinh
        self._mo_khi_nghi = mo_khi_nghi
        self._muc_hover = 0.0
        self._the_hover = 0.0

        self._anim_hover = QVariantAnimation(self)
        self._anim_hover.setDuration(thoi_luong_ms(THOI_LUONG_TRANG_THAI_MS))
        self._anim_hover.setEasingCurve(duong_cong_ease_out())
        self._anim_hover.valueChanged.connect(self._on_hover)

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)

    def _on_hover(self, v) -> None:
        self._muc_hover = float(v)
        self.update()

    def dat_icon(self, ten: str) -> None:
        self._ten_icon = ten
        self.update()

    def dat_the_hover(self, v: float) -> None:
        self._the_hover = float(v)
        if self._mo_khi_nghi:
            self.update()

    def enterEvent(self, event) -> None:
        self._anim_hover.stop()
        self._anim_hover.setDuration(thoi_luong_ms(THOI_LUONG_TRANG_THAI_MS))
        self._anim_hover.setStartValue(self._muc_hover)
        self._anim_hover.setEndValue(1.0)
        self._anim_hover.start()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._anim_hover.stop()
        self._anim_hover.setDuration(thoi_luong_ms(THOI_LUONG_TRANG_THAI_MS))
        self._anim_hover.setStartValue(self._muc_hover)
        self._anim_hover.setEndValue(0.0)
        self._anim_hover.start()
        super().leaveEvent(event)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        cx = self.width() / 2.0
        cy = self.height() / 2.0
        if abs(self._ti_le - 1.0) >= 0.001:
            p.translate(cx, cy)
            p.scale(self._ti_le, self._ti_le)
            p.translate(-cx, -cy)

        if self._la_chinh:
            nen = _tron_mau(
                QColor(246, 247, 251), QColor(255, 255, 255), self._muc_hover
            )
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(nen))
            p.drawEllipse(QRectF(1.0, 1.0, self.width() - 2.0, self.height() - 2.0))
            ve_icon_vector(
                p,
                self._ten_icon,
                QRectF(0.0, 0.0, float(self.width()), float(self.height())),
                QColor(15, 15, 20),
                co=self._co_icon,
            )
        else:
            do_hien = (
                max(0.0, min(1.0, self._the_hover * 0.85 + self._muc_hover * 0.15))
                if self._mo_khi_nghi
                else 1.0
            )
            if do_hien < 0.02:
                p.end()
                return

            if self._muc_hover > 0.02:
                nen = QColor(255, 255, 255, int(round(36 * self._muc_hover * do_hien)))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(nen))
                p.drawEllipse(
                    QRectF(1.0, 1.0, self.width() - 2.0, self.height() - 2.0)
                )

            if self.isCheckable() and self.isChecked():
                mau = QColor(MAU["nhan_sang"])
            else:
                alpha = int(round((195 + 60 * self._muc_hover) * do_hien))
                mau = QColor(244, 244, 248, min(255, alpha))
            ve_icon_vector(
                p,
                self._ten_icon,
                QRectF(0.0, 0.0, float(self.width()), float(self.height())),
                mau,
                co=self._co_icon,
            )
        p.end()


class _ThanhAmLuongOverlay(ThanhTruotMuot):
    """Thanh truot am luong nho gon tren nen kinh mo."""

    def __init__(self, parent=None):
        super().__init__(Qt.Orientation.Horizontal, parent)
        self.setFixedSize(46, 18)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        le = 5.0
        rong = max(1.0, self.width() - 2 * le)
        giua_y = self.height() / 2.0
        cao_ranh = 3.0 + 1.4 * self._muc_lo
        ranh = QRectF(le, giua_y - cao_ranh / 2.0, rong, cao_ranh)

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(QColor(255, 255, 255, 52)))
        p.drawRoundedRect(ranh, cao_ranh / 2.0, cao_ranh / 2.0)

        khoang = self.maximum() - self.minimum()
        ti_le = (self.value() - self.minimum()) / khoang if khoang > 0 else 0.0
        ti_le = max(0.0, min(1.0, ti_le))
        if ti_le > 0:
            p.setBrush(
                QBrush(
                    QColor(255, 255, 255, 235 if (self._di_qua or self._dang_keo) else 205)
                )
            )
            p.drawRoundedRect(
                QRectF(le, giua_y - cao_ranh / 2.0, rong * ti_le, cao_ranh),
                cao_ranh / 2.0,
                cao_ranh / 2.0,
            )

        if self._muc_lo > 0.02 and khoang > 0:
            r = 4.2 * self._muc_lo
            p.setBrush(QBrush(QColor(255, 255, 255)))
            p.setPen(QPen(QColor(0, 0, 0, 110), 1.0))
            p.drawEllipse(QPointF(le + rong * ti_le, giua_y), r, r)
        p.end()


class MiniOverlay(QWidget):
    """Cua so noi nho gon o goc duoi-phai man hinh khi Mousike thu gon.

    Chi phat tin hieu ra ngoai, tach bach hoan toan khoi tang dieu khien nhac.
    """

    yeu_cau_phat_dung = Signal()
    yeu_cau_bai_sau = Signal()
    yeu_cau_bai_truoc = Signal()
    yeu_cau_am_luong = Signal(int)
    yeu_cau_hien_cua_so = Signal()
    yeu_cau_doi_yeu_thich = Signal(int, bool)

    def __init__(self, cache: BoNhoDemAnhBia | None = None, parent=None):
        super().__init__(parent)
        self.cache = cache
        self._dang_phat = False
        self._track_id: int | None = None
        self._vi_tri_ms = 0
        self._thoi_luong_ms = 0
        self._am_luong_truoc_tat = 70
        self._nen_mo: QPixmap | None = None
        self._khoa_nen_mo: str | None = None
        self._cac_mau = bang_mau_anh_bia(None)
        self._nen_bia_mo: QPixmap | None = None
        self._pha = 0.0
        self._buf_nen_dong = ve_nen_dong_len_buffer(self._cac_mau, None, 0.0, 120, 36)
        self._buf_nen_cu: QPixmap | None = None
        self._ti_le_chuyen_nen = 1.0
        self._diem_keo: QPoint | None = None
        self._da_tu_keo = False

        self._anim_nen = QVariantAnimation(self)
        self._anim_nen.setEasingCurve(duong_cong_ease_out())
        self._anim_nen.valueChanged.connect(self._on_buoc_chuyen_nen)
        self._anim_nen.finished.connect(self._on_xong_chuyen_nen)

        self._timer_nen = QTimer(self)
        self._timer_nen.setInterval(33)
        self._timer_nen.timeout.connect(self._nhip_nen_dong)

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setFixedSize(RONG_THE + 2 * LE_BONG, CAO_THE + 2 * LE_BONG)

        self._the_hover = 0.0
        self._anim_hover = QVariantAnimation(self)
        self._anim_hover.setDuration(thoi_luong_ms(THOI_LUONG_TRANG_THAI_MS))
        self._anim_hover.setEasingCurve(duong_cong_ease_out())
        self._anim_hover.valueChanged.connect(self._on_the_hover)

        self._anim_hien = QVariantAnimation(self)
        self._anim_hien.setDuration(thoi_luong_ms(200))
        self._anim_hien.setEasingCurve(duong_cong_ease_out())
        self._anim_hien.valueChanged.connect(self._on_buoc_hien)
        self._vi_tri_dich = QPoint(0, 0)

        self.anh_bia = _AnhBiaOverlay()
        self.anh_bia.setPixmap(_bia_mac_dinh(CO_BIA))

        self.nhan_ten = QLabel("Chưa phát bài nào")
        self.nhan_ten.setStyleSheet(
            "background: transparent; color: #f4f4f6; font-size: 13px; font-weight: 600;"
        )
        self.nhan_nghe_si = QLabel("Mousike")
        self.nhan_nghe_si.setStyleSheet(
            "background: transparent; color: rgba(244, 244, 248, 0.72); font-size: 11px;"
        )

        self.nut_mo_rong = _NutOverlay("mo_rong", co_icon=11.0, mo_khi_nghi=True)
        self.nut_mo_rong.setFixedSize(22, 22)
        self.nut_mo_rong.setToolTip("Mở cửa sổ Mousike")
        self.nut_mo_rong.setAccessibleName("Mở lại cửa sổ Mousike")
        self.nut_mo_rong.clicked.connect(self.yeu_cau_hien_cua_so)

        self.nut_an = _NutOverlay("dong", co_icon=10.5, mo_khi_nghi=True)
        self.nut_an.setFixedSize(22, 22)
        self.nut_an.setToolTip("Ẩn thanh nổi")
        self.nut_an.setAccessibleName("Ẩn thanh nổi")
        self.nut_an.clicked.connect(self.hide)

        hang_ten = QHBoxLayout()
        hang_ten.setContentsMargins(0, 0, 0, 0)
        hang_ten.setSpacing(2)
        cot_chu = QVBoxLayout()
        cot_chu.setContentsMargins(0, 0, 0, 0)
        cot_chu.setSpacing(1)
        cot_chu.addWidget(self.nhan_ten)
        cot_chu.addWidget(self.nhan_nghe_si)
        hang_ten.addLayout(cot_chu, 1)
        hang_ten.addWidget(self.nut_mo_rong, 0, Qt.AlignmentFlag.AlignTop)
        hang_ten.addWidget(self.nut_an, 0, Qt.AlignmentFlag.AlignTop)

        self.nut_yeu_thich = _NutOverlay("tim", co_icon=13.0)
        self.nut_yeu_thich.setCheckable(True)
        self.nut_yeu_thich.setFixedSize(26, 26)
        self.nut_yeu_thich.setToolTip("Yêu thích")
        self.nut_yeu_thich.setAccessibleName("Yêu thích bài đang phát")
        self.nut_yeu_thich.clicked.connect(self._on_bam_yeu_thich)

        self.nut_truoc = _NutOverlay("truoc", co_icon=13.5)
        self.nut_truoc.setFixedSize(26, 26)
        self.nut_truoc.setToolTip("Bài trước")
        self.nut_truoc.setAccessibleName("Bài trước")
        self.nut_truoc.clicked.connect(self.yeu_cau_bai_truoc)

        self.nut_phat = _NutOverlay("play", co_icon=14.0, la_chinh=True)
        self.nut_phat.setFixedSize(32, 32)
        self.nut_phat.setToolTip("Phát / Tạm dừng")
        self.nut_phat.setAccessibleName("Phát hoặc tạm dừng")
        self.nut_phat.clicked.connect(self.yeu_cau_phat_dung)

        self.nut_sau = _NutOverlay("sau", co_icon=13.5)
        self.nut_sau.setFixedSize(26, 26)
        self.nut_sau.setToolTip("Bài sau")
        self.nut_sau.setAccessibleName("Bài sau")
        self.nut_sau.clicked.connect(self.yeu_cau_bai_sau)

        self.nut_loa = _NutOverlay("loa", co_icon=13.0)
        self.nut_loa.setFixedSize(24, 24)
        self.nut_loa.setToolTip("Tắt tiếng")
        self.nut_loa.setAccessibleName("Tắt hoặc bật tiếng")
        self.nut_loa.clicked.connect(self._on_bam_loa)

        self.thanh_am_luong = _ThanhAmLuongOverlay()
        self.thanh_am_luong.setRange(0, 100)
        self.thanh_am_luong.setValue(70)
        self.thanh_am_luong.setCursor(Qt.CursorShape.PointingHandCursor)
        self.thanh_am_luong.setAccessibleName("Âm lượng")
        self.thanh_am_luong.valueChanged.connect(self._on_doi_am_luong)

        hang_dieu_khien = QHBoxLayout()
        hang_dieu_khien.setContentsMargins(0, 0, 0, 0)
        hang_dieu_khien.setSpacing(4)
        hang_dieu_khien.addWidget(self.nut_yeu_thich)
        hang_dieu_khien.addWidget(self.nut_truoc)
        hang_dieu_khien.addWidget(self.nut_phat)
        hang_dieu_khien.addWidget(self.nut_sau)
        hang_dieu_khien.addStretch(1)
        hang_dieu_khien.addWidget(self.nut_loa)
        hang_dieu_khien.addWidget(self.thanh_am_luong)

        cot_phai = QVBoxLayout()
        cot_phai.setContentsMargins(0, 0, 0, 0)
        cot_phai.setSpacing(6)
        cot_phai.addLayout(hang_ten)
        cot_phai.addLayout(hang_dieu_khien)

        goc = QHBoxLayout(self)
        goc.setContentsMargins(
            LE_BONG + 12, LE_BONG + 10, LE_BONG + 12, LE_BONG + 12
        )
        goc.setSpacing(12)
        goc.addWidget(self.anh_bia, 0, Qt.AlignmentFlag.AlignVCenter)
        goc.addLayout(cot_phai, 1)

    def vi_tri_goc_mac_dinh(self) -> QPoint:
        man = QGuiApplication.primaryScreen()
        if man is None:
            return QPoint(0, 0)
        vung = man.availableGeometry()
        x = vung.right() - self.width() + 1 - LE_GOC_MAN_HINH_X + LE_BONG
        y = vung.bottom() - self.height() + 1 - LE_GOC_MAN_HINH_Y + LE_BONG
        return QPoint(x, y)

    def dat_o_goc(self) -> None:
        self._vi_tri_dich = self.vi_tri_goc_mac_dinh()
        self.move(self._vi_tri_dich)

    def hien_muot(self) -> None:
        if not self._da_tu_keo:
            self._vi_tri_dich = self.vi_tri_goc_mac_dinh()
        else:
            self._vi_tri_dich = self.pos()
        if thoi_luong_ms(200) == 0:
            self.setWindowOpacity(1.0)
            self.move(self._vi_tri_dich)
            self.show()
            return
        self.setWindowOpacity(0.0)
        self.move(self._vi_tri_dich.x(), self._vi_tri_dich.y() + 10)
        self.show()
        self._anim_hien.stop()
        self._anim_hien.setDuration(thoi_luong_ms(200))
        self._anim_hien.setStartValue(0.0)
        self._anim_hien.setEndValue(1.0)
        self._anim_hien.start()

    def _on_buoc_hien(self, v) -> None:
        t = float(v)
        self.setWindowOpacity(t)
        self.move(self._vi_tri_dich.x(), int(round(self._vi_tri_dich.y() + (1.0 - t) * 10)))

    def an_muot(self) -> None:
        self._anim_hien.stop()
        self.hide()

    def _cat_chu(self, nhan: QLabel, chu: str, rong: int = 200) -> None:
        nhan.setText(
            nhan.fontMetrics().elidedText(chu, Qt.TextElideMode.ElideRight, rong)
        )
        nhan.setToolTip(chu)

    def dang_chay_timer(self) -> bool:
        return self._timer_nen.isActive()

    def _dong_bo_timer_nen(self) -> None:
        if self.isVisible():
            if not self._timer_nen.isActive():
                self._timer_nen.start()
        elif self._timer_nen.isActive():
            self._timer_nen.stop()

    def _nhip_nen_dong(self) -> None:
        buoc = 0.032 if self._dang_phat else 0.016
        self._pha = (self._pha + buoc) % (2.0 * math.pi * 12.0)
        self._buf_nen_dong = ve_nen_dong_len_buffer(
            self._cac_mau, self._nen_bia_mo, self._pha, 120, 36
        )
        self.update()

    def _on_buoc_chuyen_nen(self, v) -> None:
        self._ti_le_chuyen_nen = float(v)
        self.update()

    def _on_xong_chuyen_nen(self) -> None:
        self._buf_nen_cu = None
        self._ti_le_chuyen_nen = 1.0
        self.update()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._dong_bo_timer_nen()

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        self._dong_bo_timer_nen()

    def _tai_nen_mo(self, cover_path: str | None) -> None:
        if cover_path == self._khoa_nen_mo:
            return
        self._khoa_nen_mo = cover_path
        snapshot = QPixmap(self._buf_nen_dong)
        self._nen_mo = None
        pm_nguon: QPixmap | None = None
        if cover_path and self.cache is not None:
            pm_nguon = self.cache.lay(cover_path, 128)
            if pm_nguon is not None and not pm_nguon.isNull():
                self._nen_mo = _lam_mo_nen_anh_bia(pm_nguon, RONG_THE, CAO_THE)

        self._cac_mau = bang_mau_anh_bia(pm_nguon)
        self._nen_bia_mo = _tao_nen_bia_mo_song(pm_nguon)
        self._buf_nen_dong = ve_nen_dong_len_buffer(
            self._cac_mau, self._nen_bia_mo, self._pha, 120, 36
        )
        if self.isVisible():
            self._buf_nen_cu = snapshot
            self._ti_le_chuyen_nen = 0.0
            self._anim_nen.stop()
            self._anim_nen.setDuration(650)
            self._anim_nen.setStartValue(0.0)
            self._anim_nen.setEndValue(1.0)
            self._anim_nen.start()
        else:
            self._buf_nen_cu = None
            self._ti_le_chuyen_nen = 1.0
        self.update()

    def dat_bai(self, track) -> None:
        if track is None:
            self._track_id = None
            self.nhan_ten.setText("Chưa phát bài nào")
            self.nhan_nghe_si.setText("Mousike")
            self.anh_bia.setPixmap(_bia_mac_dinh(CO_BIA))
            self._tai_nen_mo(None)
            self._vi_tri_ms = 0
            self._thoi_luong_ms = 0
            self.nut_yeu_thich.blockSignals(True)
            self.nut_yeu_thich.setChecked(False)
            self.nut_yeu_thich.dat_icon("tim")
            self.nut_yeu_thich.blockSignals(False)
            self.update()
            return

        self._track_id = getattr(track, "id", None)
        yt = bool(getattr(track, "is_favorite", False))
        self.nut_yeu_thich.blockSignals(True)
        self.nut_yeu_thich.setChecked(yt)
        self.nut_yeu_thich.dat_icon("tim_day" if yt else "tim")
        self.nut_yeu_thich.blockSignals(False)

        self._cat_chu(self.nhan_ten, track.title, 200)
        self._cat_chu(self.nhan_nghe_si, track.artist, 200)
        pm = (
            self.cache.lay_bo_goc(track.cover_path, CO_BIA, CO_BIA, BO_GOC_BIA)
            if self.cache is not None
            else None
        )
        self.anh_bia.setPixmap(pm if pm is not None else _bia_mac_dinh(CO_BIA, track.title))
        self._tai_nen_mo(track.cover_path)
        if track.duration_sec > 0:
            self._thoi_luong_ms = track.duration_sec * 1000
        self.update()

    def dat_trang_thai(self, trang_thai: str) -> None:
        self._dang_phat = trang_thai == "playing"
        self.nut_phat.dat_icon("pause" if self._dang_phat else "play")
        self.update()

    def dat_vi_tri(self, ms: int) -> None:
        self._vi_tri_ms = max(0, int(ms))
        if self.isVisible():
            self.update()

    def dat_thoi_luong(self, ms: int) -> None:
        self._thoi_luong_ms = max(0, int(ms))
        if self.isVisible():
            self.update()

    def _on_bam_yeu_thich(self) -> None:
        if self._track_id is None:
            self.nut_yeu_thich.setChecked(False)
            return
        yt = self.nut_yeu_thich.isChecked()
        self.nut_yeu_thich.dat_icon("tim_day" if yt else "tim")
        self.yeu_cau_doi_yeu_thich.emit(self._track_id, yt)

    def _cap_nhat_icon_loa(self, muc: int) -> None:
        if muc <= 0:
            self.nut_loa.dat_icon("loa_tat")
            self.nut_loa.setToolTip("Bật tiếng")
        elif muc <= 45:
            self.nut_loa.dat_icon("loa_vua")
            self.nut_loa.setToolTip(f"Tắt tiếng ({muc}%)")
        else:
            self.nut_loa.dat_icon("loa")
            self.nut_loa.setToolTip(f"Tắt tiếng ({muc}%)")

    def dat_am_luong(self, muc: int) -> None:
        gia_tri = max(0, min(100, int(muc)))
        if gia_tri > 0:
            self._am_luong_truoc_tat = gia_tri
        self.thanh_am_luong.blockSignals(True)
        self.thanh_am_luong.setValue(gia_tri)
        self.thanh_am_luong.blockSignals(False)
        self._cap_nhat_icon_loa(gia_tri)

    def _on_doi_am_luong(self, muc: int) -> None:
        if muc > 0:
            self._am_luong_truoc_tat = muc
        self._cap_nhat_icon_loa(muc)
        self.yeu_cau_am_luong.emit(muc)

    def _on_bam_loa(self) -> None:
        if self.thanh_am_luong.value() > 0:
            self._am_luong_truoc_tat = self.thanh_am_luong.value()
            self.thanh_am_luong.setValue(0)
        else:
            self.thanh_am_luong.setValue(max(10, self._am_luong_truoc_tat))

    def _on_the_hover(self, v) -> None:
        self._the_hover = float(v)
        self.nut_mo_rong.dat_the_hover(self._the_hover)
        self.nut_an.dat_the_hover(self._the_hover)

    def enterEvent(self, event) -> None:
        self._anim_hover.stop()
        self._anim_hover.setDuration(thoi_luong_ms(THOI_LUONG_TRANG_THAI_MS))
        self._anim_hover.setStartValue(self._the_hover)
        self._anim_hover.setEndValue(1.0)
        self._anim_hover.start()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._anim_hover.stop()
        self._anim_hover.setDuration(thoi_luong_ms(THOI_LUONG_TRANG_THAI_MS))
        self._anim_hover.setStartValue(self._the_hover)
        self._anim_hover.setEndValue(0.0)
        self._anim_hover.start()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._diem_keo = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._diem_keo is not None and (event.buttons() & Qt.MouseButton.LeftButton):
            self._da_tu_keo = True
            self.move(event.globalPosition().toPoint() - self._diem_keo)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        self._diem_keo = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.yeu_cau_hien_cua_so.emit()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def wheelEvent(self, event) -> None:
        buoc = 5 if event.angleDelta().y() > 0 else -5
        moi = max(0, min(100, self.thanh_am_luong.value() + buoc))
        self.thanh_am_luong.setValue(moi)
        event.accept()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        the = QRectF(LE_BONG, LE_BONG, RONG_THE, CAO_THE)

        p.setPen(Qt.PenStyle.NoPen)
        for buoc in range(5, 0, -1):
            mo_rong = buoc * 1.2
            lech_y = buoc * 0.75
            alpha = int(round(28 * ((6 - buoc) / 5.0) ** 2.0))
            bong = the.adjusted(-mo_rong, -mo_rong * 0.5 + lech_y, mo_rong, mo_rong + lech_y)
            p.setBrush(QBrush(QColor(0, 0, 0, alpha)))
            p.drawRoundedRect(
                bong, BO_GOC_THE + mo_rong * 0.5, BO_GOC_THE + mo_rong * 0.5
            )

        duong = QPainterPath()
        duong.addRoundedRect(the, BO_GOC_THE, BO_GOC_THE)

        p.save()
        p.setClipPath(duong)
        if self._buf_nen_cu is not None and self._ti_le_chuyen_nen < 1.0:
            p.drawPixmap(the.toRect(), self._buf_nen_cu)
            p.setOpacity(max(0.0, min(1.0, self._ti_le_chuyen_nen)))
            p.drawPixmap(the.toRect(), self._buf_nen_dong)
            p.setOpacity(1.0)
        else:
            p.drawPixmap(the.toRect(), self._buf_nen_dong)

        lop_kinh = QLinearGradient(the.left(), the.top(), the.right(), the.bottom())
        lop_kinh.setColorAt(0.0, QColor(10, 11, 16, 56))
        lop_kinh.setColorAt(0.50, QColor(10, 11, 16, 94))
        lop_kinh.setColorAt(1.0, QColor(9, 10, 14, 132))
        p.fillRect(the, QBrush(lop_kinh))

        y_tien = the.bottom() - 3.0
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(QColor(255, 255, 255, 28)))
        p.drawRect(QRectF(the.left(), y_tien, the.width(), 3.0))
        if self._thoi_luong_ms > 0 and self._vi_tri_ms > 0:
            ti_le = max(0.0, min(1.0, self._vi_tri_ms / self._thoi_luong_ms))
            p.setBrush(QBrush(QColor(MAU["nhan_sang"])))
            p.drawRect(QRectF(the.left(), y_tien, the.width() * ti_le, 3.0))

        p.restore()

        p.setPen(QPen(QColor(255, 255, 255, 36), 1.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(
            the.adjusted(0.5, 0.5, -0.5, -0.5), BO_GOC_THE - 0.5, BO_GOC_THE - 0.5
        )
        p.end()
