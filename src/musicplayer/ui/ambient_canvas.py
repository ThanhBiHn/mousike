"""Canvas nen dong Apple Music Mesh Blur dung chung cho toan bo cua so."""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, QVariantAnimation
from PySide6.QtGui import (
    QColor,
    QImage,
    QLinearGradient,
    QPainter,
    QPixmap,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QGraphicsBlurEffect,
    QGraphicsPixmapItem,
    QGraphicsScene,
    QWidget,
)

from musicplayer.ui.covers import bang_mau_anh_bia
from musicplayer.ui.motion import duong_cong_ease_out
from musicplayer.ui.theme import MAU, la_nen_sang

_RONG_BUFFER = 160
_CAO_BUFFER = 90
_CO_TILE_BIA = 144
_NHIP_TIMER_MS = 33  # ~30 FPS chuyen dong mem mai nhu Apple Music Blur


def _do_sang_anh(pm: QPixmap | None) -> float:
    """Uoc luong do sang [0..1] de dieu chinh scrim bao dam tuong phan chu trang."""
    if pm is None or pm.isNull():
        return 0.24
    nho = pm.toImage().scaled(
        12, 12, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.FastTransformation
    )
    if nho.isNull():
        return 0.24
    tong = 0.0
    dem = 0
    for y in range(nho.height()):
        for x in range(nho.width()):
            c = nho.pixelColor(x, y)
            tong += (0.2126 * c.red() + 0.7152 * c.green() + 0.0722 * c.blue()) / 255.0
            dem += 1
    return (tong / dem) if dem else 0.24


