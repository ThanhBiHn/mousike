"""Dau Mousike: bieu tuong song am chu M trong o squircle toi co anh vien.

Ve hoan toan bang QPainter (khong phu thuoc file PNG roi) de sac net o moi
co tu 16px (khay he thong) den 256px (icon .ico Windows).

Thiet ke gom:
- Nen squircle obsidian sau co anh sang nhe tu goc tren-trai va vien 1px hairline.
- Bieu tuong chu M tao tu mot dai song am lien mach mang sac xanh cham
  (nhan_sang -> nhan -> nhan_toi) voi ba dinh nhip dieu tuong ung am thanh.
"""

from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)

from musicplayer.ui.theme import MAU

CO_ICON = (16, 24, 32, 48, 64, 128, 256)


def ve_dau(painter: QPainter, x: float, y: float, canh: float) -> None:
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    bo = canh * 0.27
    khung = QRectF(x, y, canh, canh)
    duong_khung = QPainterPath()
    duong_khung.addRoundedRect(khung, bo, bo)

    # 1. Nen squircle obsidian co chieu sau (toi dan tu goc tren-trai xuong).
    nen_g = QLinearGradient(x, y, x + canh, y + canh)
    nen_g.setColorAt(0.0, QColor(MAU["nen_chon"]))
    nen_g.setColorAt(0.55, QColor(MAU["nen_phu"]))
    nen_g.setColorAt(1.0, QColor(MAU["nen"]))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QBrush(nen_g))
    painter.drawPath(duong_khung)

    # 2. Anh hao quang mem phia sau bieu tuong de tao cam giac co chieu sau.
    painter.save()
    painter.setClipPath(duong_khung)
    quang = QRadialGradient(
        QPointF(x + canh * 0.5, y + canh * 0.42), canh * 0.62
    )
    mau_quang = QColor(MAU["nhan"])
    mau_quang.setAlpha(68)
    quang.setColorAt(0.0, mau_quang)
    mau_quang_ngoai = QColor(MAU["nhan"])
    mau_quang_ngoai.setAlpha(0)
    quang.setColorAt(1.0, mau_quang_ngoai)
    painter.fillRect(khung, QBrush(quang))
    painter.restore()

    # 3. Vien 1px anh sang nhe (top-left sang hon, bottom-right chim).
    if canh >= 20:
        vien_g = QLinearGradient(x, y, x + canh, y + canh)
        tren_trai = QColor(MAU["nhan_sang"])
        tren_trai.setAlpha(135)
        duoi_phai = QColor(MAU["vien"])
        duoi_phai.setAlpha(150)
        vien_g.setColorAt(0.0, tren_trai)
        vien_g.setColorAt(0.55, duoi_phai)
        vien_g.setColorAt(1.0, duoi_phai)
        do_day_vien = max(1.0, canh * 0.032)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QBrush(vien_g), do_day_vien))
        painter.drawRoundedRect(
            khung.adjusted(
                do_day_vien / 2,
                do_day_vien / 2,
                -do_day_vien / 2,
                -do_day_vien / 2,
            ),
            bo - do_day_vien / 2,
            bo - do_day_vien / 2,
        )

    # 4. Bieu tuong chu M dang song am lien mach (giu net dam o 16px, thanh thoat o co lon).
    net_rong = max(1.75, canh * (0.115 if canh <= 20 else 0.095))
    song_g = QLinearGradient(
        x + canh * 0.2, y + canh * 0.25, x + canh * 0.8, y + canh * 0.78
    )
    song_g.setColorAt(0.0, QColor(MAU["nhan_sang"]))
    song_g.setColorAt(0.55, QColor(MAU["nhan"]))
    song_g.setColorAt(1.0, QColor(MAU["nhan_toi"]))

    pen = QPen(QBrush(song_g), net_rong)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    # Nam diem tao hinh chu M mem mai nhu nhip song am thanh:
    # chan trai -> dinh trai -> thung lung giua (cham dung tam) -> dinh phai -> chan phai
    p0 = QPointF(x + canh * 0.23, y + canh * 0.68)
    p1 = QPointF(x + canh * 0.35, y + canh * 0.30)
    p2 = QPointF(x + canh * 0.50, y + canh * 0.56)
    p3 = QPointF(x + canh * 0.65, y + canh * 0.28)
    p4 = QPointF(x + canh * 0.77, y + canh * 0.68)

    song = QPainterPath()
    song.moveTo(p0)
    song.cubicTo(
        QPointF(x + canh * 0.26, y + canh * 0.44),
        QPointF(x + canh * 0.30, y + canh * 0.30),
        p1,
    )
    song.cubicTo(
        QPointF(x + canh * 0.41, y + canh * 0.30),
        QPointF(x + canh * 0.44, y + canh * 0.56),
        p2,
    )
    song.cubicTo(
        QPointF(x + canh * 0.56, y + canh * 0.56),
        QPointF(x + canh * 0.59, y + canh * 0.28),
        p3,
    )
    song.cubicTo(
        QPointF(x + canh * 0.70, y + canh * 0.28),
        QPointF(x + canh * 0.74, y + canh * 0.44),
        p4,
    )
    painter.drawPath(song)

    # Cham sang tinh te ngay duoi thung lung giua o co lon (>= 24px), nhu nhip beat.
    if canh >= 24:
        r_cham = max(1.3, canh * 0.048)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor(MAU["nhan_sang"])))
        painter.drawEllipse(
            QPointF(x + canh * 0.50, y + canh * 0.72), r_cham, r_cham
        )

    painter.restore()


def pixmap_logo(canh: int) -> QPixmap:
    pm = QPixmap(canh, canh)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    ve_dau(p, 0, 0, canh)
    p.end()
    return pm


_ICON_CACHE: QIcon | None = None


def icon_app() -> QIcon:
    global _ICON_CACHE
    if _ICON_CACHE is None:
        ic = QIcon()
        for co in CO_ICON:
            ic.addPixmap(pixmap_logo(co))
        _ICON_CACHE = ic
    return _ICON_CACHE


def luu_ico(duong) -> Path:
    """Sinh file .ico cho PyInstaller.

    musicplayer.spec dang dat icon=None nen exe mang icon mac dinh cua
    PyInstaller. Ham nay chay luc build, khong chay luc app chay.
    """
    duong = Path(duong)
    duong.parent.mkdir(parents=True, exist_ok=True)
    # QPixmap.save khong ghi nhieu co vao mot .ico, nen ghi co lon nhat.
    # Windows tu thu nho khi can.
    pixmap_logo(256).save(str(duong), "ICO")
    return duong
