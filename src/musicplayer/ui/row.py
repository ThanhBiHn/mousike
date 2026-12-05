"""Mot cach ve dong dung chung cho danh sach bai, hang doi tai, tim nhac va hang doi phat."""

from dataclasses import dataclass

from PySide6.QtCore import QRect, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath, QPen, QPixmap

from musicplayer.ui.theme import CO_CHU, MAU, SO_DO, la_nen_sang
from musicplayer.ui.vector_icons import ve_icon_vector

RONG_CHU_PHAI = 58
RONG_CHI_BAO = 24
RONG_NUT_HOVER = 28


@dataclass
class DuLieuDong:
    ten: str
    phu: str = ""
    chu_phai: str = ""
    bia: QPixmap | None = None
    chu_dau: str = "?"
    dang_phat: bool = False
    tam_dung: bool = False
    yeu_thich: bool = False
    phan_tram: int | None = None
    mau_chu_phai: str = "chu_mo"
    mau_phu: str = "chu_vua"
    hien_nut_hover: bool = False


def _font(co_khoa: str, dam: bool = False, so_deu: bool = False) -> QFont:
    f = QFont("Segoe UI")
    f.setStyleHint(QFont.StyleHint.SansSerif)
    f.setPixelSize(CO_CHU[co_khoa])
    f.setWeight(QFont.Weight.DemiBold if dam else QFont.Weight.Normal)
    return f


def vung_nut_menu(o: QRect, co_chu_phai: bool = True) -> QRect:
    """Vung bam nut menu (ba cham) khi re chuot tren dong danh sach."""
    phai = o.right() - SO_DO["le"] - (RONG_CHU_PHAI if co_chu_phai else 0)
    return QRect(phai - RONG_NUT_HOVER, o.top() + (o.height() - 28) // 2, 26, 28)


def vung_nut_tim(o: QRect, co_chu_phai: bool = True) -> QRect:
    """Vung bam nut Yeu thich (trai tim) khi re chuot tren dong danh sach."""
    menu_r = vung_nut_menu(o, co_chu_phai=co_chu_phai)
    return QRect(menu_r.left() - RONG_NUT_HOVER, menu_r.top(), 26, 28)


def _ve_nen(
    painter: QPainter,
    o: QRect,
    di_qua: bool,
    dang_chon: bool,
    dang_phat: bool = False,
    co_focus: bool = False,
    nen_kinh: bool = False,
) -> None:
    if di_qua or dang_chon or (nen_kinh and dang_phat):
        if nen_kinh:
            mau_obj = QColor(
                255,
                255,
                255,
                46 if (dang_chon or dang_phat) else 24,
            )
        elif la_nen_sang():
            mau_obj = QColor(16, 15, 24, 26 if dang_chon else 14)
        else:
            mau_obj = QColor(255, 255, 255, 34 if dang_chon else 18)
        duong = QPainterPath()
        duong.addRoundedRect(
            QRectF(o.adjusted(4, 2, -4, -2)), SO_DO["bo_goc"], SO_DO["bo_goc"]
        )
        painter.fillPath(duong, mau_obj)
    if co_focus:
        painter.save()
        painter.setPen(QPen(QColor(MAU["nhan"]), 1.5))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(
            QRectF(o.adjusted(5, 3, -5, -3)), SO_DO["bo_goc"], SO_DO["bo_goc"]
        )
        painter.restore()
    if dang_phat:
        painter.save()
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(
            QBrush(QColor(255, 255, 255, 235) if nen_kinh else QColor(MAU["nhan"]))
        )
        painter.drawRoundedRect(
            QRectF(o.left() + 6, o.top() + 12, 2.5, max(12, o.height() - 24)),
            1.25,
            1.25,
        )
        painter.restore()


def _ve_bia(
    painter: QPainter,
    o: QRect,
    du_lieu: DuLieuDong,
    di_qua: bool = False,
    co_bia: int | None = None,
) -> QRect:
    cd = co_bia if co_bia is not None else SO_DO["bia_nho"]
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
    if di_qua:
        painter.setClipPath(duong)
        painter.fillRect(bia_o, QColor(8, 8, 14, 150))
        ve_icon_vector(
            painter,
            "pause" if (du_lieu.dang_phat and not du_lieu.tam_dung) else "play",
            QRectF(bia_o),
            QColor(255, 255, 255, 240),
            co=max(12.0, cd * 0.4),
        )
    painter.restore()
    return bia_o


def _ve_chi_bao_phat_tinh(
    painter: QPainter, x: int, giua_y: int, tam_dung: bool = False
) -> None:
    """Chi bao trang thai dang phat trung thuc (tinh, khong song sin gia)."""
    ve_icon_vector(
        painter,
        "play" if tam_dung else "pause",
        QRectF(float(x), float(giua_y - 9), 18.0, 18.0),
        QColor(MAU["nhan"]),
        co=11.0,
    )


def ve_dong(
    painter: QPainter,
    o: QRect,
    du_lieu: DuLieuDong,
    di_qua: bool = False,
    dang_chon: bool = False,
    pha_song: float = 0.0,
    co_focus: bool = False,
) -> None:
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

    _ve_nen(painter, o, di_qua, dang_chon, du_lieu.dang_phat, co_focus=co_focus)
    bia_o = _ve_bia(painter, o, du_lieu, di_qua=di_qua)

    co_phai = bool(du_lieu.chu_phai)
    rong_phai = RONG_CHU_PHAI if co_phai else 0
    hien_hover = du_lieu.hien_nut_hover and di_qua
    rong_hanh_dong = (
        RONG_NUT_HOVER * 2
        if hien_hover
        else ((RONG_CHI_BAO if du_lieu.dang_phat else 0) + (20 if du_lieu.yeu_thich else 0))
    )

    trai = bia_o.right() + SO_DO["le"]
    phai = o.right() - SO_DO["le"] - rong_phai - rong_hanh_dong
    rong_chu = max(0, phai - trai)

    co_thanh = du_lieu.phan_tram is not None
    dinh_ten = o.top() + (5 if co_thanh else 8)

    painter.setFont(_font("vua", True))
    painter.setPen(QColor(MAU["nhan"] if du_lieu.dang_phat else MAU["chu"]))
    painter.drawText(
        QRect(trai, dinh_ten, rong_chu, 21),
        Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
        painter.fontMetrics().elidedText(
            du_lieu.ten, Qt.TextElideMode.ElideRight, rong_chu
        ),
    )

    painter.setFont(_font("nho"))
    painter.setPen(QColor(MAU[du_lieu.mau_phu]))
    painter.drawText(
        QRect(trai, dinh_ten + 22, rong_chu, 18),
        Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
        painter.fontMetrics().elidedText(
            du_lieu.phu, Qt.TextElideMode.ElideRight, rong_chu
        ),
    )

    if co_thanh:
        thanh_y = dinh_ten + 42
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor(MAU["nen_chon"])))
        painter.drawRoundedRect(QRectF(trai, thanh_y, rong_chu, 3), 1.5, 1.5)
        rong_xong = rong_chu * max(0, min(100, du_lieu.phan_tram)) / 100.0
        if rong_xong > 0:
            painter.setBrush(QBrush(QColor(MAU["nhan"])))
            painter.drawRoundedRect(QRectF(trai, thanh_y, rong_xong, 3), 1.5, 1.5)

    if hien_hover:
        o_tim = vung_nut_tim(o, co_chu_phai=co_phai)
        o_menu = vung_nut_menu(o, co_chu_phai=co_phai)
        ve_icon_vector(
            painter,
            "tim_day" if du_lieu.yeu_thich else "tim",
            QRectF(o_tim),
            QColor(MAU["nhan"] if du_lieu.yeu_thich else MAU["chu_vua"]),
            co=13.5,
        )
        ve_icon_vector(
            painter,
            "ba_cham",
            QRectF(o_menu),
            QColor(MAU["chu_vua"]),
            co=13.5,
        )
    else:
        x_hien_tai = phai
        if du_lieu.yeu_thich:
            ve_icon_vector(
                painter,
                "tim_day",
                QRectF(x_hien_tai, o.center().y() - 9, 18.0, 18.0),
                QColor(MAU["nhan"]),
                co=11.5,
            )
            x_hien_tai += 20
        if du_lieu.dang_phat:
            _ve_chi_bao_phat_tinh(painter, x_hien_tai + 3, o.center().y(), du_lieu.tam_dung)

    if co_phai:
        painter.setFont(_font("nho", so_deu=True))
        painter.setPen(QColor(MAU[du_lieu.mau_chu_phai]))
        painter.drawText(
            QRect(o.right() - SO_DO["le"] - rong_phai, o.top(), rong_phai, o.height()),
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
            du_lieu.chu_phai,
        )

    painter.restore()