def _tao_nen_bia_mo_song(pm: QPixmap | None) -> QPixmap | None:
    """Render san 1 lan tile vuong mo co tang sac do de xoay/troi muot khong ton CPU."""
    if pm is None or pm.isNull():
        return None
    nho = pm.toImage().scaled(
        48, 48, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation
    )
    if nho.isNull():
        return None
    x0 = max(0, (nho.width() - 48) // 2)
    y0 = max(0, (nho.height() - 48) // 2)
    nho = nho.copy(x0, y0, 48, 48)
    if nho.format() != QImage.Format.Format_ARGB32:
        nho = nho.convertToFormat(QImage.Format.Format_ARGB32)

    # Day sac do de nen Apple Music Blur co mang mau song dong khi xoay/troi.
    for y in range(nho.height()):
        for x in range(nho.width()):
            c = nho.pixelColor(x, y)
            h, s, v, _ = c.getHsvF()
            if h >= 0.0:
                c = QColor.fromHsvF(
                    h,
                    min(0.96, max(0.25, s * 1.35)),
                    max(0.20, min(0.94, v * 1.12)),
                )
                nho.setPixelColor(x, y, c)

    pad = 16
    goc_pm = QPixmap.fromImage(nho).scaled(
        _CO_TILE_BIA + 2 * pad,
        _CO_TILE_BIA + 2 * pad,
        Qt.AspectRatioMode.IgnoreAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )
    canh = QGraphicsScene()
    muc = QGraphicsPixmapItem(goc_pm)
    mo = QGraphicsBlurEffect()
    mo.setBlurRadius(18.0)
    mo.setBlurHints(QGraphicsBlurEffect.BlurHint.PerformanceHint)
    muc.setGraphicsEffect(mo)
    canh.addItem(muc)

    ket_qua = QPixmap(_CO_TILE_BIA, _CO_TILE_BIA)
    ket_qua.fill(QColor(14, 12, 22))
    p = QPainter(ket_qua)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    canh.render(
        p,
        QRectF(0, 0, _CO_TILE_BIA, _CO_TILE_BIA),
        QRectF(pad, pad, _CO_TILE_BIA, _CO_TILE_BIA),
    )
    p.end()
    return ket_qua


def ve_nen_dong_len_buffer(
    cac_mau: tuple[QColor, QColor, QColor, QColor],
    nen_bia_mo: QPixmap | None,
    pha: float,
    rong: int = _RONG_BUFFER,
    cao: int = _CAO_BUFFER,
    che_do_sang: bool = False,
    tinh: bool = False,
) -> QPixmap:
    """Ve 1 khung nen dong Apple Music Blur (dung chung cho cua so chinh va MiniOverlay)."""
    w = float(rong)
    h = float(cao)
    buf = QPixmap(rong, cao)
    nen_goc = QColor(cac_mau[0]).darker(370) if not che_do_sang else QColor(MAU["nen"])
    buf.fill(nen_goc)

    p = QPainter(buf)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

    t = 0.0 if tinh else float(pha)

    # 1. Lop anh bia mo xoay cham tao ket cau huu co phia sau (giu do sau, khong rua troi tuong phan).
    if nen_bia_mo is not None and not nen_bia_mo.isNull():
        ban_kinh_ve = max(w, h) * 0.95
        o_ve = QRectF(-ban_kinh_ve, -ban_kinh_ve, ban_kinh_ve * 2.0, ban_kinh_ve * 2.0)

        p.save()
        p.setOpacity(0.42 if not che_do_sang else 0.28)
        p.translate(
            w * (0.5 + 0.16 * math.sin(t * 0.55)),
            h * (0.5 + 0.15 * math.cos(t * 0.45)),
        )
        p.rotate(math.degrees(t * 0.42))
        s1 = 1.06 + 0.14 * math.sin(t * 0.65)
        p.scale(s1, s1)
        p.drawPixmap(o_ve, nen_bia_mo, QRectF(nen_bia_mo.rect()))
        p.restore()
        p.setOpacity(1.0)

    # 2. Bon dam may mau: dai chu dao (slot 0) rong va noi bat hon, 3 dai tuong phan quet rong tao su khac biet ro.
    if not che_do_sang:
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)

    quy_dao = (
        (0.46, 0.48, 0.36, 0.32, 0.88, 0.56, 238, 0.0),
        (0.54, 0.44, -0.38, 0.36, 1.22, 0.44, 222, 1.9),
        (0.44, 0.56, 0.36, -0.34, 0.74, 0.46, 205, 3.5),
        (0.56, 0.52, -0.38, -0.32, 1.08, 0.40, 195, 5.2),
    )
    for idx, (cx, cy, ax, ay, toc_do, r_tl, alpha, lech) in enumerate(quy_dao):
        x = (cx + ax * math.sin(t * toc_do + lech)) * w
        y = (cy + ay * math.cos(t * toc_do * 0.82 + lech * 1.25)) * h
        ban_kinh = max(w, h) * (r_tl + 0.08 * math.sin(t * 0.75 + idx))
        orb = QRadialGradient(QPointF(x, y), ban_kinh)
        c_tam = QColor(cac_mau[idx])
        a_dung = int(alpha * 0.72) if tinh else alpha
        if che_do_sang:
            a_dung = int(a_dung * 0.45)
        c_tam.setAlpha(a_dung)
        c_giua = QColor(c_tam.red(), c_tam.green(), c_tam.blue(), int(a_dung * 0.46))
        c_ngoai = QColor(c_tam.red(), c_tam.green(), c_tam.blue(), int(a_dung * 0.11))
        c_vien = QColor(c_tam.red(), c_tam.green(), c_tam.blue(), 0)
        orb.setColorAt(0.0, c_tam)
        orb.setColorAt(0.42, c_giua)
        orb.setColorAt(0.76, c_ngoai)
        orb.setColorAt(1.0, c_vien)
        p.fillRect(QRectF(0, 0, w, h), orb)

    p.end()
    return buf


class NenDongToanCuaSo(QWidget):
    """Canvas nen dong Apple Music Blur toan app: 2 lop bia xoay nguoc + 4 luong sang troi."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("khung_trung_tam")
        self._kieu_nen = "mesh_dong"
        self._che_do_dang_phat = False
        self._dang_phat_nhac = False
        self._pha = 0.0
        self._do_sang_bia = 0.24
        self._khoa_bia: str | None = None
        self._mica_kha_dung = False

        self._cac_mau = bang_mau_anh_bia(None)
        self._nen_bia_mo: QPixmap | None = None
        self._buf_hien_tai = QPixmap(_RONG_BUFFER, _CAO_BUFFER)
        self._buf_cu: QPixmap | None = None
        self._ti_le_chuyen = 1.0

        self._anim_chuyen = QVariantAnimation(self)
        self._anim_chuyen.setEasingCurve(duong_cong_ease_out())
        self._anim_chuyen.valueChanged.connect(self._on_buoc_chuyen)
        self._anim_chuyen.finished.connect(self._on_xong_chuyen)

        self._timer = QTimer(self)
        self._timer.setInterval(_NHIP_TIMER_MS)
        self._timer.timeout.connect(self._nhip_chuyen_dong)

        self._dung_buffer_hien_tai()

    def dang_chay_timer(self) -> bool:
        return self._timer.isActive()

    def dat_kieu_nen(self, kieu: str, mica_kha_dung: bool = False) -> None:
        moi = kieu if kieu in ("mesh_dong", "mica", "tinh") else "mesh_dong"
        if moi == self._kieu_nen and mica_kha_dung == self._mica_kha_dung:
            self._dong_bo_timer()
            return
        self._kieu_nen = moi
        self._mica_kha_dung = bool(mica_kha_dung)
        self._dung_buffer_hien_tai()
        self._dong_bo_timer()
        self.update()

    def dat_che_do_dang_phat(self, bat: bool) -> None:
        moi = bool(bat)
        if moi == self._che_do_dang_phat:
            return
        self._che_do_dang_phat = moi
        self.update()

    def dat_dang_phat(self, dang_phat: bool) -> None:
        moi = bool(dang_phat)
        if moi == self._dang_phat_nhac:
            return
        self._dang_phat_nhac = moi
        self._dong_bo_timer()

    def lam_moi_theme(self) -> None:
        if self._khoa_bia is None:
            self._cac_mau = bang_mau_anh_bia(None)
        self._dung_buffer_hien_tai()
        self._dong_bo_timer()
        self.update()

    def dat_anh_bia(self, pm: QPixmap | None, khoa: str | None = None) -> None:
        if khoa == self._khoa_bia and (pm is not None) == (self._nen_bia_mo is not None):
            return
        self._khoa_bia = khoa
        snapshot = QPixmap(self._buf_hien_tai)

        self._cac_mau = bang_mau_anh_bia(pm)
        self._do_sang_bia = _do_sang_anh(pm)
        self._nen_bia_mo = _tao_nen_bia_mo_song(pm)
        self._dung_buffer_hien_tai()

        if self._kieu_nen != "tinh" and self.isVisible():
            self._buf_cu = snapshot
            self._ti_le_chuyen = 0.0
            self._anim_chuyen.stop()
            self._anim_chuyen.setDuration(650)
            self._anim_chuyen.setStartValue(0.0)
            self._anim_chuyen.setEndValue(1.0)
            self._anim_chuyen.start()
        else:
            self._buf_cu = None
            self._ti_le_chuyen = 1.0
        self.update()

    def _on_buoc_chuyen(self, val) -> None:
        self._ti_le_chuyen = float(val)
        self.update()

    def _on_xong_chuyen(self) -> None:
        self._buf_cu = None
        self._ti_le_chuyen = 1.0
        self.update()

    def _dong_bo_timer(self) -> None:
        """Chay nen dong khi nguoi dung chon mesh_dong va cua so dang hien (ngu 0% CPU khi an/thu nho)."""
        cua_so = self.window()
        bi_thu_nho = bool(cua_so.isMinimized()) if cua_so is not None else False
        nen_chay = (
            self._kieu_nen == "mesh_dong"
            and self.isVisible()
            and not bi_thu_nho
        )
        if nen_chay:
            if not self._timer.isActive():
                self._timer.start()
        elif self._timer.isActive():
            self._timer.stop()

    def _nhip_chuyen_dong(self) -> None:
        # Chay nhip troi nhanh, song dong khi dang phat nhac; tho diu nhe khi tam dung.
        buoc = 0.032 if self._dang_phat_nhac else 0.015
        self._pha = (self._pha + buoc) % (2.0 * math.pi * 12.0)
        self._dung_buffer_hien_tai()
        self.update()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._dong_bo_timer()

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        self._dong_bo_timer()

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        self._dong_bo_timer()

    def _dung_buffer_hien_tai(self) -> None:
        self._buf_hien_tai = ve_nen_dong_len_buffer(
            self._cac_mau,
            self._nen_bia_mo,
            self._pha,
            rong=_RONG_BUFFER,
            cao=_CAO_BUFFER,
            che_do_sang=la_nen_sang(),
            tinh=(self._kieu_nen != "mesh_dong"),
        )

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        khung = self.rect()
        h = float(self.height())

        if self._kieu_nen == "mica" and self._mica_kha_dung:
            c_mica = QColor(self._cac_mau[0])
            c_mica.setAlpha(28 if la_nen_sang() else 42)
            p.fillRect(khung, c_mica)
            p.end()
            return

        if self._buf_cu is not None and self._ti_le_chuyen < 1.0:
            p.drawPixmap(khung, self._buf_cu)
            p.setOpacity(max(0.0, min(1.0, self._ti_le_chuyen)))
            p.drawPixmap(khung, self._buf_hien_tai)
            p.setOpacity(1.0)
        else:
            p.drawPixmap(khung, self._buf_hien_tai)

        # Scrim dieu tiet tuong phan theo ngu canh: Dang phat ruc ro, Thu vien diu de doc.
        if self._che_do_dang_phat:
            alpha_tren = int(round(44 + 46 * self._do_sang_bia))
            alpha_duoi = int(round(76 + 44 * self._do_sang_bia))
            scrim = QLinearGradient(0, 0, 0, h)
            scrim.setColorAt(0.0, QColor(8, 7, 13, min(148, alpha_tren)))
            scrim.setColorAt(0.55, QColor(8, 7, 13, min(162, (alpha_tren + alpha_duoi) // 2)))
            scrim.setColorAt(1.0, QColor(8, 7, 13, min(178, alpha_duoi)))
            p.fillRect(khung, scrim)
        elif la_nen_sang():
            scrim = QLinearGradient(0, 0, 0, h)
            scrim.setColorAt(0.0, QColor(248, 247, 252, 188))
            scrim.setColorAt(1.0, QColor(245, 244, 250, 212))
            p.fillRect(khung, scrim)
        else:
            scrim = QLinearGradient(0, 0, 0, h)
            scrim.setColorAt(0.0, QColor(11, 10, 17, 126))
            scrim.setColorAt(1.0, QColor(12, 11, 19, 162))
            p.fillRect(khung, scrim)

        p.end()
