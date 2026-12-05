"""Chuyen dong va phan hoi xuc giac theo triet ly design engineering cua Emil Kowalski.

Quy tac cot loi ap dung cho Qt/PySide6:
- Duong cong ease-out manh cubic-bezier(0.23, 1, 0.32, 1), khong bao gio dung ease-in.
- Thoi luong phan hoi nut bam 130ms (< 160ms), co the ngat giua chung khi bam nhanh.
- Chi bien doi transform (scale quanh tam khi ve), KHONG thay doi geometry/layout.
- Khong tao chuyen dong tren thao tac ban phim hay loc danh sach lap lai hang tram lan/ngay.
"""

import ctypes
import sys

from PySide6.QtCore import (
    QEasingCurve,
    QPoint,
    QPointF,
    QRect,
    QRectF,
    QSize,
    Qt,
    QVariantAnimation,
    Signal,
)
from PySide6.QtGui import QBrush, QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QCheckBox,
    QLayout,
    QPushButton,
    QSlider,
    QStyle,
    QStyleOptionButton,
)

from musicplayer.ui.theme import MAU

THOI_LUONG_BAM_MS = 130
THOI_LUONG_TRANG_THAI_MS = 160
THOI_LUONG_CHUYEN_TAB_MS = 180

_SPI_GETCLIENTAREAANIMATION = 0x1042


def giam_chuyen_dong() -> bool:
    """Tra True neu nguoi dung Windows da tat hieu ung chuyen dong he thong."""
    if sys.platform != "win32":
        return False
    try:
        bat = ctypes.c_int(1)
        ok = ctypes.windll.user32.SystemParametersInfoW(
            _SPI_GETCLIENTAREAANIMATION, 0, ctypes.byref(bat), 0
        )
        if ok:
            return not bool(bat.value)
    except Exception:
        pass
    return False


def thoi_luong_ms(ms: int) -> int:
    """Tra 0ms khi he thong bat giam chuyen dong, nguoc lai tra ms goc."""
    return 0 if giam_chuyen_dong() else max(0, int(ms))


def duong_cong_ease_out() -> QEasingCurve:
    """cubic-bezier(0.23, 1, 0.32, 1) - khoi dau nhanh, dung em."""
    c = QEasingCurve(QEasingCurve.Type.BezierSpline)
    c.addCubicBezierSegment(
        QPointF(0.23, 1.0), QPointF(0.32, 1.0), QPointF(1.0, 1.0)
    )
    return c


def duong_cong_ease_in_out() -> QEasingCurve:
    """cubic-bezier(0.77, 0, 0.175, 1) - dung cho di chuyen ngay tren man hinh."""
    c = QEasingCurve(QEasingCurve.Type.BezierSpline)
    c.addCubicBezierSegment(
        QPointF(0.77, 0.0), QPointF(0.175, 1.0), QPointF(1.0, 1.0)
    )
    return c