def ve_dong_gon(
    painter: QPainter,
    o: QRect,
    du_lieu: DuLieuDong,
    di_qua: bool = False,
    dang_chon: bool = False,
    co_focus: bool = False,
    nen_kinh: bool = False,
    co_bia: int = 32,
) -> None:
    """Phien ban gon (44-50px) dung cho hang doi phat (Up Next) va che do kinh."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

    _ve_nen(
        painter,
        o,
        di_qua,
        dang_chon,
        du_lieu.dang_phat,
        co_focus=co_focus,
        nen_kinh=nen_kinh,
    )
    bia_o = _ve_bia(painter, o, du_lieu, di_qua=di_qua, co_bia=co_bia)

    rong_phai = 46 if du_lieu.chu_phai else 0
    trai = bia_o.right() + 10
    phai = o.right() - SO_DO["le"] - rong_phai
    rong_chu = max(0, phai - trai)

    dinh = o.top() + max(4, (o.height() - 36) // 2)
    painter.setFont(_font("thuong", True))
    if nen_kinh:
        mau_ten = QColor(255, 255, 255, 255 if du_lieu.dang_phat else 235)
        mau_phu = QColor(255, 255, 255, 185 if du_lieu.dang_phat else 155)
        mau_gio = QColor(255, 255, 255, 165)
    else:
        mau_ten = QColor(MAU["nhan"] if du_lieu.dang_phat else MAU["chu"])
        mau_phu = QColor(MAU[du_lieu.mau_phu])
        mau_gio = QColor(MAU[du_lieu.mau_chu_phai])

    painter.setPen(mau_ten)
    painter.drawText(
        QRect(trai, dinh, rong_chu, 19),
        Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
        painter.fontMetrics().elidedText(
            du_lieu.ten, Qt.TextElideMode.ElideRight, rong_chu
        ),
    )

    painter.setFont(_font("nho"))
    painter.setPen(mau_phu)
    painter.drawText(
        QRect(trai, dinh + 19, rong_chu, 16),
        Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
        painter.fontMetrics().elidedText(
            du_lieu.phu, Qt.TextElideMode.ElideRight, rong_chu
        ),
    )

    if du_lieu.chu_phai:
        painter.setFont(_font("nho", so_deu=True))
        painter.setPen(mau_gio)
        painter.drawText(
            QRect(o.right() - SO_DO["le"] - rong_phai, o.top(), rong_phai, o.height()),
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
            du_lieu.chu_phai,
        )

    painter.restore()
