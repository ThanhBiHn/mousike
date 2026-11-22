"""The noi bat dau thu vien (Hero Banner) voi nen anh bia lam mo.

Ap dung ngon ngu thiet ke Apple Music / Emil Kowalski:
- Nen la chinh anh bia bai dang nghe (hoac bai dau tien trong thu vien) duoc
  lam mo muot ma, phu lop kinh toi gradient giu tuong phan chu sac net.
- Bo goc dong tam: the ngoai 14px, le 12px -> anh bia 80x80 bo 8px.
- Khong bao gio day rong minimumWidth cua cua so (chu tu dong elide).
"""

from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt, QVariantAnimation, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetrics,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PySide6.QtWidgets import QSizePolicy, QWidget

from musicplayer.library import Track
from musicplayer.ui.covers import BoNhoDemAnhBia
from musicplayer.ui.mini_overlay import _lam_mo_nen_anh_bia
from musicplayer.ui.motion import duong_cong_ease_out
from musicplayer.ui.theme import MAU
from musicplayer.ui.vector_icons import ve_icon_vector

CAO_BANNER = 104
BO_GOC_THE = 14.0
CO_BIA = 80
BO_GOC_BIA = 8.0
LE_TRONG = 12


def _dinh_dang_giay(giay: int) -> str:
    m, s = divmod(max(0, int(giay)), 60)
    return f"{m}:{s:02d}"


