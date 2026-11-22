"""Mot cach ve dong, dung chung cho ba man hinh.

Truoc ban nay moi man hinh ve mot kieu: danh sach bai co delegate tu ve, con
hang doi tai va tim nhac dung QListWidget tho co vien hop. Ba cai dat canh
nhau khong ra mot san pham.

Ham nay khong biet Track, MucHangDoi hay SearchResult la gi - moi man hinh tu
doi du lieu cua minh thanh DuLieuDong. Nho vay ba kieu du lieu khac han nhau
van dung chung mot cach ve, ma khong phai ep cai nay vao khuon cai kia.
"""

import math
from dataclasses import dataclass

from PySide6.QtCore import QRect, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath, QPen, QPixmap

from musicplayer.ui.theme import CO_CHU, MAU, SO_DO

# Chieu cao ba cot chi bao "dang phat", theo ti le. Trung mo-tip cua logo.
TI_LE_COT_PHAT = (0.5, 0.9, 0.35)

RONG_CHU_PHAI = 64
RONG_CHI_BAO = 24
RONG_SAO = 20


@dataclass
class DuLieuDong:
    ten: str
    phu: str = ""
    chu_phai: str = ""
    bia: QPixmap | None = None
    chu_dau: str = "?"
    dang_phat: bool = False
    yeu_thich: bool = False
    phan_tram: int | None = None
    mau_chu_phai: str = "chu_mo"
    mau_phu: str = "chu_vua"


def _font(co_khoa: str, dam: bool = False, so_deu: bool = False) -> QFont:
    f = QFont("Segoe UI")
    # Dung pixel thay vi point de khop thang chu px trong style.py tren moi DPI.
    f.setPixelSize(CO_CHU[co_khoa] + 1)
    f.setWeight(QFont.Weight.DemiBold if dam else QFont.Weight.Normal)
    if so_deu:
        f.setStyleHint(QFont.StyleHint.Monospace)
    return f


def _ve_nen(
    painter: QPainter, o: QRect, di_qua: bool, dang_chon: bool, dang_phat: bool = False
) -> None:
    if di_qua or dang_chon:
        mau = MAU["nen_chon"] if dang_chon else MAU["nen_noi"]
        duong = QPainterPath()
        duong.addRoundedRect(
            QRectF(o.adjusted(4, 2, -4, -2)), SO_DO["bo_goc"], SO_DO["bo_goc"]
        )
        painter.fillPath(duong, QColor(mau))
    if dang_phat:
        # Vach nhan nhe o mep trai giup mat nhan ra ngay bai dang phat khi cuon.
        painter.save()
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor(MAU["nhan"])))
        painter.drawRoundedRect(
            QRectF(o.left() + 6, o.top() + 16, 3, o.height() - 32), 1.5, 1.5
        )
        painter.restore()


