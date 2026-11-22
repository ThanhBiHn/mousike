from PySide6.QtCore import QPointF, QRectF, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QBrush, QColor, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from musicplayer.ui.covers import BoNhoDemAnhBia
from musicplayer.ui.icons import font_icon
from musicplayer.ui.icons import nhan as nhan_icon
from musicplayer.ui.motion import (
    THOI_LUONG_TRANG_THAI_MS,
    NutCoPhanHoi,
    ThanhTruotMuot,
    _tron_mau,
    duong_cong_ease_out,
)
from musicplayer.ui.theme import CO_CHU, MAU, SO_DO
from musicplayer.ui.vector_icons import ve_icon_vector

# Co dinh be rong cot ten bai. Khong co gioi han nay thi mot ten bai dai se
# keo ca thanh duoi rong ra va cua so khong bao gio thu hep duoc.
RONG_COT_TEN = 144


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
    p.setFont(font_icon(18) if not chu else p.font())
    p.drawText(
        pm.rect(),
        Qt.AlignmentFlag.AlignCenter,
        chu[:1].upper() if chu else nhan_icon("nhac"),
    )
    p.end()
    return pm


class _NutIconVector(NutCoPhanHoi):
    """Nut dieu khien tu ve bang vector QPainter + phan hoi nhan scale(0.92..0.95).

    Van giu text() bang icons.nhan(...) de tuong thich test va tro nang,
    nhung ve truc tiep bang hinh hoc vector sac net o moi DPI/HDH.
    """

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
            nhan_icon(ten_icon),
            ti_le_nhan=ti_le_nhan if ti_le_nhan is not None else (0.92 if la_chinh else 0.94),
            parent=parent,
        )
        self._ten_icon = ten_icon
        self._co_icon = co_icon
        self._la_chinh = la_chinh
        self._co_cham_bat = co_cham_bat
        self._muc_hover = 0.0

        self._anim_hover = QVariantAnimation(self)
        self._anim_hover.setDuration(THOI_LUONG_TRANG_THAI_MS)
        self._anim_hover.setEasingCurve(duong_cong_ease_out())
        self._anim_hover.valueChanged.connect(self._on_hover)

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def _on_hover(self, v) -> None:
        self._muc_hover = float(v)
        self.update()

    def _chay_hover(self, dich: float) -> None:
        self._anim_hover.stop()
        self._anim_hover.setStartValue(self._muc_hover)
        self._anim_hover.setEndValue(dich)
        self._anim_hover.start()

    def dat_icon(self, ten_icon: str, ten_chu: str | None = None) -> None:
        self._ten_icon = ten_icon
        self.setText(nhan_icon(ten_chu if ten_chu is not None else ten_icon))
        self.update()

    def enterEvent(self, event) -> None:
        self._chay_hover(1.0)
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._chay_hover(0.0)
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
            # Nut phat trung tam: dia tron trang nga tuong phan cao tren nen toi,
            # co quang nhan mong khi di chuot de tao chieu sau tinh te.
            if self._muc_hover > 0.02:
                quang = QColor(MAU["nhan"])
                quang.setAlpha(int(round(65 * self._muc_hover)))
                p.setPen(QPen(quang, 2.0))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawEllipse(QRectF(1.0, 1.0, self.width() - 2.0, self.height() - 2.0))

            mau_nen = _tron_mau(
                QColor(MAU["chu"]), QColor(MAU["nhan_sang"]), 0.14 * self._muc_hover
            )
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(mau_nen))
            p.drawEllipse(QRectF(2.0, 2.0, self.width() - 4.0, self.height() - 4.0))

            ve_icon_vector(
                p,
                self._ten_icon,
                QRectF(0.0, 0.0, float(self.width()), float(self.height())),
                QColor(MAU["nen"]),
                co=self._co_icon,
            )
        else:
            # Nen tron mo chi hien khi di chuot (giu thanh dieu khien sach se luc nghi).
            if self._muc_hover > 0.02:
                nen = QColor(MAU["nen_noi"])
                nen.setAlpha(int(round(220 * self._muc_hover)))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(nen))
                p.drawEllipse(QRectF(1.0, 1.0, self.width() - 2.0, self.height() - 2.0))

            dang_bat = self.isCheckable() and self.isChecked()
            if dang_bat:
                mau_icon = _tron_mau(
                    QColor(MAU["nhan"]), QColor(MAU["nhan_sang"]), self._muc_hover
                )
            else:
                mau_icon = _tron_mau(
                    QColor(MAU["chu_vua"]), QColor(MAU["chu"]), self._muc_hover
                )

            # Khi co cham chi bao ben duoi, day nhe icon len 1.5px cho can bang quang hoc.
            lech_y = -1.5 if (self._co_cham_bat and dang_bat) else 0.0
            vung_icon = QRectF(0.0, lech_y, float(self.width()), float(self.height()))
            ve_icon_vector(p, self._ten_icon, vung_icon, mau_icon, co=self._co_icon)

            if self._co_cham_bat and dang_bat:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(QColor(MAU["nhan"])))
                p.drawEllipse(QPointF(cx, self.height() - 4.2), 1.8, 1.8)

        p.end()