class NutCoPhanHoi(QPushButton):
    """QPushButton thu nhe scale(0.96) khi nhan, khong lam lech layout.

    O trang thai nghi (scale = 1.0) uy quyen hoan toan cho QPushButton goc de
    khong ton chi phi ve them; chi ve voi transform trong 130ms luc bam/tha.
    """

    TI_LE_NHAN = 0.95

    def __init__(self, *args, ti_le_nhan: float | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self._ti_le_nhan = ti_le_nhan if ti_le_nhan is not None else self.TI_LE_NHAN
        self._ti_le = 1.0
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(thoi_luong_ms(THOI_LUONG_BAM_MS))
        self._anim.setEasingCurve(duong_cong_ease_out())
        self._anim.valueChanged.connect(self._on_ti_le)

    def _on_ti_le(self, gia_tri) -> None:
        self._ti_le = float(gia_tri)
        self.update()

    def _chay_toi(self, dich: float) -> None:
        # Ngat chuyen dong cu va di tiep tu dung gia tri hien tai (interruptible).
        self._anim.stop()
        self._anim.setStartValue(self._ti_le)
        self._anim.setEndValue(dich)
        self._anim.start()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.isEnabled():
            self._chay_toi(self._ti_le_nhan)
        super().mousePressEvent(event)

    def _can_tra_ve(self) -> bool:
        return (
            self._ti_le != 1.0
            or self._anim.state() == QVariantAnimation.State.Running
        )

    def mouseReleaseEvent(self, event) -> None:
        if self._can_tra_ve():
            self._chay_toi(1.0)
        super().mouseReleaseEvent(event)

    def leaveEvent(self, event) -> None:
        if not self.isDown() and self._can_tra_ve():
            self._chay_toi(1.0)
        super().leaveEvent(event)

    def paintEvent(self, event) -> None:
        if abs(self._ti_le - 1.0) < 0.001:
            super().paintEvent(event)
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        cx, cy = self.width() / 2.0, self.height() / 2.0
        p.translate(cx, cy)
        p.scale(self._ti_le, self._ti_le)
        p.translate(-cx, -cy)
        opt = QStyleOptionButton()
        self.initStyleOption(opt)
        self.style().drawControl(QStyle.ControlElement.CE_PushButton, opt, p, self)
        p.end()


class ThanhTruotMuot(QSlider):
    """Thanh truot tu ve: toi gian luc nghi, lo nut tron em ai khi di chuot/keo.

    - Bam thang vao bat ky diem nao tren ranh de nhay toi dung vi tri do.
    - Phat vi_tri_xem_truoc khi keo de nhan thoi gian cap nhat truc tiep.
    """

    vi_tri_xem_truoc = Signal(int)

    def __init__(self, huong=Qt.Orientation.Horizontal, parent=None):
        super().__init__(huong, parent)
        self.setMouseTracking(True)
        self.setFixedHeight(18)
        self._di_qua = False
        self._dang_keo = False
        self._muc_lo = 0.0  # 0.0 = an nut tron, 1.0 = hien nut tron day du

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(thoi_luong_ms(THOI_LUONG_TRANG_THAI_MS))
        self._anim.setEasingCurve(duong_cong_ease_out())
        self._anim.valueChanged.connect(self._on_muc_lo)

    def _on_muc_lo(self, v) -> None:
        self._muc_lo = float(v)
        self.update()

    def _chay_lo(self, dich: float) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._muc_lo)
        self._anim.setEndValue(dich)
        self._anim.start()

    def _gia_tri_tai_x(self, x: float) -> int:
        le = 6.0
        rong = max(1.0, self.width() - 2 * le)
        ti_le = max(0.0, min(1.0, (x - le) / rong))
        return int(round(self.minimum() + ti_le * (self.maximum() - self.minimum())))

    def enterEvent(self, event) -> None:
        self._di_qua = True
        self._chay_lo(1.0)
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._di_qua = False
        if not self._dang_keo:
            self._chay_lo(0.0)
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:
        if (
            event.button() == Qt.MouseButton.LeftButton
            and self.maximum() > self.minimum()
        ):
            self._dang_keo = True
            self._chay_lo(1.0)
            gia_tri = self._gia_tri_tai_x(event.position().x())
            self.setValue(gia_tri)
            self.sliderPressed.emit()
            self.vi_tri_xem_truoc.emit(gia_tri)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._dang_keo and self.maximum() > self.minimum():
            gia_tri = self._gia_tri_tai_x(event.position().x())
            self.setValue(gia_tri)
            self.vi_tri_xem_truoc.emit(gia_tri)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._dang_keo:
            self._dang_keo = False
            if not self._di_qua:
                self._chay_lo(0.0)
            self.sliderReleased.emit()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        le = 6.0
        rong = max(1.0, self.width() - 2 * le)
        giua_y = self.height() / 2.0
        # Ranh gian nhe tu 3.5px len 5px khi di chuot/keo.
        cao_ranh = 3.5 + 1.5 * self._muc_lo
        ranh = QRectF(le, giua_y - cao_ranh / 2.0, rong, cao_ranh)

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(QColor(MAU["nen_chon"])))
        p.drawRoundedRect(ranh, cao_ranh / 2.0, cao_ranh / 2.0)

        khoang = self.maximum() - self.minimum()
        ti_le = (self.value() - self.minimum()) / khoang if khoang > 0 else 0.0
        ti_le = max(0.0, min(1.0, ti_le))

        if ti_le > 0:
            mau_tien = MAU["nhan_sang"] if (self._di_qua or self._dang_keo) else MAU["nhan"]
            p.setBrush(QBrush(QColor(mau_tien)))
            p.drawRoundedRect(
                QRectF(le, giua_y - cao_ranh / 2.0, rong * ti_le, cao_ranh),
                cao_ranh / 2.0,
                cao_ranh / 2.0,
            )

        if self._muc_lo > 0.02 and khoang > 0:
            ban_kinh = 5.5 * self._muc_lo
            tam_x = le + rong * ti_le
            p.setBrush(QBrush(QColor(MAU["chu"])))
            p.setPen(QPen(QColor(MAU["nen"]), 1.5))
            p.drawEllipse(QPointF(tam_x, giua_y), ban_kinh, ban_kinh)

        p.end()


def _tron_mau(a: QColor, b: QColor, t: float) -> QColor:
    t = max(0.0, min(1.0, t))
    return QColor(
        int(round(a.red() + (b.red() - a.red()) * t)),
        int(round(a.green() + (b.green() - a.green()) * t)),
        int(round(a.blue() + (b.blue() - a.blue()) * t)),
    )


