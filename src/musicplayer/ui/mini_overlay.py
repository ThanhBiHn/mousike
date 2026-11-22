"""Thanh dieu khien noi nho gon (Mini Overlay) o goc duoi-phai khi thu gon app.

Thiet ke theo triet ly Apple Music / Emil Kowalski:
- Nen la chinh anh bia bai hat duoc lam mo (Gaussian blur) phu lop kinh toi
  gradient, giup moi bai hat mang bau khong khi mau sac rieng nhung chu va
  nut bam van dat tuong phan cao tren ca nen sang lan nen toi.
- Bo goc dong tam: the ngoai 18px, le 10px -> anh bia sac net 56x56 bo 8px.
- Day du thao tac nhanh: Doi bai (truoc/sau), Phat/Dung, Am luong (thanh truot
  + cuon chuot), thanh tien trinh sieu manh om sat day the, keo di chuyen duoc
  va bam dup de mo lai cua so chinh.
"""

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

from musicplayer.ui.covers import BoNhoDemAnhBia
from musicplayer.ui.motion import (
    THOI_LUONG_TRANG_THAI_MS,
    NutCoPhanHoi,
    ThanhTruotMuot,
    _tron_mau,
    duong_cong_ease_out,
)
from musicplayer.ui.theme import MAU
from musicplayer.ui.vector_icons import ve_icon_vector

# Kich thuoc the noi + vung dem bong do trong suot xung quanh.
RONG_THE = 336
CAO_THE = 84
LE_BONG = 12
BO_GOC_THE = 18.0
CO_BIA = 58
BO_GOC_BIA = 9.0
LE_GOC_MAN_HINH_X = 14
LE_GOC_MAN_HINH_Y = 12