class PlayerBar(QWidget):
    """Thanh dieu khien duoi day.

    Gom ba vung can doi:
    - Trai: anh bia 56x56 co vien 1px + ten bai + nghe si.
    - Giua: cum 5 nut doi xung [Ngau nhien | Truoc | Phat/Dung | Sau | Lap]
      nam tren thanh tua toi gian co moc thoi gian so deu.
    - Phai: nut loa vector 3 muc (tat/vua/to) + thanh am luong muot.
    """

    yeu_cau_phat_dung = Signal()
    yeu_cau_bai_sau = Signal()
    yeu_cau_bai_truoc = Signal()
    yeu_cau_tua = Signal(int)
    yeu_cau_am_luong = Signal(int)
    yeu_cau_ngau_nhien = Signal(bool)
    yeu_cau_lap = Signal()
    yeu_cau_hen_gio = Signal()

    def __init__(self, cache: BoNhoDemAnhBia, parent=None):
        super().__init__(parent)
        self.setObjectName("thanh_duoi")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.cache = cache
        self._dang_keo = False
        self._am_luong_truoc_tat = 70

        cd = SO_DO["bia_lon"]
        self.anh_bia = QLabel()
        self.anh_bia.setFixedSize(cd, cd)
        self.anh_bia.setPixmap(_bia_giu_cho(cd))

        self.nhan_ten = QLabel("")
        self.nhan_ten.setFixedWidth(RONG_COT_TEN)
        f_ten = self.nhan_ten.font()
        f_ten.setBold(True)
        self.nhan_ten.setFont(f_ten)

        self.nhan_nghe_si = QLabel("")
        self.nhan_nghe_si.setObjectName("chu_vua")
        self.nhan_nghe_si.setFixedWidth(RONG_COT_TEN)

        cot_ten = QVBoxLayout()
        cot_ten.setContentsMargins(0, 0, 0, 0)
        cot_ten.setSpacing(2)
        cot_ten.addStretch(1)
        cot_ten.addWidget(self.nhan_ten)
        cot_ten.addWidget(self.nhan_nghe_si)
        cot_ten.addStretch(1)

        # Cum dieu khien trung tam doi xung 5 nut.
        self.nut_ngau_nhien = _NutIconVector(
            "ngau_nhien", co_icon=14.0, co_cham_bat=True
        )
        self.nut_ngau_nhien.setObjectName("nut_phang")
        self.nut_ngau_nhien.setCheckable(True)
        self.nut_ngau_nhien.setFixedSize(30, 30)
        self.nut_ngau_nhien.setToolTip("Phát ngẫu nhiên")

        self.nut_truoc = _NutIconVector("truoc", co_icon=15.0)
        self.nut_truoc.setObjectName("nut_phang")
        self.nut_truoc.setFixedSize(32, 32)
        self.nut_truoc.setToolTip("Bài trước")

        self.nut_phat = _NutIconVector("play", co_icon=16.5, la_chinh=True)
        self.nut_phat.setObjectName("nut_phat")
        self.nut_phat.setFixedSize(38, 38)
        self.nut_phat.setToolTip("Phát / Tạm dừng")

        self.nut_sau = _NutIconVector("sau", co_icon=15.0)
        self.nut_sau.setObjectName("nut_phang")
        self.nut_sau.setFixedSize(32, 32)
        self.nut_sau.setToolTip("Bài sau")

        self.nut_lap = _NutIconVector("lap", co_icon=14.0, co_cham_bat=True)
        self.nut_lap.setObjectName("nut_phang")
        self.nut_lap.setCheckable(True)
        self.nut_lap.setFixedSize(30, 30)
        self.nut_lap.setToolTip("Lặp: tắt")

        self.nut_hen_gio = _NutIconVector(
            "hen_gio", co_icon=13.5, co_cham_bat=True
        )
        self.nut_hen_gio.setObjectName("nut_phang")
        self.nut_hen_gio.setCheckable(True)
        self.nut_hen_gio.setFixedSize(28, 28)
        self.nut_hen_gio.setToolTip("Hẹn giờ tắt (Ctrl+T)")
        self.nut_hen_gio.clicked.connect(self._on_bam_hen_gio)

        # Giu ten thuoc tinh nhan_loa de tuong thich test, bam de tat/mo tieng nhanh.
        self.nhan_loa = _NutIconVector("loa", co_icon=15.0)
        self.nhan_loa.setObjectName("nut_phang")
        self.nhan_loa.setFixedSize(30, 30)
        self.nhan_loa.setToolTip("Tắt tiếng")
        self.nhan_loa.clicked.connect(self._on_bam_loa)

        self.nhan_vi_tri = QLabel("0:00")
        self.nhan_vi_tri.setObjectName("chu_mo")
        self.nhan_tong = QLabel("0:00")
        self.nhan_tong.setObjectName("chu_mo")
        for n in (self.nhan_vi_tri, self.nhan_tong):
            f = n.font()
            f.setPointSize(CO_CHU["rat_nho"])
            f.setStyleHint(f.StyleHint.Monospace)
            n.setFont(f)
            n.setFixedWidth(36)
        self.nhan_vi_tri.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )

        self.thanh_tua = ThanhTruotMuot(Qt.Orientation.Horizontal)
        self.thanh_tua.setRange(0, 0)
        self.thanh_tua.setCursor(Qt.CursorShape.PointingHandCursor)
        self.thanh_tua.sliderPressed.connect(self._on_bam_thanh_tua)
        self.thanh_tua.sliderReleased.connect(self._on_tha_thanh_tua)
        self.thanh_tua.vi_tri_xem_truoc.connect(
            lambda ms: self.nhan_vi_tri.setText(_mm_ss(int(ms)))
        )

        self.thanh_am_luong = ThanhTruotMuot(Qt.Orientation.Horizontal)
        self.thanh_am_luong.setRange(0, 100)
        self.thanh_am_luong.setValue(70)
        self.thanh_am_luong.setFixedWidth(82)
        self.thanh_am_luong.setCursor(Qt.CursorShape.PointingHandCursor)
        self.thanh_am_luong.valueChanged.connect(self._on_doi_am_luong)

        self.nut_phat.clicked.connect(self.yeu_cau_phat_dung)
        self.nut_sau.clicked.connect(self.yeu_cau_bai_sau)
        self.nut_truoc.clicked.connect(self.yeu_cau_bai_truoc)
        self.nut_lap.clicked.connect(self.yeu_cau_lap)
        self.nut_ngau_nhien.toggled.connect(self.yeu_cau_ngau_nhien)

        cum_nut = QHBoxLayout()
        cum_nut.setContentsMargins(0, 0, 0, 0)
        cum_nut.setSpacing(10)
        cum_nut.addStretch(1)
        cum_nut.addWidget(self.nut_ngau_nhien)
        cum_nut.addSpacing(2)
        cum_nut.addWidget(self.nut_truoc)
        cum_nut.addWidget(self.nut_phat)
        cum_nut.addWidget(self.nut_sau)
        cum_nut.addSpacing(2)
        cum_nut.addWidget(self.nut_lap)
        cum_nut.addStretch(1)

        hang_tua = QHBoxLayout()
        hang_tua.setContentsMargins(0, 0, 0, 0)
        hang_tua.setSpacing(SO_DO["le_nho"])
        hang_tua.addWidget(self.nhan_vi_tri)
        hang_tua.addWidget(self.thanh_tua, 1)
        hang_tua.addWidget(self.nhan_tong)

        cot_giua = QVBoxLayout()
        cot_giua.setContentsMargins(0, 0, 0, 0)
        cot_giua.setSpacing(4)
        cot_giua.addLayout(cum_nut)
        cot_giua.addLayout(hang_tua)

        cum_phai = QHBoxLayout()
        cum_phai.setContentsMargins(0, 0, 0, 0)
        cum_phai.setSpacing(4)
        cum_phai.addStretch(1)
        cum_phai.addWidget(self.nut_hen_gio)
        cum_phai.addWidget(self.nhan_loa)
        cum_phai.addWidget(self.thanh_am_luong)

        hang = QHBoxLayout(self)
        hang.setContentsMargins(
            SO_DO["le_lon"], SO_DO["le_nho"], SO_DO["le_lon"], SO_DO["le_nho"]
        )
        hang.setSpacing(SO_DO["le"])
        hang.addWidget(self.anh_bia)
        hang.addLayout(cot_ten, 0)
        hang.addLayout(cot_giua, 4)
        hang.addLayout(cum_phai, 0)
        self.setFixedHeight(SO_DO["thanh_duoi_cao"])

    def _on_bam_hen_gio(self) -> None:
        # Khong de nut tu doi checked khi bam: trang thai that do HenGioTat quyet dinh.
        self.nut_hen_gio.setChecked(not self.nut_hen_gio.isChecked())
        self.yeu_cau_hen_gio.emit()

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
            self.nhan_loa.setToolTip("Bật tiếng")
        elif muc <= 45:
            # Giu text() la nhan_icon("loa") de tuong thich test, nhung ve 1 song am.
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

    def _cat_chu(self, nhan: QLabel, chu: str) -> None:
        """Cat bot chu cho vua cot ten.

        Khong cat thi mot ten bai dai se keo ca thanh duoi rong ra, va cua so
        khong thu hep duoc nua.
        """
        nhan.setText(
            nhan.fontMetrics().elidedText(
                chu, Qt.TextElideMode.ElideRight, RONG_COT_TEN
            )
        )
        nhan.setToolTip(chu)

    def dat_bai(self, track) -> None:
        cd = SO_DO["bia_lon"]
        if track is None:
            self.nhan_ten.setText("")
            self.nhan_ten.setToolTip("")
            self.nhan_nghe_si.setText("")
            self.nhan_nghe_si.setToolTip("")
            self.anh_bia.setPixmap(_bia_giu_cho(cd))
            return
        self._cat_chu(self.nhan_ten, track.title)
        self._cat_chu(self.nhan_nghe_si, track.artist)
        pm = self.cache.lay_bo_goc(track.cover_path, cd, cd, SO_DO["bo_goc_bia"])
        if pm is not None:
            self.anh_bia.setPixmap(pm)
        else:
            self.anh_bia.setPixmap(_bia_giu_cho(cd, track.title))

    def dat_trang_thai(self, trang_thai: str) -> None:
        self.nut_phat.dat_icon("pause" if trang_thai == "playing" else "play")

    def dat_vi_tri(self, ms: int) -> None:
        # Trong luc nguoi dung dang keo thi bo qua, neu khong con truot se bi
        # giat ve cho cu moi lan Playback bao vi tri.
        if self._dang_keo:
            return
        self.thanh_tua.setValue(int(ms))
        self.nhan_vi_tri.setText(_mm_ss(int(ms)))

    def dat_thoi_luong(self, ms: int) -> None:
        self.thanh_tua.setRange(0, int(ms))
        self.nhan_tong.setText(_mm_ss(int(ms)))

    def dat_am_luong(self, muc: int) -> None:
        # Chan tin hieu de khong thanh vong: dat gia tri -> bao doi -> dat lai.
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

        # Nut lap co checkable nen setChecked phat toggled - phai chan, neu
        # khong thi cap nhat giao dien se tro thanh mot lan bam gia.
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