class CongTacBatTat(QCheckBox):
    """Cong tac bat/tat dang vien thuoc truot muot 160ms theo kieu macOS/iOS.

    Ke thua QCheckBox nen giu nguyen hoan toan API setChecked/isChecked/toggled.
    """

    RONG_RANH = 34
    CAO_RANH = 20
    KHOANG_CHU = 10

    def __init__(self, text: str = "", parent=None):
        super().__init__(text, parent)
        self._tien_do = 1.0 if self.isChecked() else 0.0
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(thoi_luong_ms(THOI_LUONG_TRANG_THAI_MS))
        self._anim.setEasingCurve(duong_cong_ease_out())
        self._anim.valueChanged.connect(self._on_doi)
        self.toggled.connect(self._on_bat_tat)

    def _on_doi(self, v) -> None:
        self._tien_do = float(v)
        self.update()

    def _on_bat_tat(self, bat: bool) -> None:
        dich = 1.0 if bat else 0.0
        if not self.isVisible():
            self._anim.stop()
            self._tien_do = dich
            self.update()
            return
        self._anim.stop()
        self._anim.setStartValue(self._tien_do)
        self._anim.setEndValue(dich)
        self._anim.start()

    def sizeHint(self) -> QSize:
        fm = self.fontMetrics()
        rong_chu = fm.horizontalAdvance(self.text()) if self.text() else 0
        rong = self.RONG_RANH + (self.KHOANG_CHU + rong_chu if rong_chu else 0)
        cao = max(self.CAO_RANH, fm.height() + 4)
        return QSize(rong, cao)

    def hitButton(self, pos) -> bool:
        return self.rect().contains(pos)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        y_ranh = (self.height() - self.CAO_RANH) / 2.0
        ranh = QRectF(0.0, y_ranh, float(self.RONG_RANH), float(self.CAO_RANH))

        mau_tat = QColor(MAU["nen_chon"])
        mau_bat = QColor(MAU["nhan"])
        mau_ranh = _tron_mau(mau_tat, mau_bat, self._tien_do)

        p.setBrush(QBrush(mau_ranh))
        if self._tien_do < 0.5:
            p.setPen(QPen(QColor(MAU["vien"]), 1.0))
            p.drawRoundedRect(
                ranh.adjusted(0.5, 0.5, -0.5, -0.5),
                self.CAO_RANH / 2.0,
                self.CAO_RANH / 2.0,
            )
        else:
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRoundedRect(ranh, self.CAO_RANH / 2.0, self.CAO_RANH / 2.0)

        # Nut tron ben trong truot tu trai sang phai.
        duong_kinh = self.CAO_RANH - 6.0
        x_trai = 3.0
        x_phai = self.RONG_RANH - duong_kinh - 3.0
        x_nut = x_trai + (x_phai - x_trai) * self._tien_do
        mau_nut = _tron_mau(
            QColor(MAU["chu_vua"]), QColor(MAU["tren_nhan"]), self._tien_do
        )
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(mau_nut))
        p.drawEllipse(QRectF(x_nut, y_ranh + 3.0, duong_kinh, duong_kinh))

        if self.text():
            p.setPen(QColor(MAU["chu"] if self.isEnabled() else MAU["chu_mo"]))
            p.setFont(self.font())
            vung_chu = QRectF(
                self.RONG_RANH + self.KHOANG_CHU,
                0.0,
                max(0.0, self.width() - self.RONG_RANH - self.KHOANG_CHU),
                float(self.height()),
            )
            p.drawText(
                vung_chu,
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                self.text(),
            )
        p.end()


class BoCucChayDong(QLayout):
    """Flow layout tu xuong dong khi cua so thu hep de khong doi chieu rong toi thieu."""

    def __init__(self, parent=None, khoang_ngang: int = 6, khoang_doc: int = 6):
        super().__init__(parent)
        self._items: list = []
        self._h = khoang_ngang
        self._v = khoang_doc
        self.setContentsMargins(0, 0, 0, 0)

    def __del__(self) -> None:
        while self._items:
            self.takeAt(0)

    def addItem(self, item) -> None:
        self._items.append(item)

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index: int):
        if 0 <= index < len(self._items):
            return self._items[index]
        return None

    def takeAt(self, index: int):
        if 0 <= index < len(self._items):
            return self._items.pop(index)
        return None

    def expandingDirections(self) -> Qt.Orientation:
        return Qt.Orientation(0)

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return self._dan_trang(QRect(0, 0, width, 0), chi_do=True)

    def setGeometry(self, rect: QRect) -> None:
        super().setGeometry(rect)
        self._dan_trang(rect, chi_do=False)

    def sizeHint(self) -> QSize:
        return self.minimumSize()

    def minimumSize(self) -> QSize:
        s = QSize()
        for item in self._items:
            s = s.expandedTo(item.minimumSize())
        m = self.contentsMargins()
        return s + QSize(m.left() + m.right(), m.top() + m.bottom())

    def _dan_trang(self, rect: QRect, chi_do: bool) -> int:
        left, top, right, bottom = self.getContentsMargins()
        vung = rect.adjusted(left, top, -right, -bottom)
        x = vung.x()
        y = vung.y()
        cao_dong = 0
        for item in self._items:
            w = item.widget()
            if w is not None and w.isHidden() and self.parentWidget() is not None:
                continue
            sz = item.sizeHint()
            next_x = x + sz.width() + self._h
            if next_x - self._h > vung.right() and cao_dong > 0:
                x = vung.x()
                y = y + cao_dong + self._v
                next_x = x + sz.width() + self._h
                cao_dong = 0
            if not chi_do:
                item.setGeometry(QRect(QPoint(x, y), sz))
            x = next_x
            cao_dong = max(cao_dong, sz.height())
        return y + cao_dong - rect.y() + bottom


