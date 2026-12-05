"""Thanh dieu khien duoi day gan sat mep cua so voi thanh tua full-width."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, QVariantAnimation, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import QHBoxLayout, QLabel, QSizePolicy, QToolTip, QVBoxLayout, QWidget

from musicplayer.ui.covers import BoNhoDemAnhBia
from musicplayer.ui.icons import font_icon
from musicplayer.ui.icons import nhan as nhan_icon
from musicplayer.ui.motion import (
    THOI_LUONG_TRANG_THAI_MS,
    NutCoPhanHoi,
    ThanhTruotMuot,
    _tron_mau,
    duong_cong_ease_out,
    thoi_luong_ms,
)
from musicplayer.ui.theme import CO_CHU, MAU, SO_DO
from musicplayer.ui.vector_icons import ve_icon_vector

TOC_DO_CHON = (1.0, 1.25, 1.5, 2.0, 0.75)


def _mm_ss(ms: int) -> str:
    giay = max(0, int(ms) // 1000)
    phut, du = divmod(giay, 60)
    return f"{phut}:{du:02d}"


def _bia_giu_cho(canh: int, chu: str = "") -> QPixmap:
    """O vuong bo goc giu cho khi bai chua co anh bia."""
    pm = QPixmap(canh, canh)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    duong = QPainterPath()
    duong.addRoundedRect(
        QRectF(0, 0, canh, canh), SO_DO["bo_goc_bia"], SO_DO["bo_goc_bia"]
    )
    p.fillPath(duong, QBrush(QColor(MAU["nen_chon"])))
    p.setPen(QPen(QColor(MAU["vien"]), 1.0))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRoundedRect(
        QRectF(0.5, 0.5, canh - 1.0, canh - 1.0),
        SO_DO["bo_goc_bia"],
        SO_DO["bo_goc_bia"],
    )
    p.setPen(QColor(MAU["chu_mo"]))
    p.setFont(font_icon(16) if not chu else p.font())
    p.drawText(
        pm.rect(),
        Qt.AlignmentFlag.AlignCenter,
        chu[:1].upper() if chu else nhan_icon("nhac"),
    )
    p.end()
    return pm


class _ThanhTuaToanChieuNgang(ThanhTruotMuot):
    """Thanh tua sat mep tren dock: manh 2.5px luc nghi, no day + hien gio khi di chuot."""

    def __init__(self, parent=None):
        super().__init__(Qt.Orientation.Horizontal, parent)
        self._nen_toi_ep = False
        self.setFixedHeight(9)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setAccessibleName("Thanh tua bài hát")

    def dat_nen_toi_ep(self, bat: bool) -> None:
        moi = bool(bat)
        if moi != self._nen_toi_ep:
            self._nen_toi_ep = moi
            self.update()

    def _gia_tri_tai_x(self, x: float) -> int:
        rong = max(1.0, float(self.width()))
        ti_le = max(0.0, min(1.0, x / rong))
        return int(round(self.minimum() + ti_le * (self.maximum() - self.minimum())))

    def mouseMoveEvent(self, event) -> None:
        super().mouseMoveEvent(event)
        if self.maximum() > self.minimum():
            gia_tri = self._gia_tri_tai_x(event.position().x())
            QToolTip.showText(
                event.globalPosition().toPoint(), _mm_ss(gia_tri), self
            )

    def leaveEvent(self, event) -> None:
        QToolTip.hideText()
        super().leaveEvent(event)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        rong = max(1.0, float(self.width()))
        cao_ranh = 2.5 + 2.5 * self._muc_lo
        y_ranh = 0.0
        ranh = QRectF(0.0, y_ranh, rong, cao_ranh)

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(
            QBrush(QColor(255, 255, 255, 48) if self._nen_toi_ep else QColor(MAU["nen_chon"]))
        )
        p.drawRect(ranh)

        khoang = self.maximum() - self.minimum()
        ti_le = (self.value() - self.minimum()) / khoang if khoang > 0 else 0.0
        ti_le = max(0.0, min(1.0, ti_le))

        if ti_le > 0:
            mau_tien = MAU["nhan_sang"] if (self._di_qua or self._dang_keo) else MAU["nhan"]
            p.setBrush(QBrush(QColor(mau_tien)))
            p.drawRect(QRectF(0.0, y_ranh, rong * ti_le, cao_ranh))

        if (self._muc_lo > 0.05 or self.hasFocus()) and khoang > 0:
            ban_kinh = 5.0 * max(self._muc_lo, 0.85 if self.hasFocus() else 0.0)
            tam_x = max(ban_kinh, min(rong - ban_kinh, rong * ti_le))
            p.setBrush(QBrush(QColor(255, 255, 255) if self._nen_toi_ep else QColor(MAU["chu"])))
            p.setPen(QPen(QColor(MAU["nhan"]), 1.5))
            p.drawEllipse(QPointF(tam_x, y_ranh + cao_ranh / 2.0 + 1.0), ban_kinh, ban_kinh)

        p.end()


class _NutIconVector(NutCoPhanHoi):
    """Nut dieu khien tu ve vector sac net, ho tro TabFocus va vong focus."""

    def __init__(
        self,
        ten_icon: str,
        co_icon: float = 15.0,
        la_chinh: bool = False,
        co_cham_bat: bool = False,
        ti_le_nhan: float | None = None,
        parent=None,
    ):
        super().__init__(
            nhan_icon(ten_icon) if ten_icon in ("play", "pause", "truoc", "sau", "ngau_nhien", "lap", "lap_mot", "loa", "loa_tat") else "",
            ti_le_nhan=ti_le_nhan if ti_le_nhan is not None else (0.92 if la_chinh else 0.94),
            parent=parent,
        )
        self._ten_icon = ten_icon
        self._co_icon = co_icon
        self._la_chinh = la_chinh
        self._co_cham_bat = co_cham_bat
        self._muc_hover = 0.0
        self._nen_toi_ep = False

        self._anim_hover = QVariantAnimation(self)
        self._anim_hover.setDuration(thoi_luong_ms(THOI_LUONG_TRANG_THAI_MS))
        self._anim_hover.setEasingCurve(duong_cong_ease_out())
        self._anim_hover.valueChanged.connect(self._on_hover)

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)

    def sizeHint(self) -> QSize:
        ms = self.minimumSize()
        if ms.isValid() and not ms.isEmpty():
            return ms
        return QSize(38, 38) if self._la_chinh else QSize(28, 28)

    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()

    def _on_hover(self, v) -> None:
        self._muc_hover = float(v)
        self.update()

    def _chay_hover(self, dich: float) -> None:
        self._anim_hover.stop()
        self._anim_hover.setDuration(thoi_luong_ms(THOI_LUONG_TRANG_THAI_MS))
        self._anim_hover.setStartValue(self._muc_hover)
        self._anim_hover.setEndValue(dich)
        self._anim_hover.start()

    def dat_icon(self, ten_icon: str, ten_chu: str | None = None) -> None:
        self._ten_icon = ten_icon
        khoa_chu = ten_chu if ten_chu is not None else ten_icon
        if khoa_chu in ("play", "pause", "truoc", "sau", "ngau_nhien", "lap", "lap_mot", "loa", "loa_tat"):
            self.setText(nhan_icon(khoa_chu))
        self.update()

    def enterEvent(self, event) -> None:
        self._chay_hover(1.0)
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._chay_hover(0.0)
        super().leaveEvent(event)

    def dat_nen_toi_ep(self, bat: bool) -> None:
        moi = bool(bat)
        if moi != self._nen_toi_ep:
            self._nen_toi_ep = moi
            self.update()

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
            nen_thuong = QColor(255, 255, 255, 242) if self._nen_toi_ep else QColor(MAU["chu"])
            ic_thuong = QColor(16, 15, 22) if self._nen_toi_ep else QColor(MAU["nen"])
            mau_nen = _tron_mau(nen_thuong, QColor(MAU["nhan"]), self._muc_hover)
            mau_ic = _tron_mau(ic_thuong, QColor(MAU["tren_nhan"]), self._muc_hover)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(mau_nen))
            p.drawEllipse(QRectF(2.0, 2.0, self.width() - 4.0, self.height() - 4.0))
            ve_icon_vector(
                p,
                self._ten_icon,
                QRectF(0.0, 0.0, float(self.width()), float(self.height())),
                mau_ic,
                co=self._co_icon,
            )
        else:
            if self._muc_hover > 0.02:
                nen = QColor(255, 255, 255, int(round(38 * self._muc_hover))) if self._nen_toi_ep else QColor(MAU["nen_noi"])
                if not self._nen_toi_ep:
                    nen.setAlpha(int(round(220 * self._muc_hover)))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(nen))
                p.drawEllipse(QRectF(1.0, 1.0, self.width() - 2.0, self.height() - 2.0))

            dang_bat = self.isCheckable() and self.isChecked()
            if dang_bat:
                mau_icon = _tron_mau(
                    QColor(MAU["nhan"]), QColor(MAU["nhan_sang"]), self._muc_hover
                )
            elif self._nen_toi_ep:
                mau_icon = _tron_mau(
                    QColor(255, 255, 255, 195),
                    QColor(255, 255, 255, 250),
                    self._muc_hover,
                )
            else:
                mau_icon = _tron_mau(
                    QColor(MAU["chu_vua"]), QColor(MAU["chu"]), self._muc_hover
                )

            lech_y = -1.5 if (self._co_cham_bat and dang_bat) else 0.0
            vung_icon = QRectF(0.0, lech_y, float(self.width()), float(self.height()))
            ve_icon_vector(p, self._ten_icon, vung_icon, mau_icon, co=self._co_icon)

            if self._co_cham_bat and dang_bat:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(QColor(MAU["nhan"])))
                p.drawEllipse(QPointF(cx, self.height() - 4.2), 1.8, 1.8)

        if self.hasFocus():
            p.setPen(QPen(QColor(MAU["nhan"]), 2.0))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(QRectF(1.5, 1.5, self.width() - 3.0, self.height() - 3.0))

        p.end()


class _BiaBamDuoc(QLabel):
    """Anh bia o thanh duoi: bam de mo che do Dang phat toan cua so."""

    da_bam = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Mở màn hình Đang phát (Ctrl+P)")
        self.setAccessibleName("Mở màn hình Đang phát")

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(
            event.position().toPoint()
        ):
            self.da_bam.emit()
            event.accept()
            return
        super().mouseReleaseEvent(event)


class PlayerBar(QWidget):
    """Thanh dieu khien duoi day gan sat mep cua so voi thanh tua full-width."""

    yeu_cau_phat_dung = Signal()
    yeu_cau_bai_sau = Signal()
    yeu_cau_bai_truoc = Signal()
    yeu_cau_tua = Signal(int)
    yeu_cau_am_luong = Signal(int)
    yeu_cau_ngau_nhien = Signal(bool)
    yeu_cau_lap = Signal()
    yeu_cau_hen_gio = Signal()
    yeu_cau_toc_do = Signal(float)
    yeu_cau_mo_hang_doi = Signal()
    yeu_cau_mo_loi = Signal()
    yeu_cau_mo_dang_phat = Signal()
    yeu_cau_doi_yeu_thich = Signal(int, bool)

    def __init__(self, cache: BoNhoDemAnhBia, parent=None):
        super().__init__(parent)
        self.setObjectName("thanh_duoi")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.cache = cache
        self._dang_keo = False
        self._am_luong_truoc_tat = 70
        self._toc_do = 1.0
        self._mau_nhan_dong: QColor | None = None
        self._track_id: int | None = None
        self._ten_goc = ""
        self._nghe_si_goc = ""

        # Thanh tua chay sat mep tren toan bo chieu ngang cua thanh day.
        self.thanh_tua = _ThanhTuaToanChieuNgang()
        self.thanh_tua.setRange(0, 0)
        self.thanh_tua.setCursor(Qt.CursorShape.PointingHandCursor)
        self.thanh_tua.sliderPressed.connect(self._on_bam_thanh_tua)
        self.thanh_tua.sliderReleased.connect(self._on_tha_thanh_tua)
        self.thanh_tua.vi_tri_xem_truoc.connect(
            lambda ms: self.nhan_vi_tri.setText(_mm_ss(int(ms)))
        )

        cd = SO_DO["bia_lon"]
        self.anh_bia = _BiaBamDuoc()
        self.anh_bia.setFixedSize(cd, cd)
        self.anh_bia.setPixmap(_bia_giu_cho(cd))
        self.anh_bia.da_bam.connect(self.yeu_cau_mo_dang_phat)

        self.nhan_ten = QLabel("")
        self.nhan_ten.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        f_ten = self.nhan_ten.font()
        f_ten.setBold(True)
        self.nhan_ten.setFont(f_ten)

        self.nhan_nghe_si = QLabel("")
        self.nhan_nghe_si.setObjectName("chu_vua")
        self.nhan_nghe_si.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )

        self.nut_yeu_thich = _NutIconVector("tim", co_icon=14.0)
        self.nut_yeu_thich.setObjectName("nut_phang")
        self.nut_yeu_thich.setCheckable(True)
        self.nut_yeu_thich.setFixedSize(28, 28)
        self.nut_yeu_thich.setEnabled(False)
        self.nut_yeu_thich.setToolTip("Yêu thích")
        self.nut_yeu_thich.setAccessibleName("Đánh dấu yêu thích bài đang phát")
        self.nut_yeu_thich.clicked.connect(self._on_bam_yeu_thich)

        cot_ten = QVBoxLayout()
        cot_ten.setContentsMargins(0, 0, 0, 0)
        cot_ten.setSpacing(2)
        cot_ten.addStretch(1)
        cot_ten.addWidget(self.nhan_ten)
        cot_ten.addWidget(self.nhan_nghe_si)
        cot_ten.addStretch(1)

        self._khung_chu = QWidget()
        self._khung_chu.setObjectName("hop_trong")
        self._khung_chu.setMinimumWidth(0)
        self._khung_chu.setMaximumWidth(250)
        self._khung_chu.setSizePolicy(
            QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred
        )
        self._khung_chu.setLayout(cot_ten)
        self._khung_chu.installEventFilter(self)

        cum_trai = QHBoxLayout()
        cum_trai.setContentsMargins(0, 0, 0, 0)
        cum_trai.setSpacing(10)
        cum_trai.addWidget(self.anh_bia, 0, Qt.AlignmentFlag.AlignVCenter)
        cum_trai.addWidget(self._khung_chu, 10)
        cum_trai.addWidget(self.nut_yeu_thich, 0, Qt.AlignmentFlag.AlignVCenter)
        cum_trai.addStretch(1)

        # Cum dieu khien trung tam doi xung 5 nut.
        self.nut_ngau_nhien = _NutIconVector(
            "ngau_nhien", co_icon=13.5, co_cham_bat=True
        )
        self.nut_ngau_nhien.setObjectName("nut_phang")
        self.nut_ngau_nhien.setCheckable(True)
        self.nut_ngau_nhien.setFixedSize(28, 28)
        self.nut_ngau_nhien.setToolTip("Phát ngẫu nhiên")
        self.nut_ngau_nhien.setAccessibleName("Phát ngẫu nhiên")

        self.nut_truoc = _NutIconVector("truoc", co_icon=14.5)
        self.nut_truoc.setObjectName("nut_phang")
        self.nut_truoc.setFixedSize(30, 30)
        self.nut_truoc.setToolTip("Bài trước")
        self.nut_truoc.setAccessibleName("Bài trước")

        self.nut_phat = _NutIconVector("play", co_icon=16.0, la_chinh=True)
        self.nut_phat.setObjectName("nut_phat")
        self.nut_phat.setFixedSize(38, 38)
        self.nut_phat.setToolTip("Phát / Tạm dừng (Space)")
        self.nut_phat.setAccessibleName("Phát hoặc tạm dừng")

        self.nut_sau = _NutIconVector("sau", co_icon=14.5)
        self.nut_sau.setObjectName("nut_phang")
        self.nut_sau.setFixedSize(30, 30)
        self.nut_sau.setToolTip("Bài sau")
        self.nut_sau.setAccessibleName("Bài sau")

        self.nut_lap = _NutIconVector("lap", co_icon=13.5, co_cham_bat=True)
        self.nut_lap.setObjectName("nut_phang")
        self.nut_lap.setCheckable(True)
        self.nut_lap.setFixedSize(28, 28)
        self.nut_lap.setToolTip("Lặp: tắt")
        self.nut_lap.setAccessibleName("Chế độ lặp")

        self.nut_hen_gio = _NutIconVector(
            "hen_gio", co_icon=13.5, co_cham_bat=True
        )
        self.nut_hen_gio.setObjectName("nut_phang")
        self.nut_hen_gio.setCheckable(True)
        self.nut_hen_gio.setFixedSize(28, 28)
        self.nut_hen_gio.setToolTip("Hẹn giờ tắt (Ctrl+T)")
        self.nut_hen_gio.setAccessibleName("Hẹn giờ tắt")
        self.nut_hen_gio.clicked.connect(self._on_bam_hen_gio)

        self.nut_toc_do = NutCoPhanHoi("1x")
        self.nut_toc_do.setObjectName("nut_loc_nho")
        self.nut_toc_do.setFixedSize(34, 24)
        self.nut_toc_do.setStyleSheet("padding: 2px 4px; font-size: 11px;")
        self.nut_toc_do.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_toc_do.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.nut_toc_do.setToolTip("Tốc độ phát (1x)")
        self.nut_toc_do.setAccessibleName("Tốc độ phát")
        self.nut_toc_do.clicked.connect(self._on_xoay_toc_do)

        self.nut_loi = _NutIconVector("loi", co_icon=14.0, co_cham_bat=True)
        self.nut_loi.setObjectName("nut_phang")
        self.nut_loi.setCheckable(True)
        self.nut_loi.setFixedSize(28, 28)
        self.nut_loi.setToolTip("Lời bài hát (Ctrl+L)")
        self.nut_loi.setAccessibleName("Lời bài hát")
        self.nut_loi.clicked.connect(self._on_bam_loi)

        self.nut_hang_doi = _NutIconVector("hang_doi", co_icon=14.0, co_cham_bat=True)
        self.nut_hang_doi.setObjectName("nut_phang")
        self.nut_hang_doi.setCheckable(True)
        self.nut_hang_doi.setFixedSize(28, 28)
        self.nut_hang_doi.setToolTip("Hàng đợi phát (Ctrl+U)")
        self.nut_hang_doi.setAccessibleName("Hàng đợi phát")
        self.nut_hang_doi.clicked.connect(self._on_bam_hang_doi)

        self.nut_phong_to = _NutIconVector("len_man_hinh", co_icon=13.5)
        self.nut_phong_to.setObjectName("nut_phang")
        self.nut_phong_to.setFixedSize(28, 28)
        self.nut_phong_to.setToolTip("Mở màn hình Đang phát (Ctrl+P)")
        self.nut_phong_to.setAccessibleName("Mở màn hình Đang phát")
        self.nut_phong_to.clicked.connect(self.yeu_cau_mo_dang_phat)

        self.nhan_loa = _NutIconVector("loa", co_icon=14.5)
        self.nhan_loa.setObjectName("nut_phang")
        self.nhan_loa.setFixedSize(28, 28)
        self.nhan_loa.setToolTip("Tắt tiếng (M)")
        self.nhan_loa.setAccessibleName("Tắt hoặc bật tiếng")
        self.nhan_loa.clicked.connect(self._on_bam_loa)

        self.nhan_vi_tri = QLabel("0:00")
        self.nhan_vi_tri.setObjectName("chu_mo")
        self.nhan_tong = QLabel("0:00")
        self.nhan_tong.setObjectName("chu_mo")
        self._nhan_chia = QLabel("/")
        self._nhan_chia.setObjectName("chu_mo")
        for n in (self.nhan_vi_tri, self.nhan_tong):
            f = n.font()
            f.setPointSize(CO_CHU["rat_nho"])
            n.setFont(f)
            n.setMinimumWidth(26)
        self.nhan_vi_tri.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )

        self.thanh_am_luong = ThanhTruotMuot(Qt.Orientation.Horizontal)
        self.thanh_am_luong.setRange(0, 100)
        self.thanh_am_luong.setValue(70)
        self.thanh_am_luong.setFixedWidth(52)
        self.thanh_am_luong.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.thanh_am_luong.setAccessibleName("Âm lượng")
        self.thanh_am_luong.setCursor(Qt.CursorShape.PointingHandCursor)
        self.thanh_am_luong.valueChanged.connect(self._on_doi_am_luong)

        self.nut_phat.clicked.connect(self.yeu_cau_phat_dung)
        self.nut_sau.clicked.connect(self.yeu_cau_bai_sau)
        self.nut_truoc.clicked.connect(self.yeu_cau_bai_truoc)
        self.nut_lap.clicked.connect(self.yeu_cau_lap)
        self.nut_ngau_nhien.toggled.connect(self.yeu_cau_ngau_nhien)

        cum_nut = QHBoxLayout()
        cum_nut.setContentsMargins(0, 0, 0, 0)
        cum_nut.setSpacing(4)
        cum_nut.addWidget(self.nut_ngau_nhien)
        cum_nut.addWidget(self.nut_truoc)
        cum_nut.addWidget(self.nut_phat)
        cum_nut.addWidget(self.nut_sau)
        cum_nut.addWidget(self.nut_lap)

        cum_phai = QHBoxLayout()
        cum_phai.setContentsMargins(0, 0, 0, 0)
        cum_phai.setSpacing(2)
        cum_phai.addStretch(1)
        cum_phai.addWidget(self.nhan_vi_tri)
        cum_phai.addWidget(self._nhan_chia)
        cum_phai.addWidget(self.nhan_tong)
        cum_phai.addSpacing(4)
        cum_phai.addWidget(self.nhan_loa)
        cum_phai.addWidget(self.thanh_am_luong)
        cum_phai.addWidget(self.nut_toc_do)
        cum_phai.addWidget(self.nut_hen_gio)
        cum_phai.addWidget(self.nut_loi)
        cum_phai.addWidget(self.nut_hang_doi)
        cum_phai.addWidget(self.nut_phong_to)

        hang_noi_dung = QHBoxLayout()
        hang_noi_dung.setContentsMargins(16, 4, 16, 6)
        hang_noi_dung.setSpacing(8)
        hang_noi_dung.addLayout(cum_trai, 3)
        hang_noi_dung.addLayout(cum_nut, 0)
        hang_noi_dung.addLayout(cum_phai, 3)

        goc = QVBoxLayout(self)
        goc.setContentsMargins(0, 0, 0, 0)
        goc.setSpacing(0)
        goc.addWidget(self.thanh_tua)
        goc.addLayout(hang_noi_dung, 1)
        self.setFixedHeight(SO_DO["thanh_duoi_cao"])

    def dat_che_do_dang_phat(self, bat: bool) -> None:
        moi = bool(bat)
        self.setProperty("dang_phat", "true" if moi else "false")
        self.style().unpolish(self)
        self.style().polish(self)
        self.thanh_tua.dat_nen_toi_ep(moi)
        for nut in (
            self.nut_yeu_thich,
            self.nut_ngau_nhien,
            self.nut_truoc,
            self.nut_phat,
            self.nut_sau,
            self.nut_lap,
            self.nhan_loa,
            self.nut_hen_gio,
            self.nut_loi,
            self.nut_hang_doi,
            self.nut_phong_to,
        ):
            if hasattr(nut, "dat_nen_toi_ep"):
                nut.dat_nen_toi_ep(moi)
        self.nut_phong_to.setToolTip(
            "Quay lại Thư viện (Esc)" if moi else "Mở màn hình Đang phát (Ctrl+P)"
        )
        self.update()

    def dat_mau_nhan(self, mau: QColor | None) -> None:
        self._mau_nhan_dong = mau
        self.update()

    def paintEvent(self, event) -> None:
        super().paintEvent(event)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._cap_nhat_chu_elide()

    def eventFilter(self, obj, event) -> bool:
        if obj is self._khung_chu and event.type() == QEvent.Type.Resize:
            self._elide_theo_rong(max(24, self._khung_chu.width()))
        return super().eventFilter(obj, event)

    def _elide_theo_rong(self, rong: int) -> None:
        self.nhan_ten.setText(
            self.nhan_ten.fontMetrics().elidedText(
                self._ten_goc, Qt.TextElideMode.ElideRight, rong
            )
        )
        self.nhan_nghe_si.setText(
            self.nhan_nghe_si.fontMetrics().elidedText(
                self._nghe_si_goc, Qt.TextElideMode.ElideRight, rong
            )
        )

    def _cap_nhat_chu_elide(self) -> None:
        w_ten = self.nhan_ten.fontMetrics().horizontalAdvance(self._ten_goc)
        w_ns = self.nhan_nghe_si.fontMetrics().horizontalAdvance(self._nghe_si_goc)
        rong_mong_muon = min(260, max(56, max(w_ten, w_ns) + 16))
        self._khung_chu.setMaximumWidth(rong_mong_muon)
        if self.isVisible() and self.width() > 0 and self.layout() is not None:
            self.layout().activate()
        rong_thuc = self._khung_chu.width()
        rong = rong_thuc if (self.isVisible() and rong_thuc > 24) else rong_mong_muon
        self._elide_theo_rong(rong)

    def _on_bam_yeu_thich(self) -> None:
        if self._track_id is None:
            self.nut_yeu_thich.setChecked(False)
            return
        self.nut_yeu_thich.dat_icon(
            "tim_day" if self.nut_yeu_thich.isChecked() else "tim"
        )
        self.yeu_cau_doi_yeu_thich.emit(
            self._track_id, self.nut_yeu_thich.isChecked()
        )

    def _on_bam_hen_gio(self) -> None:
        self.nut_hen_gio.setChecked(not self.nut_hen_gio.isChecked())
        self.yeu_cau_hen_gio.emit()

    def _on_xoay_toc_do(self) -> None:
        try:
            idx = TOC_DO_CHON.index(self._toc_do)
        except ValueError:
            idx = -1
        moi = TOC_DO_CHON[(idx + 1) % len(TOC_DO_CHON)]
        self.dat_toc_do(moi)
        self.yeu_cau_toc_do.emit(moi)

    def dat_toc_do(self, rate: float) -> None:
        self._toc_do = float(rate)
        nhan = f"{self._toc_do:g}x"
        self.nut_toc_do.setText(nhan)
        self.nut_toc_do.setToolTip(f"Tốc độ phát ({nhan})")

    def _on_bam_loi(self) -> None:
        self.nut_loi.setChecked(not self.nut_loi.isChecked())
        self.yeu_cau_mo_loi.emit()

    def _on_bam_hang_doi(self) -> None:
        self.nut_hang_doi.setChecked(not self.nut_hang_doi.isChecked())
        self.yeu_cau_mo_hang_doi.emit()

    def dat_trang_thai_ngan_phu(self, ten: str | None) -> None:
        for nut, khoa in (
            (self.nut_loi, "loi"),
            (self.nut_hang_doi, "hang_doi"),
        ):
            nut.blockSignals(True)
            nut.setChecked(ten == khoa)
            nut.blockSignals(False)
            nut.update()

    def dat_hen_gio(self, dang_bat: bool, nhan_con_lai: str = "") -> None:
        self.nut_hen_gio.blockSignals(True)
        self.nut_hen_gio.setChecked(bool(dang_bat))
        self.nut_hen_gio.blockSignals(False)
        self.nut_hen_gio.setToolTip(
            f"Hẹn giờ tắt: còn {nhan_con_lai}"
            if dang_bat and nhan_con_lai
            else "Hẹn giờ tắt (Ctrl+T)"
        )
        self.nut_hen_gio.update()

    def _cap_nhat_icon_loa(self, muc: int) -> None:
        if muc <= 0:
            self.nhan_loa.dat_icon("loa_tat", "loa_tat")
            self.nhan_loa.setToolTip("Bật tiếng (M)")
        elif muc <= 45:
            self.nhan_loa.dat_icon("loa_vua", "loa")
            self.nhan_loa.setToolTip(f"Tắt tiếng ({muc}%)")
        else:
            self.nhan_loa.dat_icon("loa", "loa")
            self.nhan_loa.setToolTip(f"Tắt tiếng ({muc}%)")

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

    def _on_bam_thanh_tua(self) -> None:
        self._dang_keo = True

    def _on_tha_thanh_tua(self) -> None:
        self._dang_keo = False
        self.yeu_cau_tua.emit(self.thanh_tua.value())

    def dat_bai(self, track) -> None:
        cd = SO_DO["bia_lon"]
        if track is None:
            self._track_id = None
            self._ten_goc = ""
            self._nghe_si_goc = ""
            self.nhan_ten.setText("")
            self.nhan_ten.setToolTip("")
            self.nhan_nghe_si.setText("")
            self.nhan_nghe_si.setToolTip("")
            self.anh_bia.setPixmap(_bia_giu_cho(cd))
            self.nut_yeu_thich.blockSignals(True)
            self.nut_yeu_thich.setChecked(False)
            self.nut_yeu_thich.dat_icon("tim")
            self.nut_yeu_thich.setEnabled(False)
            self.nut_yeu_thich.blockSignals(False)
            return

        self._track_id = track.id
        self._ten_goc = track.title
        self._nghe_si_goc = track.artist
        self.nhan_ten.setToolTip(track.title)
        self.nhan_nghe_si.setToolTip(track.artist)
        self._cap_nhat_chu_elide()

        yt = bool(getattr(track, "is_favorite", False))
        self.nut_yeu_thich.setEnabled(True)
        self.nut_yeu_thich.blockSignals(True)
        self.nut_yeu_thich.setChecked(yt)
        self.nut_yeu_thich.dat_icon("tim_day" if yt else "tim")
        self.nut_yeu_thich.blockSignals(False)

        pm = self.cache.lay_bo_goc(track.cover_path, cd, cd, SO_DO["bo_goc_bia"])
        if pm is not None:
            self.anh_bia.setPixmap(pm)
        else:
            self.anh_bia.setPixmap(_bia_giu_cho(cd, track.title))

    def dat_trang_thai(self, trang_thai: str) -> None:
        self.nut_phat.dat_icon("pause" if trang_thai == "playing" else "play")

    def dat_vi_tri(self, ms: int) -> None:
        if self._dang_keo:
            return
        self.thanh_tua.setValue(int(ms))
        self.nhan_vi_tri.setText(_mm_ss(int(ms)))

    def dat_thoi_luong(self, ms: int) -> None:
        self.thanh_tua.setRange(0, int(ms))
        self.nhan_tong.setText(_mm_ss(int(ms)))

    def dat_am_luong(self, muc: int) -> None:
        gia_tri = int(muc)
        if gia_tri > 0:
            self._am_luong_truoc_tat = gia_tri
        self.thanh_am_luong.blockSignals(True)
        self.thanh_am_luong.setValue(gia_tri)
        self.thanh_am_luong.blockSignals(False)
        self._cap_nhat_icon_loa(gia_tri)

    def dat_che_do(self, shuffle: bool, repeat: str) -> None:
        self.nut_ngau_nhien.blockSignals(True)
        self.nut_ngau_nhien.setChecked(bool(shuffle))
        self.nut_ngau_nhien.blockSignals(False)
        self.nut_ngau_nhien.update()

        self.nut_lap.blockSignals(True)
        self.nut_lap.dat_icon("lap_mot" if repeat == "one" else "lap")
        self.nut_lap.setChecked(repeat in ("one", "all"))
        self.nut_lap.setToolTip(
            {"off": "Lặp: tắt", "one": "Lặp một bài", "all": "Lặp tất cả"}.get(
                repeat, f"Lặp: {repeat}"
            )
        )
        self.nut_lap.blockSignals(False)
        self.nut_lap.update()
