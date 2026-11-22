"""Bieu tuong vector tu ve bang QPainter cho thanh dieu khien nhac.

Thay vi phu thuoc vao font he thong (Segoe MDL2 hay ky tu Unicode lech tam,
nho va tho tren may thieu font), moi bieu tuong dieu khien duoc ve truc tiep
bang duong cong Bezier va hinh hoc chuan xac theo ti le quang hoc.
"""

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath, QPen


def _net(mau: QColor, rong: float) -> QPen:
    pen = QPen(mau, rong)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return pen


def _tam_giac_bo_goc(diem: list[QPointF], ban_kinh: float) -> QPainterPath:
    """Ve da giac co goc bo mem (dung cho nut Play / Prev / Next)."""
    duong = QPainterPath()
    n = len(diem)
    for i in range(n):
        p_truoc = diem[(i - 1) % n]
        p_nay = diem[i]
        p_sau = diem[(i + 1) % n]

        v1x, v1y = p_truoc.x() - p_nay.x(), p_truoc.y() - p_nay.y()
        v2x, v2y = p_sau.x() - p_nay.x(), p_sau.y() - p_nay.y()
        d1 = math.hypot(v1x, v1y) or 1.0
        d2 = math.hypot(v2x, v2y) or 1.0
        r = min(ban_kinh, d1 * 0.35, d2 * 0.35)

        a = QPointF(p_nay.x() + v1x / d1 * r, p_nay.y() + v1y / d1 * r)
        b = QPointF(p_nay.x() + v2x / d2 * r, p_nay.y() + v2y / d2 * r)
        if i == 0:
            duong.moveTo(a)
        else:
            duong.lineTo(a)
        duong.quadTo(p_nay, b)
    duong.closeSubpath()
    return duong