def _ve_bia(painter: QPainter, o: QRect, du_lieu: DuLieuDong) -> QRect:
    cd = SO_DO["bia_nho"]
    bia_o = QRect(o.left() + SO_DO["le"] + 4, o.top() + (o.height() - cd) // 2, cd, cd)
    duong = QPainterPath()
    duong.addRoundedRect(QRectF(bia_o), SO_DO["bo_goc_bia"], SO_DO["bo_goc_bia"])
    painter.save()
    painter.setClipPath(duong)
    if du_lieu.bia is not None and not du_lieu.bia.isNull():
        painter.drawPixmap(bia_o, du_lieu.bia)
    else:
        painter.fillRect(bia_o, QBrush(QColor(MAU["nen_chon"])))
        painter.setPen(QColor(MAU["chu_mo"]))
        painter.setFont(_font("vua", True))
        painter.drawText(bia_o, Qt.AlignmentFlag.AlignCenter, du_lieu.chu_dau[:1])
        painter.setClipping(False)
        vien = QColor(MAU["vien"])
        vien.setAlpha(150)
        painter.setPen(QPen(vien, 1.0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(
            QRectF(bia_o).adjusted(0.5, 0.5, -0.5, -0.5),
            SO_DO["bo_goc_bia"],
            SO_DO["bo_goc_bia"],
        )
    painter.restore()
    return bia_o


def _ve_chi_bao_phat(
    painter: QPainter, x: int, giua_y: int, pha_song: float = 0.0
) -> None:
    painter.save()
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QBrush(QColor(MAU["nhan"])))
    for i, ti_le in enumerate(TI_LE_COT_PHAT):
        if pha_song:
            # Dao dong nhe quanh ti le goc khi nhac dang chay.
            ti_le = 0.30 + 0.65 * (0.5 + 0.5 * math.sin(pha_song + i * 1.45))
        cao = 16 * ti_le
        painter.drawRoundedRect(QRectF(x + i * 5, giua_y - cao / 2, 3, cao), 1.5, 1.5)
    painter.restore()


def _ve_sao_yeu_thich(painter: QPainter, cx: float, cy: float) -> None:
    """Ve ngoi sao 5 canh vector bang QPainter (khong le thuoc font)."""
    painter.save()
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QBrush(QColor(MAU["nhan"])))
    duong = QPainterPath()
    r_ngoai, r_trong = 5.4, 2.35
    for i in range(10):
        goc = -math.pi / 2 + i * math.pi / 5
        r = r_ngoai if i % 2 == 0 else r_trong
        px = cx + r * math.cos(goc)
        py = cy + r * math.sin(goc)
        if i == 0:
            duong.moveTo(px, py)
        else:
            duong.lineTo(px, py)
    duong.closeSubpath()
    painter.drawPath(duong)
    painter.restore()


def ve_dong(
    painter: QPainter,
    o: QRect,
    du_lieu: DuLieuDong,
    di_qua: bool = False,
    dang_chon: bool = False,
    pha_song: float = 0.0,
) -> None:
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

    _ve_nen(painter, o, di_qua, dang_chon, du_lieu.dang_phat)
    bia_o = _ve_bia(painter, o, du_lieu)

    rong_phai = RONG_CHU_PHAI if du_lieu.chu_phai else 0
    rong_chi_bao = RONG_CHI_BAO if du_lieu.dang_phat else 0
    rong_sao = RONG_SAO if du_lieu.yeu_thich else 0
    trai = bia_o.right() + SO_DO["le"]
    phai = o.right() - SO_DO["le"] - rong_phai - rong_chi_bao - rong_sao
    # Cua so thu hep het co thi phai co the nam ben trai trai. Khong duoc de
    # ra be rong am.
    rong_chu = max(0, phai - trai)

    co_thanh = du_lieu.phan_tram is not None
    dinh_ten = o.top() + (10 if co_thanh else 12)

    painter.setFont(_font("vua", True))
    painter.setPen(QColor(MAU["nhan"] if du_lieu.dang_phat else MAU["chu"]))
    painter.drawText(
        QRect(trai, dinh_ten, rong_chu, 20),
        Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
        painter.fontMetrics().elidedText(
            du_lieu.ten, Qt.TextElideMode.ElideRight, rong_chu
        ),
    )

    painter.setFont(_font("nho"))
    painter.setPen(QColor(MAU[du_lieu.mau_phu]))
    painter.drawText(
        QRect(trai, dinh_ten + 19, rong_chu, 18),
        Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
        painter.fontMetrics().elidedText(
            du_lieu.phu, Qt.TextElideMode.ElideRight, rong_chu
        ),
    )

    if co_thanh:
        thanh_y = dinh_ten + 40
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor(MAU["nen_chon"])))
        painter.drawRoundedRect(QRectF(trai, thanh_y, rong_chu, 3), 1.5, 1.5)
        rong_xong = rong_chu * max(0, min(100, du_lieu.phan_tram)) / 100.0
        if rong_xong > 0:
            painter.setBrush(QBrush(QColor(MAU["nhan"])))
            painter.drawRoundedRect(QRectF(trai, thanh_y, rong_xong, 3), 1.5, 1.5)

    x_hien_tai = phai
    if du_lieu.yeu_thich:
        _ve_sao_yeu_thich(painter, x_hien_tai + RONG_SAO / 2.0, float(o.center().y()))
        x_hien_tai += RONG_SAO

    if du_lieu.dang_phat:
        _ve_chi_bao_phat(painter, x_hien_tai + 4, o.center().y(), pha_song)

    if du_lieu.chu_phai:
        painter.setFont(_font("nho", so_deu=True))
        painter.setPen(QColor(MAU[du_lieu.mau_chu_phai]))
        painter.drawText(
            QRect(o.right() - SO_DO["le"] - rong_phai, o.top(), rong_phai, o.height()),
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
            du_lieu.chu_phai,
        )

    painter.restore()