def _lam_mo_nen_anh_bia(pm: QPixmap, rong: int, cao: int) -> QPixmap:
    """Tao nen mo (Gaussian blur) tu anh bia de phu kin the noi."""
    # Phong to phu kin khung (KeepAspectRatioByExpanding) roi cat giua.
    phong = pm.scaled(
        rong + 32,
        cao + 32,
        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        Qt.TransformationMode.SmoothTransformation,
    )
    x0 = max(0, (phong.width() - (rong + 32)) // 2)
    y0 = max(0, (phong.height() - (cao + 32)) // 2)
    cat = phong.copy(x0, y0, rong + 32, cao + 32)

    canh = QGraphicsScene()
    muc = QGraphicsPixmapItem(cat)
    mo = QGraphicsBlurEffect()
    mo.setBlurRadius(26.0)
    mo.setBlurHints(QGraphicsBlurEffect.BlurHint.QualityHint)
    muc.setGraphicsEffect(mo)
    canh.addItem(muc)

    ket_qua = QPixmap(rong, cao)
    ket_qua.fill(QColor(MAU["nen_phu"]))
    p = QPainter(ket_qua)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    canh.render(
        p,
        QRectF(0, 0, rong, cao),
        QRectF(16, 16, rong, cao),
    )
    p.end()
    return ket_qua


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
    f.setPixelSize(20)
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
    """Anh bia bo goc co nhip song am 3 cot ve de len goc duoi-phai khi dang phat."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(CO_BIA, CO_BIA)
        self.setStyleSheet("background: transparent;")
        self._dang_phat = False
        self._pha = 0.0

    def dat_song(self, dang_phat: bool, pha: float = 0.0) -> None:
        self._dang_phat = dang_phat
        self._pha = pha
        self.update()

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        # Vien kinh mong 1px quanh anh bia sac net
        p.setPen(QPen(QColor(255, 255, 255, 42), 1.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(
            QRectF(0.5, 0.5, CO_BIA - 1.0, CO_BIA - 1.0), BO_GOC_BIA, BO_GOC_BIA
        )
        if self._dang_phat:
            gx = CO_BIA - 18.0
            gy = CO_BIA - 15.0
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(QColor(9, 10, 15, 195)))
            p.drawRoundedRect(QRectF(gx - 3.0, gy - 2.0, 17.0, 13.0), 4.0, 4.0)
            p.setBrush(QBrush(QColor(MAU["nhan_sang"])))
            for i, goc_cao in enumerate((0.45, 0.85, 0.55)):
                ti = (
                    0.32 + 0.63 * (0.5 + 0.5 * math.sin(self._pha + i * 1.45))
                    if self._pha
                    else goc_cao
                )
                h = 8.5 * ti
                p.drawRoundedRect(
                    QRectF(gx + i * 4.0, gy + 9.0 - h, 2.3, h), 1.15, 1.15
                )
        p.end()


class _NutOverlay(NutCoPhanHoi):
    """Nut vector sieu gon tren MiniOverlay co phan hoi nhan va hover em ai."""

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
        self._anim_hover.setDuration(THOI_LUONG_TRANG_THAI_MS)
        self._anim_hover.setEasingCurve(duong_cong_ease_out())
        self._anim_hover.valueChanged.connect(self._on_hover)

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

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
        self._anim_hover.setStartValue(self._muc_hover)
        self._anim_hover.setEndValue(1.0)
        self._anim_hover.start()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._anim_hover.stop()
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
            # Dia trang ngà sang noi bat tren nen anh bia mo.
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
                QColor(MAU["nen"]),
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
    """Thanh truot am luong nho gon tren nen kinh mo (sang va ro hon)."""

    def __init__(self, parent=None):
        super().__init__(Qt.Orientation.Horizontal, parent)
        self.setFixedSize(62, 18)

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
            r = 4.6 * self._muc_lo
            p.setBrush(QBrush(QColor(255, 255, 255)))
            p.setPen(QPen(QColor(0, 0, 0, 110), 1.0))
            p.drawEllipse(QPointF(le + rong * ti_le, giua_y), r, r)
        p.end()


class MiniOverlay(QWidget):
    """Cua so noi nho gon o goc duoi-phai man hinh khi Mousike thu gon.

    Chi phat tin hieu, khong cam truc tiep Playback - giong khuon PlayerBar
    va TrayIcon de tach bach hoan toan va de test.
    """

    yeu_cau_phat_dung = Signal()
    yeu_cau_bai_sau = Signal()
    yeu_cau_bai_truoc = Signal()
    yeu_cau_am_luong = Signal(int)
    yeu_cau_hien_cua_so = Signal()

    def __init__(self, cache: BoNhoDemAnhBia | None = None, parent=None):
        super().__init__(parent)
        self.cache = cache
        self._dang_phat = False
        self._vi_tri_ms = 0
        self._thoi_luong_ms = 0
        self._am_luong_truoc_tat = 70
        self._nen_mo: QPixmap | None = None
        self._khoa_nen_mo: str | None = None
        self._diem_keo: QPoint | None = None
        self._da_tu_keo = False
        self._pha_song = 0.0

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setFixedSize(RONG_THE + 2 * LE_BONG, CAO_THE + 2 * LE_BONG)

        # Hieu ung hover the (hien nut mo rong & an muot 160ms).
        self._the_hover = 0.0
        self._anim_hover = QVariantAnimation(self)
        self._anim_hover.setDuration(THOI_LUONG_TRANG_THAI_MS)
        self._anim_hover.setEasingCurve(duong_cong_ease_out())
        self._anim_hover.valueChanged.connect(self._on_the_hover)

        # Hieu ung xuat hien truot nhe 10px + fade-in 200ms.
        self._anim_hien = QVariantAnimation(self)
        self._anim_hien.setDuration(200)
        self._anim_hien.setEasingCurve(duong_cong_ease_out())
        self._anim_hien.valueChanged.connect(self._on_buoc_hien)
        self._vi_tri_dich = QPoint(0, 0)

        # Nhip song nhac nhe tren goc anh bia khi dang phat.
        self._nhip_song = QTimer(self)
        self._nhip_song.setInterval(160)
        self._nhip_song.timeout.connect(self._on_nhip_song)

        # --- Bo cuc ben trong the ---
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
        self.nut_mo_rong.clicked.connect(self.yeu_cau_hien_cua_so)

        self.nut_an = _NutOverlay("dong", co_icon=10.5, mo_khi_nghi=True)
        self.nut_an.setFixedSize(22, 22)
        self.nut_an.setToolTip("Ẩn thanh nổi")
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

        self.nut_truoc = _NutOverlay("truoc", co_icon=13.0)
        self.nut_truoc.setFixedSize(26, 26)
        self.nut_truoc.setToolTip("Bài trước")
        self.nut_truoc.clicked.connect(self.yeu_cau_bai_truoc)

        self.nut_phat = _NutOverlay("play", co_icon=13.5, la_chinh=True)
        self.nut_phat.setFixedSize(30, 30)
        self.nut_phat.setToolTip("Phát / Tạm dừng")
        self.nut_phat.clicked.connect(self.yeu_cau_phat_dung)

        self.nut_sau = _NutOverlay("sau", co_icon=13.0)
        self.nut_sau.setFixedSize(26, 26)
        self.nut_sau.setToolTip("Bài sau")
        self.nut_sau.clicked.connect(self.yeu_cau_bai_sau)

        self.nut_loa = _NutOverlay("loa", co_icon=13.0)
        self.nut_loa.setFixedSize(24, 24)
        self.nut_loa.setToolTip("Tắt tiếng")
        self.nut_loa.clicked.connect(self._on_bam_loa)

        self.thanh_am_luong = _ThanhAmLuongOverlay()
        self.thanh_am_luong.setRange(0, 100)
        self.thanh_am_luong.setValue(70)
        self.thanh_am_luong.setCursor(Qt.CursorShape.PointingHandCursor)
        self.thanh_am_luong.valueChanged.connect(self._on_doi_am_luong)

        hang_dieu_khien = QHBoxLayout()
        hang_dieu_khien.setContentsMargins(0, 0, 0, 0)
        hang_dieu_khien.setSpacing(4)
        hang_dieu_khien.addWidget(self.nut_truoc)
        hang_dieu_khien.addWidget(self.nut_phat)
        hang_dieu_khien.addWidget(self.nut_sau)
        hang_dieu_khien.addStretch(1)
        hang_dieu_khien.addWidget(self.nut_loa)
        hang_dieu_khien.addWidget(self.thanh_am_luong)

        cot_phai = QVBoxLayout()
        cot_phai.setContentsMargins(0, 0, 0, 0)
        cot_phai.setSpacing(4)
        cot_phai.addLayout(hang_ten)
        cot_phai.addLayout(hang_dieu_khien)

        goc = QHBoxLayout(self)
        goc.setContentsMargins(
            LE_BONG + 12, LE_BONG + 10, LE_BONG + 12, LE_BONG + 11
        )
        goc.setSpacing(12)
        goc.addWidget(self.anh_bia, 0, Qt.AlignmentFlag.AlignVCenter)
        goc.addLayout(cot_phai, 1)

    # --- Vi tri & xuat hien -------------------------------------------------

    def vi_tri_goc_mac_dinh(self) -> QPoint:
        """Goc duoi-phai man hinh chinh, nam gon ngay tren thanh tac vu Windows."""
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
        """Hien thanh noi voi hieu ung truot len 10px va hien mo trong 200ms."""
        if not self._da_tu_keo:
            self._vi_tri_dich = self.vi_tri_goc_mac_dinh()
        else:
            self._vi_tri_dich = self.pos()
        self.setWindowOpacity(0.0)
        self.move(self._vi_tri_dich.x(), self._vi_tri_dich.y() + 10)
        self.show()
        self._anim_hien.stop()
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

    # --- Cap nhat du lieu tu Playback ---------------------------------------

    def _cat_chu(self, nhan: QLabel, chu: str, rong: int = 196) -> None:
        nhan.setText(
            nhan.fontMetrics().elidedText(chu, Qt.TextElideMode.ElideRight, rong)
        )
        nhan.setToolTip(chu)

    def _tai_nen_mo(self, cover_path: str | None) -> None:
        if cover_path == self._khoa_nen_mo:
            return
        self._khoa_nen_mo = cover_path
        self._nen_mo = None
        if not cover_path or self.cache is None:
            self.update()
            return
        duong = self.cache.covers_dir / cover_path
        if duong.is_file():
            pm = QPixmap(str(duong))
            if not pm.isNull():
                self._nen_mo = _lam_mo_nen_anh_bia(pm, RONG_THE, CAO_THE)
        self.update()

    def dat_bai(self, track) -> None:
        if track is None:
            self.nhan_ten.setText("Chưa phát bài nào")
            self.nhan_nghe_si.setText("Mousike")
            self.anh_bia.setPixmap(_bia_mac_dinh(CO_BIA))
            self._tai_nen_mo(None)
            self._vi_tri_ms = 0
            self._thoi_luong_ms = 0
            self.update()
            return

        self._cat_chu(self.nhan_ten, track.title, 196)
        self._cat_chu(self.nhan_nghe_si, track.artist, 196)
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
        if self._dang_phat:
            if not self._nhip_song.isActive():
                self._nhip_song.start()
        else:
            self._nhip_song.stop()
            self._pha_song = 0.0
        self.anh_bia.dat_song(self._dang_phat, self._pha_song)
        self.update()

    def dat_vi_tri(self, ms: int) -> None:
        self._vi_tri_ms = max(0, int(ms))
        if self.isVisible():
            self.update()

    def dat_thoi_luong(self, ms: int) -> None:
        self._thoi_luong_ms = max(0, int(ms))
        if self.isVisible():
            self.update()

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

    def _on_nhip_song(self) -> None:
        if not self.isVisible():
            return
        self._pha_song = (self._pha_song + 0.5) % 62.8318
        self.anh_bia.dat_song(self._dang_phat, self._pha_song)

    # --- Tuong tac chuot (hover, keo di chuyen, cuon am luong, bam dup) -----

    def enterEvent(self, event) -> None:
        self._anim_hover.stop()
        self._anim_hover.setStartValue(self._the_hover)
        self._anim_hover.setEndValue(1.0)
        self._anim_hover.start()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._anim_hover.stop()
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

    # --- Ve nen anh bia mo + kinh toi + bong do + thanh tien trinh ----------

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        the = QRectF(LE_BONG, LE_BONG, RONG_THE, CAO_THE)

        # 1. Bong do mem 7 lop giam dan alpha (khong bi phan lop tren nen trang).
        p.setPen(Qt.PenStyle.NoPen)
        for buoc in range(7, 0, -1):
            mo_rong = buoc * 1.15
            lech_y = buoc * 0.72
            alpha = int(round(30 * ((8 - buoc) / 7.0) ** 2.1))
            bong = the.adjusted(-mo_rong, -mo_rong * 0.55 + lech_y, mo_rong, mo_rong + lech_y)
            p.setBrush(QBrush(QColor(0, 0, 0, alpha)))
            p.drawRoundedRect(
                bong, BO_GOC_THE + mo_rong * 0.55, BO_GOC_THE + mo_rong * 0.55
            )

        duong = QPainterPath()
        duong.addRoundedRect(the, BO_GOC_THE, BO_GOC_THE)

        # 2. Nen bai hat: anh bia lam mo hoac gradient obsidian co quang xanh.
        p.save()
        p.setClipPath(duong)
        if self._nen_mo is not None:
            p.drawPixmap(int(the.left()), int(the.top()), self._nen_mo)
            # Lop kinh toi gradient trai->phai: giu sac mau anh bia nhung dam bao
            # tuong phan chu & nut bam cao tren ca anh bia trang sang.
            lop_kinh = QLinearGradient(the.left(), the.top(), the.right(), the.bottom())
            lop_kinh.setColorAt(0.0, QColor(10, 11, 16, 115))
            lop_kinh.setColorAt(0.45, QColor(10, 11, 16, 170))
            lop_kinh.setColorAt(1.0, QColor(9, 10, 14, 210))
            p.fillRect(the, QBrush(lop_kinh))
        else:
            nen_g = QLinearGradient(the.left(), the.top(), the.right(), the.bottom())
            nen_g.setColorAt(0.0, QColor(24, 27, 42, 245))
            nen_g.setColorAt(1.0, QColor(11, 12, 18, 248))
            p.fillRect(the, QBrush(nen_g))
            quang = QRadialGradient(
                QPointF(the.left() + 56, the.top() + 34), 120.0
            )
            c1 = QColor(MAU["nhan"])
            c1.setAlpha(75)
            c2 = QColor(MAU["nhan"])
            c2.setAlpha(0)
            quang.setColorAt(0.0, c1)
            quang.setColorAt(1.0, c2)
            p.fillRect(the, QBrush(quang))

        # 3. Thanh tien trinh sieu manh 2.5px om sat day the.
        y_tien = the.bottom() - 2.5
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(QColor(255, 255, 255, 28)))
        p.drawRect(QRectF(the.left(), y_tien, the.width(), 2.5))
        if self._thoi_luong_ms > 0 and self._vi_tri_ms > 0:
            ti_le = max(0.0, min(1.0, self._vi_tri_ms / self._thoi_luong_ms))
            g_tien = QLinearGradient(the.left(), y_tien, the.right(), y_tien)
            g_tien.setColorAt(0.0, QColor(MAU["nhan"]))
            g_tien.setColorAt(1.0, QColor(MAU["nhan_sang"]))
            p.setBrush(QBrush(g_tien))
            p.drawRect(QRectF(the.left(), y_tien, the.width() * ti_le, 2.5))

        p.restore()

        # 4. Vien kinh 1px sang nhe o canh tren (specular highlight).
        vien_g = QLinearGradient(the.left(), the.top(), the.left(), the.bottom())
        vien_g.setColorAt(0.0, QColor(255, 255, 255, 64))
        vien_g.setColorAt(0.5, QColor(255, 255, 255, 24))
        vien_g.setColorAt(1.0, QColor(255, 255, 255, 14))
        p.setPen(QPen(QBrush(vien_g), 1.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(
            the.adjusted(0.5, 0.5, -0.5, -0.5), BO_GOC_THE - 0.5, BO_GOC_THE - 0.5
        )
        p.end()