def ve_icon_vector(
    painter: QPainter, ten: str, o: QRectF, mau: QColor, co: float = 16.0
) -> None:
    """Ve mot bieu tuong vector can giua trong hinh chu nhat `o`."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    cx = o.center().x()
    cy = o.center().y()
    s = co / 16.0  # he so ty le theo luoi goc 16x16

    if ten == "play":
        # Dich quang hoc +1.1px sang phai de trong tam tam giac khop tam vong tron.
        dx = 1.1 * s
        diem = [
            QPointF(cx - 4.6 * s + dx, cy - 5.8 * s),
            QPointF(cx + 5.6 * s + dx, cy),
            QPointF(cx - 4.6 * s + dx, cy + 5.8 * s),
        ]
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(mau))
        painter.drawPath(_tam_giac_bo_goc(diem, 1.5 * s))

    elif ten == "pause":
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(mau))
        rong = 3.2 * s
        cao = 11.4 * s
        khoang = 3.2 * s
        r = 1.3 * s
        painter.drawRoundedRect(
            QRectF(cx - khoang / 2 - rong, cy - cao / 2, rong, cao), r, r
        )
        painter.drawRoundedRect(
            QRectF(cx + khoang / 2, cy - cao / 2, rong, cao), r, r
        )

    elif ten == "truoc":
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(mau))
        # Vach dung ben trai
        painter.drawRoundedRect(
            QRectF(cx - 5.8 * s, cy - 5.2 * s, 2.1 * s, 10.4 * s), 1.0 * s, 1.0 * s
        )
        # Tam giac chi sang trai sat vach
        diem = [
            QPointF(cx - 3.0 * s, cy),
            QPointF(cx + 5.6 * s, cy - 5.1 * s),
            QPointF(cx + 5.6 * s, cy + 5.1 * s),
        ]
        painter.drawPath(_tam_giac_bo_goc(diem, 1.2 * s))

    elif ten == "sau":
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(mau))
        # Tam giac chi sang phai
        diem = [
            QPointF(cx + 3.0 * s, cy),
            QPointF(cx - 5.6 * s, cy - 5.1 * s),
            QPointF(cx - 5.6 * s, cy + 5.1 * s),
        ]
        painter.drawPath(_tam_giac_bo_goc(diem, 1.2 * s))
        # Vach dung ben phai
        painter.drawRoundedRect(
            QRectF(cx + 3.7 * s, cy - 5.2 * s, 2.1 * s, 10.4 * s), 1.0 * s, 1.0 * s
        )

    elif ten == "ngau_nhien":
        painter.setPen(_net(mau, 1.65 * s))
        painter.setBrush(Qt.BrushStyle.NoBrush)

        # Nhanh di tu duoi-trai len tren-phai
        p1 = QPainterPath()
        p1.moveTo(cx - 6.0 * s, cy + 3.6 * s)
        p1.cubicTo(
            cx - 1.2 * s, cy + 3.6 * s,
            cx - 0.8 * s, cy - 3.6 * s,
            cx + 4.8 * s, cy - 3.6 * s,
        )
        painter.drawPath(p1)

        # Nhanh di tu tren-trai xuong duoi-phai
        p2 = QPainterPath()
        p2.moveTo(cx - 6.0 * s, cy - 3.6 * s)
        p2.cubicTo(
            cx - 1.2 * s, cy - 3.6 * s,
            cx - 0.8 * s, cy + 3.6 * s,
            cx + 4.8 * s, cy + 3.6 * s,
        )
        painter.drawPath(p2)

        # Hai dau mui ten ben phai
        for y_mui in (cy - 3.6 * s, cy + 3.6 * s):
            mui = QPainterPath()
            mui.moveTo(cx + 3.2 * s, y_mui - 2.1 * s)
            mui.lineTo(cx + 5.5 * s, y_mui)
            mui.lineTo(cx + 3.2 * s, y_mui + 2.1 * s)
            painter.drawPath(mui)

    elif ten in ("lap", "lap_mot"):
        painter.setPen(_net(mau, 1.65 * s))
        painter.setBrush(Qt.BrushStyle.NoBrush)

        # Cung tren di sang phai
        tren = QPainterPath()
        tren.moveTo(cx - 5.6 * s, cy - 0.6 * s)
        tren.lineTo(cx - 5.6 * s, cy - 2.4 * s)
        tren.quadTo(cx - 5.6 * s, cy - 4.4 * s, cx - 3.4 * s, cy - 4.4 * s)
        tren.lineTo(cx + 4.8 * s, cy - 4.4 * s)
        painter.drawPath(tren)

        mui_tren = QPainterPath()
        mui_tren.moveTo(cx + 3.0 * s, cy - 6.4 * s)
        mui_tren.lineTo(cx + 5.3 * s, cy - 4.4 * s)
        mui_tren.lineTo(cx + 3.0 * s, cy - 2.4 * s)
        painter.drawPath(mui_tren)

        # Cung duoi di sang trai
        duoi = QPainterPath()
        duoi.moveTo(cx + 5.6 * s, cy + 0.6 * s)
        duoi.lineTo(cx + 5.6 * s, cy + 2.4 * s)
        duoi.quadTo(cx + 5.6 * s, cy + 4.4 * s, cx + 3.4 * s, cy + 4.4 * s)
        duoi.lineTo(cx - 4.8 * s, cy + 4.4 * s)
        painter.drawPath(duoi)

        mui_duoi = QPainterPath()
        mui_duoi.moveTo(cx - 3.0 * s, cy + 2.4 * s)
        mui_duoi.lineTo(cx - 5.3 * s, cy + 4.4 * s)
        mui_duoi.lineTo(cx - 3.0 * s, cy + 6.4 * s)
        painter.drawPath(mui_duoi)

        if ten == "lap_mot":
            f = QFont("Segoe UI")
            f.setPixelSize(max(7, int(round(7.5 * s))))
            f.setWeight(QFont.Weight.Bold)
            painter.setFont(f)
            painter.setPen(mau)
            painter.drawText(
                QRectF(cx - 4 * s, cy - 4 * s, 8 * s, 8 * s),
                Qt.AlignmentFlag.AlignCenter,
                "1",
            )

    elif ten in ("loa", "loa_vua", "loa_tat"):
        # Than loa hinh thang bo goc
        than = QPainterPath()
        than.moveTo(cx - 6.2 * s, cy - 2.2 * s)
        than.lineTo(cx - 3.6 * s, cy - 2.2 * s)
        than.lineTo(cx - 0.5 * s, cy - 5.0 * s)
        than.lineTo(cx - 0.5 * s, cy + 5.0 * s)
        than.lineTo(cx - 3.6 * s, cy + 2.2 * s)
        than.lineTo(cx - 6.2 * s, cy + 2.2 * s)
        than.closeSubpath()
        painter.setPen(_net(mau, 1.3 * s))
        painter.setBrush(QBrush(mau))
        painter.drawPath(than)

        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(_net(mau, 1.55 * s))
        if ten == "loa_tat":
            painter.drawLine(
                QPointF(cx + 2.0 * s, cy - 2.4 * s),
                QPointF(cx + 6.0 * s, cy + 2.4 * s),
            )
            painter.drawLine(
                QPointF(cx + 6.0 * s, cy - 2.4 * s),
                QPointF(cx + 2.0 * s, cy + 2.4 * s),
            )
        else:
            # Song am gan
            cung_nho = QRectF(cx - 1.5 * s, cy - 3.2 * s, 5.2 * s, 6.4 * s)
            painter.drawArc(cung_nho, -52 * 16, 104 * 16)
            if ten == "loa":
                # Song am xa (khi am luong > 45%)
                cung_lon = QRectF(cx - 2.2 * s, cy - 5.4 * s, 8.8 * s, 10.8 * s)
                painter.drawArc(cung_lon, -50 * 16, 100 * 16)

    elif ten == "hen_gio":
        # Vanh trang khuyet toi gian (sleep timer)
        ngoai = QPainterPath()
        ngoai.addEllipse(QRectF(cx - 5.6 * s, cy - 5.6 * s, 11.2 * s, 11.2 * s))
        cat = QPainterPath()
        cat.addEllipse(QRectF(cx - 2.2 * s, cy - 6.8 * s, 9.6 * s, 9.6 * s))
        trang = ngoai.subtracted(cat)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(mau))
        painter.drawPath(trang)

    elif ten == "mo_rong":
        # Mui ten mo rong len goc tren-phai (khoi phuc cua so chinh)
        painter.setPen(_net(mau, 1.6 * s))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawLine(
            QPointF(cx - 4.2 * s, cy + 4.2 * s),
            QPointF(cx + 4.2 * s, cy - 4.2 * s),
        )
        goc = QPainterPath()
        goc.moveTo(cx - 0.5 * s, cy - 4.2 * s)
        goc.lineTo(cx + 4.2 * s, cy - 4.2 * s)
        goc.lineTo(cx + 4.2 * s, cy + 0.5 * s)
        painter.drawPath(goc)

    elif ten == "dong":
        # Dau X toi gian
        painter.setPen(_net(mau, 1.65 * s))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawLine(
            QPointF(cx - 3.8 * s, cy - 3.8 * s),
            QPointF(cx + 3.8 * s, cy + 3.8 * s),
        )
        painter.drawLine(
            QPointF(cx + 3.8 * s, cy - 3.8 * s),
            QPointF(cx - 3.8 * s, cy + 3.8 * s),
        )

    elif ten == "luoi":
        # Luoi 2x2 o vuong bo goc cho che do xem anh bia
        painter.setPen(_net(mau, 1.45 * s))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        canh = 4.4 * s
        r = 1.2 * s
        for dx_o in (-5.2 * s, 0.8 * s):
            for dy_o in (-5.2 * s, 0.8 * s):
                painter.drawRoundedRect(
                    QRectF(cx + dx_o, cy + dy_o, canh, canh), r, r
                )

    elif ten == "danh_sach":
        # 3 thanh ngang gon gang cho che do danh sach
        painter.setPen(_net(mau, 1.6 * s))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for dy_o in (-3.8 * s, 0.0, 3.8 * s):
            painter.drawLine(
                QPointF(cx - 5.2 * s, cy + dy_o),
                QPointF(cx + 5.2 * s, cy + dy_o),
            )

    painter.restore()
