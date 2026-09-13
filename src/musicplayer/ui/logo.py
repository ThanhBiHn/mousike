"""Dau Mousike: o bo goc + ba cot song am.

Ve bang code chu khong kem file anh - cung ly do nhu ve_icon cu trong tray.py:
mot file PNG kem theo se phai nhan ban o nam co khac nhau va de lech nhau.

Ba cot nay trung dung mo-tip chi bao "bai dang phat" trong danh sach bai. Do
la co y: logo va giao dien noi cung mot thu tieng.

Da ve thu bon phuong an khac o 16px - co icon khay he thong. Dan lyre va vanh
song deu dinh net thanh khoi nhoe o co do. Hinh nay song sot, nen chon no.
"""

from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPixmap,
)

from musicplayer.ui.theme import MAU

CO_ICON = (16, 24, 32, 48, 64, 128, 256)

# Chieu cao ba cot, theo ti le canh o. Khong deu nhau vi ba cot bang nhau
# trong nhu mot dau tam dung, khong trong nhu am thanh.
TI_LE_COT = (0.34, 0.62, 0.44)


def ve_dau(painter: QPainter, x: float, y: float, canh: float) -> None:
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    g = QLinearGradient(x, y, x + canh, y + canh)
    g.setColorAt(0.0, QColor(MAU["nhan_sang"]))
    g.setColorAt(1.0, QColor(MAU["nhan"]))
    painter.setBrush(QBrush(g))
    painter.setPen(Qt.PenStyle.NoPen)
    duong = QPainterPath()
    duong.addRoundedRect(QRectF(x, y, canh, canh), canh * 0.3, canh * 0.3)
    painter.drawPath(duong)

    painter.setBrush(QBrush(QColor(MAU["tren_nhan"])))
    don = canh / 9.0
    for i, cao_ti_le in enumerate(TI_LE_COT):
        cx = x + canh * 0.27 + i * don * 2.0
        ch = canh * cao_ti_le
        painter.drawRoundedRect(
            QRectF(cx, y + (canh - ch) / 2, don, ch), don / 2, don / 2
        )
    painter.restore()


def pixmap_logo(canh: int) -> QPixmap:
    pm = QPixmap(canh, canh)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    ve_dau(p, 0, 0, canh)
    p.end()
    return pm


def icon_app() -> QIcon:
    ic = QIcon()
    for co in CO_ICON:
        ic.addPixmap(pixmap_logo(co))
    return ic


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