class TheNoiBat(QWidget):
    """Banner anh bia noi bat phia tren danh sach bai hat."""

    yeu_cau_phat_dung = Signal()

    def __init__(self, cache: BoNhoDemAnhBia, parent=None):
        super().__init__(parent)
        self.cache = cache
        self._track: Track | None = None
        self._dang_phat = False
        self._bia_sac: QPixmap | None = None
        self._nen_mo: QPixmap | None = None
        self._khoa_nen_mo: tuple[str, int, int] | None = None

        self._hover_nut = False
        self._dang_an_nut = False
        self._ty_le_nut = 1.0
        self._vung_nut = QRectF()

        self._anim_nut = QVariantAnimation(self)
        self._anim_nut.setDuration(110)
        self._anim_nut.setEasingCurve(duong_cong_ease_out())
        self._anim_nut.valueChanged.connect(self._on_ty_le_nut)

        self.setMinimumSize(0, 0)
        self.setMaximumHeight(CAO_BANNER)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setMouseTracking(True)

    def sizeHint(self) -> QSize:
        return QSize(0, CAO_BANNER)

    def minimumSizeHint(self) -> QSize:
        return QSize(0, 0)

    def _on_ty_le_nut(self, v) -> None:
        self._ty_le_nut = float(v)
        self.update()

    def _chay_ty_le_nut(self, dich: float) -> None:
        self._anim_nut.stop()
        self._anim_nut.setStartValue(self._ty_le_nut)
        self._anim_nut.setEndValue(dich)
        self._anim_nut.start()

    def dat_bai(self, track: Track | None) -> None:
        if track is self._track:
            return
        self._track = track
        if track is None:
            self._bia_sac = None
            self._nen_mo = None
            self._khoa_nen_mo = None
            self.update()
            return

        self._bia_sac = self.cache.lay(track.cover_path, CO_BIA)
        self._nen_mo = None
        self._khoa_nen_mo = None
        self.update()

    def dat_dang_phat(self, dang_phat: bool) -> None:
        moi = bool(dang_phat)
        if moi != self._dang_phat:
            self._dang_phat = moi
            self.update()

    def _dam_bao_nen_mo(self) -> QPixmap | None:
        if self._track is None or not self._track.cover_path:
            return None
        w = max(240, self.width())
        h = max(CAO_BANNER, self.height())
        khoa = (str(self._track.cover_path), w, h)
        if self._khoa_nen_mo == khoa and self._nen_mo is not None:
            return self._nen_mo

        pm_lon = self.cache.lay(self._track.cover_path, 220)
        if pm_lon is None or pm_lon.isNull():
            self._nen_mo = None
            self._khoa_nen_mo = khoa
            return None

        self._nen_mo = _lam_mo_nen_anh_bia(pm_lon, w, h)
        self._khoa_nen_mo = khoa
        return self._nen_mo

    def _tinh_vung_nut(self) -> QRectF:
        nut_w = 112.0 if self._dang_phat else 108.0
        nut_h = 36.0
        x = max(LE_TRONG + CO_BIA + 24.0, self.width() - LE_TRONG - 4.0 - nut_w)
        y = (self.height() - nut_h) / 2.0
        return QRectF(x, y, nut_w, nut_h)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        w = float(self.width())
        h = float(self.height())
        khung = QRectF(0.5, 0.5, w - 1.0, h - 1.0)

        duong = QPainterPath()
        duong.addRoundedRect(khung, BO_GOC_THE, BO_GOC_THE)

        p.save()
        p.setClipPath(duong)

        # 1. Nen anh bia lam mo hoac gradient am toi mac dinh
        nen_mo = self._dam_bao_nen_mo()
        if nen_mo is not None and not nen_mo.isNull():
            p.drawPixmap(0, 0, nen_mo)
        else:
            g_mac = QLinearGradient(0, 0, w, h)
            g_mac.setColorAt(0.0, QColor(MAU["nen_chon"]))
            g_mac.setColorAt(0.55, QColor(MAU["nen_phu"]))
            g_mac.setColorAt(1.0, QColor(MAU["nen"]))
            p.fillRect(khung, g_mac)

            # Quanh sang nhe o goc trai-tren khi chua co anh bia
            glow = QRadialGradient(w * 0.14, h * 0.3, w * 0.42)
            c_glow = QColor(MAU["nhan"])
            c_glow.setAlpha(46)
            glow.setColorAt(0.0, c_glow)
            glow.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.fillRect(khung, glow)

        # 2. Lop kinh mo obsidian bao dam do tuong phan chu cao tren moi anh bia
        scrim = QLinearGradient(0, 0, w, 0)
        scrim.setColorAt(0.0, QColor(12, 12, 18, 198))
        scrim.setColorAt(0.42, QColor(14, 14, 21, 148))
        scrim.setColorAt(1.0, QColor(12, 12, 18, 215))
        p.fillRect(khung, scrim)

        # Lop toi nhe phia duoi de tang chieu sau
        scrim_doc = QLinearGradient(0, 0, 0, h)
        scrim_doc.setColorAt(0.0, QColor(255, 255, 255, 16))
        scrim_doc.setColorAt(0.35, QColor(0, 0, 0, 0))
        scrim_doc.setColorAt(1.0, QColor(0, 0, 0, 72))
        p.fillRect(khung, scrim_doc)

        # 3. Anh bia sac net 80x80 dong tam ben trai
        o_bia = QRectF(LE_TRONG, (h - CO_BIA) / 2.0, CO_BIA, CO_BIA)
        # Bong do nhe duoi anh bia
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 90))
        p.drawRoundedRect(
            o_bia.adjusted(0, 3, 0, 4), BO_GOC_BIA + 1, BO_GOC_BIA + 1
        )

        duong_bia = QPainterPath()
        duong_bia.addRoundedRect(o_bia, BO_GOC_BIA, BO_GOC_BIA)
        p.save()
        p.setClipPath(duong_bia)
        if self._bia_sac is not None and not self._bia_sac.isNull():
            p.drawPixmap(o_bia.toRect(), self._bia_sac)
        else:
            g_bia = QLinearGradient(o_bia.topLeft(), o_bia.bottomRight())
            g_bia.setColorAt(0.0, QColor(MAU["nen_chon"]))
            g_bia.setColorAt(1.0, QColor(MAU["nen_phu"]))
            p.fillRect(o_bia, g_bia)
            chu_dau = (self._track.title[:1].upper() if self._track and self._track.title else "M")
            f_dau = QFont("Segoe UI")
            f_dau.setPixelSize(26)
            f_dau.setWeight(QFont.Weight.DemiBold)
            p.setFont(f_dau)
            p.setPen(QColor(MAU["nhan_sang"]))
            p.drawText(o_bia, Qt.AlignmentFlag.AlignCenter, chu_dau)
        p.restore()

        # Vien specular 1px quanh anh bia
        p.setPen(QPen(QColor(255, 255, 255, 42), 1.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(o_bia.adjusted(0.5, 0.5, -0.5, -0.5), BO_GOC_BIA, BO_GOC_BIA)

        # 4. Nut Phat / Tam dung vien thuoc ben phai
        self._vung_nut = self._tinh_vung_nut()
        p.save()
        tam = self._vung_nut.center()
        p.translate(tam)
        p.scale(self._ty_le_nut, self._ty_le_nut)
        p.translate(-tam)

        r_nut = self._vung_nut.height() / 2.0
        nen_nut = QColor(255, 255, 255, 245 if self._hover_nut else 232)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(nen_nut))
        p.drawRoundedRect(self._vung_nut, r_nut, r_nut)

        mau_chu_nut = QColor(MAU["nen"])
        o_icon = QRectF(
            self._vung_nut.left() + 14.0,
            self._vung_nut.center().y() - 7.0,
            14.0,
            14.0,
        )
        ve_icon_vector(
            p,
            "pause" if self._dang_phat else "play",
            o_icon,
            mau_chu_nut,
            co=12.0,
        )
        f_nut = QFont("Segoe UI")
        f_nut.setPixelSize(12)
        f_nut.setWeight(QFont.Weight.DemiBold)
        p.setFont(f_nut)
        p.setPen(mau_chu_nut)
        o_chu_nut = QRectF(
            o_icon.right() + 5.0,
            self._vung_nut.top(),
            self._vung_nut.right() - o_icon.right() - 14.0,
            self._vung_nut.height(),
        )
        p.drawText(
            o_chu_nut,
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
            "Tạm dừng" if self._dang_phat else "Phát ngay",
        )
        p.restore()

        # 5. Cum chu ben canh anh bia
        chu_x = o_bia.right() + 16.0
        chu_w = max(40.0, self._vung_nut.left() - chu_x - 16.0)

        # Dong eyebrow nho
        f_eyebrow = QFont("Segoe UI")
        f_eyebrow.setPixelSize(10)
        f_eyebrow.setWeight(QFont.Weight.Bold)
        f_eyebrow.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 0.8)
        p.setFont(f_eyebrow)
        if self._dang_phat:
            p.setPen(QColor(MAU["nhan_sang"]))
            eyebrow = "● ĐANG PHÁT"
        else:
            p.setPen(QColor(215, 218, 232, 185))
            eyebrow = "SẴN SÀNG PHÁT"
        p.drawText(
            QRectF(chu_x, o_bia.top() + 3.0, chu_w, 16.0),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            eyebrow,
        )

        # Ten bai hat
        ten_bai = self._track.title if self._track else "Chưa chọn bài hát"
        f_ten = QFont("Segoe UI")
        f_ten.setPixelSize(18)
        f_ten.setWeight(QFont.Weight.Bold)
        p.setFont(f_ten)
        p.setPen(QColor(255, 255, 255, 245))
        ten_cat = QFontMetrics(f_ten).elidedText(
            ten_bai, Qt.TextElideMode.ElideRight, int(chu_w)
        )
        p.drawText(
            QRectF(chu_x, o_bia.top() + 23.0, chu_w, 28.0),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            ten_cat,
        )

        # Nghe si + thoi luong
        if self._track:
            phu = self._track.artist or "Không rõ nghệ sĩ"
            if self._track.duration_sec > 0:
                phu = f"{phu} · {_dinh_dang_giay(self._track.duration_sec)}"
        else:
            phu = "Chọn một bài bên dưới để thưởng thức"
        f_phu = QFont("Segoe UI")
        f_phu.setPixelSize(12)
        p.setFont(f_phu)
        p.setPen(QColor(215, 218, 232, 195))
        phu_cat = QFontMetrics(f_phu).elidedText(
            phu, Qt.TextElideMode.ElideRight, int(chu_w)
        )
        p.drawText(
            QRectF(chu_x, o_bia.top() + 53.0, chu_w, 20.0),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            phu_cat,
        )

        p.restore()

        # 6. Vien ngoai 1px specular hairline
        p.setPen(QPen(QColor(255, 255, 255, 28), 1.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(khung, BO_GOC_THE, BO_GOC_THE)

    def mouseMoveEvent(self, event) -> None:
        pos = event.position()
        trong_nut = self._vung_nut.contains(pos)
        if trong_nut != self._hover_nut:
            self._hover_nut = trong_nut
            self.setCursor(
                Qt.CursorShape.PointingHandCursor
                if trong_nut
                else Qt.CursorShape.ArrowCursor
            )
            self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event) -> None:
        if self._hover_nut or self._dang_an_nut:
            self._hover_nut = False
            self._dang_an_nut = False
            self._chay_ty_le_nut(1.0)
            self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._vung_nut.contains(
            event.position()
        ):
            self._dang_an_nut = True
            self._chay_ty_le_nut(0.95)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if self._dang_an_nut and event.button() == Qt.MouseButton.LeftButton:
            self._dang_an_nut = False
            self._chay_ty_le_nut(1.0)
            if self._vung_nut.contains(event.position()):
                self.yeu_cau_phat_dung.emit()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.yeu_cau_phat_dung.emit()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)
