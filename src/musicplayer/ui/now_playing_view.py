"""Man hinh Dang phat toan cua so — kieu Apple Music Blur (ytm-rs).

- Nen mesh mo render san 1 lan khi doi bai tu anh bia (giam CPU, khong chay timer).
- Cot trai: anh bia vuong lon sac net (khong dan song sin gia) + ten/nghe si can trai.
- Cot phai: chuyen nhanh giua Loi bai hat co lon (khong giat chieu cao khi doi cau)
  va Hang doi Sap phat.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from musicplayer.lyrics import DongLoi, dong_hien_tai, phan_tich_lrc
from musicplayer.ui.covers import BoNhoDemAnhBia, mau_chu_dao
from musicplayer.ui.lyrics_service import DichVuLoiBaiHat
from musicplayer.ui.mini_overlay import _lam_mo_nen_anh_bia
from musicplayer.ui.motion import NutCoPhanHoi
from musicplayer.ui.theme import MAU, SO_DO
from musicplayer.ui.up_next_panel import BangHangDoiPhat
from musicplayer.ui.vector_icons import ve_icon_vector


def _do_sang_anh_bia(pm: QPixmap | None) -> float:
    """Uoc luong do sang trung binh [0..1] de can scrim cho chu trang de doc."""
    if pm is None or pm.isNull():
        return 0.2
    nho = pm.toImage().scaled(
        12, 12, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.FastTransformation
    )
    if nho.isNull():
        return 0.2
    tong = 0.0
    dem = 0
    for y in range(nho.height()):
        for x in range(nho.width()):
            c = nho.pixelColor(x, y)
            tong += (0.2126 * c.red() + 0.7152 * c.green() + 0.0722 * c.blue()) / 255.0
            dem += 1
    return (tong / dem) if dem else 0.2


class _KhungBiaLon(QWidget):
    """Anh bia vuong lon bo goc kem bong do mem va vien 1px hairline."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(150, 150)
        self.setMaximumSize(380, 380)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._bia: QPixmap | None = None
        self._chu_dau = "♪"
        self._mau_nhan: QColor | None = None

    def sizeHint(self) -> QSize:
        return QSize(340, 340)

    def minimumSizeHint(self) -> QSize:
        return QSize(150, 150)

    def dat_du_lieu(
        self, bia: QPixmap | None, chu_dau: str, mau_nhan: QColor | None
    ) -> None:
        self._bia = bia
        self._chu_dau = (chu_dau or "♪")[:1].upper()
        self._mau_nhan = mau_nhan
        self.update()

    def dat_dang_phat(self, dang_phat: bool) -> None:
        # Khong chay timer hay ve song gia de len anh bia.
        pass

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        canh = float(max(120, min(self.width(), self.height()) - 16))
        x0 = 0.0
        y0 = max(0.0, (self.height() - canh) / 2.0 - 2.0)
        khung = QRectF(x0, y0, canh, canh)
        bo = 14.0

        # Anh hat nhe phia sau anh bia giup noi bat tren nen Apple Music Blur.
        if self._mau_nhan is not None and self._mau_nhan.isValid():
            tam = khung.center()
            hat = QRadialGradient(tam, canh * 0.72)
            c_hat = QColor(self._mau_nhan)
            c_hat.setAlpha(72)
            hat.setColorAt(0.0, c_hat)
            hat.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.setPen(Qt.PenStyle.NoPen)
            p.fillRect(self.rect(), hat)

        for lech, alpha in ((12.0, 56), (5.0, 82)):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(0, 0, 0, alpha))
            p.drawRoundedRect(khung.adjusted(3.0, lech, -3.0, lech), bo, bo)

        duong = QPainterPath()
        duong.addRoundedRect(khung, bo, bo)
        p.save()
        p.setClipPath(duong)
        if self._bia is not None and not self._bia.isNull():
            p.drawPixmap(khung.toRect(), self._bia)
        else:
            g = QLinearGradient(khung.topLeft(), khung.bottomRight())
            g.setColorAt(0.0, QColor(MAU["nen_chon"]))
            g.setColorAt(1.0, QColor(MAU["nen_phu"]))
            p.fillRect(khung, g)
            f = QFont("Segoe UI")
            f.setPixelSize(72)
            f.setWeight(QFont.Weight.DemiBold)
            p.setFont(f)
            p.setPen(self._mau_nhan or QColor(MAU["nhan_sang"]))
            p.drawText(khung, Qt.AlignmentFlag.AlignCenter, self._chu_dau)
        p.restore()

        p.setPen(QPen(QColor(255, 255, 255, 42), 1.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(khung.adjusted(0.5, 0.5, -0.5, -0.5), bo, bo)
        p.end()


class _NutYeuThichLon(NutCoPhanHoi):
    def __init__(self, parent=None):
        super().__init__("", parent)
        self.setObjectName("nut_loc_nho")
        self.setCheckable(True)
        self.setFixedSize(124, 34)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setAccessibleName("Yêu thích bài đang phát")

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        dang_tim = self.isChecked()
        mau = QColor(MAU["nhan_sang"] if dang_tim else "#e6e4ec")
        ve_icon_vector(
            p,
            "tim_day" if dang_tim else "tim",
            QRectF(12.0, 0.0, 18.0, float(self.height())),
            mau,
            co=13.5,
        )
        f = QFont("Segoe UI")
        f.setPixelSize(12)
        f.setWeight(QFont.Weight.DemiBold if dang_tim else QFont.Weight.Normal)
        p.setFont(f)
        p.setPen(mau)
        p.drawText(
            QRectF(34.0, 0.0, self.width() - 40.0, float(self.height())),
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
            "Đã thích" if dang_tim else "Yêu thích",
        )
        p.end()


class ManHinhDangPhat(QWidget):
    """Man hinh Now Playing toan cua so — Apple Music Blur."""

    yeu_cau_dong = Signal()
    yeu_cau_tua = Signal(int)
    yeu_cau_doi_yeu_thich = Signal(int, bool)
    yeu_cau_doi_tab = Signal(str)

    def __init__(
        self,
        cache: BoNhoDemAnhBia,
        dich_vu: DichVuLoiBaiHat | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self.cache = cache
        self._dich_vu = dich_vu if dich_vu is not None else DichVuLoiBaiHat(self)
        self._dich_vu.trang_thai_doi.connect(self._on_dich_vu_cap_nhat)

        self._track = None
        self._duong_dan_nhac: Path | None = None
        self._dong_loi: list[DongLoi] = []
        self._chi_so_dang_hat = -1
        self._mau_nhan_dong: QColor | None = None
        self._do_sang_bia = 0.25
        self._nen_mo: QPixmap | None = None
        self._khoa_nen_mo: tuple[str, int, int] | None = None
        self._nen_doc_lap = True
        self._tab_hien_tai = "sap_phat"

        # 1. Hang tieu de tren cung (luon giu chu trang de doc tren nen Apple Music Blur)
        self.nut_thu_gon = NutCoPhanHoi("↓ Thu gọn")
        self.nut_thu_gon.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_thu_gon.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.nut_thu_gon.setAccessibleName("Thu gọn màn hình Đang phát")
        self.nut_thu_gon.setStyleSheet(
            "background: rgba(255,255,255,0.10); border: 1px solid rgba(255,255,255,0.16); "
            "color: #f4f4f8; padding: 5px 12px; border-radius: 14px;"
        )
        self.nut_thu_gon.clicked.connect(self.yeu_cau_dong)

        self.nut_tab_loi = NutCoPhanHoi("Lời")
        self.nut_tab_sap_phat = NutCoPhanHoi("Sắp phát")
        for idx, (nut, ten_tn) in enumerate(
            (
                (self.nut_tab_loi, "Xem lời bài hát"),
                (self.nut_tab_sap_phat, "Xem danh sách sắp phát"),
            )
        ):
            nut.setCheckable(True)
            nut.setChecked(idx == 1)
            nut.setCursor(Qt.CursorShape.PointingHandCursor)
            nut.setFocusPolicy(Qt.FocusPolicy.TabFocus)
            nut.setAccessibleName(ten_tn)
            nut.setStyleSheet(
                "QPushButton { background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.14); "
                "color: rgba(255,255,255,0.78); padding: 5px 14px; border-radius: 14px; }"
                "QPushButton:checked { background: rgba(255,255,255,0.22); color: #ffffff; font-weight: 600; }"
            )
        self.nut_tab_loi.clicked.connect(lambda: self.chuyen_tab("loi"))
        self.nut_tab_sap_phat.clicked.connect(lambda: self.chuyen_tab("sap_phat"))

        self.nut_tai_lai = NutCoPhanHoi("Tải lại lời")
        self.nut_tai_lai.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_tai_lai.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.nut_tai_lai.setAccessibleName("Tải lại lời bài hát")
        self.nut_tai_lai.setStyleSheet(
            "background: rgba(255,255,255,0.10); border: 1px solid rgba(255,255,255,0.16); "
            "color: #f4f4f8; padding: 5px 12px; border-radius: 14px;"
        )
        self.nut_tai_lai.setVisible(False)
        self.nut_tai_lai.clicked.connect(self._on_tai_lai)

        self._thanh_tren_np = QWidget()
        self._thanh_tren_np.setObjectName("hop_trong")
        hang_tren = QHBoxLayout(self._thanh_tren_np)
        hang_tren.setContentsMargins(0, 0, 0, 0)
        hang_tren.setSpacing(8)
        hang_tren.addWidget(self.nut_thu_gon)
        hang_tren.addStretch(1)
        hang_tren.addWidget(self.nut_tab_sap_phat)
        hang_tren.addWidget(self.nut_tab_loi)
        hang_tren.addWidget(self.nut_tai_lai)

        # 2. Cot trai (45%): Anh bia lon + ten bai + nghe si can trai thang mep anh bia
        self.khung_bia = _KhungBiaLon()

        self.nhan_ten = QLabel("Chưa chọn bài hát")
        f_ten = QFont("Segoe UI")
        f_ten.setPixelSize(26)
        f_ten.setWeight(QFont.Weight.Bold)
        self.nhan_ten.setFont(f_ten)
        self.nhan_ten.setStyleSheet(
            "color: #ffffff; font-size: 26px; font-weight: 700; background: transparent;"
        )
        self.nhan_ten.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.nhan_ten.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        self.nhan_ten.setWordWrap(True)

        self.nhan_nghe_si = QLabel("")
        f_ns = QFont("Segoe UI")
        f_ns.setPixelSize(16)
        self.nhan_nghe_si.setFont(f_ns)
        self.nhan_nghe_si.setStyleSheet(
            "color: rgba(255,255,255,0.82); font-size: 16px; background: transparent;"
        )
        self.nhan_nghe_si.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.nhan_nghe_si.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        self.nhan_nghe_si.setWordWrap(True)

        self.nhan_phu = QLabel("")
        self.nhan_phu.setStyleSheet(
            "color: rgba(255,255,255,0.58); font-size: 12px; background: transparent;"
        )
        self.nhan_phu.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.nhan_phu.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )

        self.nut_yeu_thich = _NutYeuThichLon()
        self.nut_yeu_thich.setStyleSheet(
            "QPushButton { background: rgba(255,255,255,0.10); border: 1px solid rgba(255,255,255,0.16); border-radius: 16px; }"
            "QPushButton:checked { background: rgba(255,255,255,0.20); }"
        )
        self.nut_yeu_thich.clicked.connect(self._on_bam_yeu_thich)

        cot_trai_noi = QVBoxLayout()
        cot_trai_noi.setContentsMargins(0, 0, 0, 0)
        cot_trai_noi.setSpacing(6)
        cot_trai_noi.addStretch(1)
        cot_trai_noi.addWidget(self.khung_bia, 3)
        cot_trai_noi.addSpacing(12)
        cot_trai_noi.addWidget(self.nhan_ten)
        cot_trai_noi.addWidget(self.nhan_nghe_si)
        cot_trai_noi.addWidget(self.nhan_phu)
        cot_trai_noi.addSpacing(8)
        cot_trai_noi.addWidget(self.nut_yeu_thich, 0, Qt.AlignmentFlag.AlignLeft)
        cot_trai_noi.addStretch(1)

        khung_trai = QWidget()
        khung_trai.setObjectName("hop_trong")
        khung_trai.setMaximumWidth(380)
        khung_trai.setLayout(cot_trai_noi)

        cot_trai = QHBoxLayout()
        cot_trai.setContentsMargins(16, 0, 8, 0)
        cot_trai.addStretch(1)
        cot_trai.addWidget(khung_trai, 10)
        cot_trai.addStretch(1)

        # 3. Cot phai (55%): Tab Loi Karaoke co lon <-> Tab Sap phat
        self.nhan_trang_thai_loi = QLabel("Chưa có bài đang phát")
        self.nhan_trang_thai_loi.setStyleSheet(
            "color: rgba(255,255,255,0.62); font-size: 12px; background: transparent;"
        )
        self.nhan_trang_thai_loi.setWordWrap(True)
        self.nhan_trang_thai_loi.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )

        self.danh_sach_loi = QListWidget()
        self.danh_sach_loi.setObjectName("danh_sach_phu")
        self.danh_sach_loi.setWordWrap(True)
        self.danh_sach_loi.setSpacing(10)
        self.danh_sach_loi.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.danh_sach_loi.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        self.danh_sach_loi.setAccessibleName("Lời bài hát đồng bộ")
        self.danh_sach_loi.setStyleSheet(
            "QListWidget { background: transparent; border: none; }"
            "QListWidget::item { padding: 8px 10px; border-radius: 10px; }"
            "QListWidget::item:hover { background: rgba(255,255,255,0.08); }"
        )
        self.danh_sach_loi.itemClicked.connect(self._on_bam_dong)

        trang_loi = QWidget()
        trang_loi.setStyleSheet("background: transparent;")
        cot_loi = QVBoxLayout(trang_loi)
        cot_loi.setContentsMargins(0, 0, 0, 0)
        cot_loi.setSpacing(SO_DO["le_nho"])
        cot_loi.addWidget(self.nhan_trang_thai_loi)
        cot_loi.addWidget(self.danh_sach_loi, 1)

        self.bang_sap_phat = BangHangDoiPhat(cache=cache, nen_trong_suot=True)

        self.chong_phai = QStackedWidget()
        self.chong_phai.setStyleSheet("background: transparent;")
        self.chong_phai.addWidget(trang_loi)
        self.chong_phai.addWidget(self.bang_sap_phat)
        self.chong_phai.setCurrentWidget(self.bang_sap_phat)

        noi_dung = QHBoxLayout()
        noi_dung.setContentsMargins(0, 0, 0, 0)
        noi_dung.setSpacing(36)
        noi_dung.addLayout(cot_trai, 45)
        noi_dung.addWidget(self.chong_phai, 55)

        goc = QVBoxLayout(self)
        goc.setContentsMargins(24, 8, 24, 16)
        goc.setSpacing(10)
        goc.addWidget(self._thanh_tren_np)
        goc.addLayout(noi_dung, 1)

    def dat_an_thanh_tren(self, an: bool) -> None:
        self._thanh_tren_np.setVisible(not bool(an))

    def dat_nen_doc_lap(self, bat: bool) -> None:
        self._nen_doc_lap = bool(bat)
        self.update()

    def tab_hien_tai(self) -> str:
        return self._tab_hien_tai

    def chuyen_tab(self, ten: str) -> None:
        la_loi = ten != "sap_phat"
        moi = "loi" if la_loi else "sap_phat"
        self._tab_hien_tai = moi
        self.chong_phai.setCurrentIndex(0 if la_loi else 1)
        self.nut_tab_loi.setChecked(la_loi)
        self.nut_tab_sap_phat.setChecked(not la_loi)
        self.nut_tai_lai.setVisible(la_loi)
        self.yeu_cau_doi_tab.emit(moi)

    def _on_tai_lai(self) -> None:
        if self._track is not None:
            self.dat_bai(
                self._track, self._duong_dan_nhac, ep_tai_lai=True, tu_dong_tai_mang=True
            )

    def _on_bam_yeu_thich(self) -> None:
        if self._track is None:
            self.nut_yeu_thich.setChecked(False)
            return
        self.yeu_cau_doi_yeu_thich.emit(self._track.id, self.nut_yeu_thich.isChecked())

    def _on_bam_dong(self, item: QListWidgetItem) -> None:
        ms = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(ms, int) and ms >= 0:
            self.yeu_cau_tua.emit(ms)

    def dat_dang_phat(self, dang_phat: bool) -> None:
        self.khung_bia.dat_dang_phat(dang_phat)

    def _dam_bao_nen_mo(self) -> QPixmap | None:
        if self._track is None or not self._track.cover_path:
            return None
        w = max(320, self.width())
        h = max(240, self.height())
        khoa = (str(self._track.cover_path), w, h)
        if self._khoa_nen_mo == khoa and self._nen_mo is not None:
            return self._nen_mo
        pm_lon = self.cache.lay(self._track.cover_path, 256)
        if pm_lon is None or pm_lon.isNull():
            self._nen_mo = None
            self._khoa_nen_mo = khoa
            return None
        self._nen_mo = _lam_mo_nen_anh_bia(pm_lon, w, h)
        self._khoa_nen_mo = khoa
        return self._nen_mo

    def paintEvent(self, event) -> None:
        if not self._nen_doc_lap:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        w = float(self.width())
        h = float(self.height())
        nen_mo = self._dam_bao_nen_mo()
        if nen_mo is not None and not nen_mo.isNull():
            p.drawPixmap(0, 0, nen_mo)
        else:
            g = QLinearGradient(0, 0, w, h)
            g.setColorAt(0.0, QColor(24, 21, 32))
            g.setColorAt(0.55, QColor(16, 14, 22))
            g.setColorAt(1.0, QColor(10, 9, 14))
            p.fillRect(self.rect(), g)

        # Tu dong dieu chinh scrim theo do sang anh bia de chu trang dat tuong phan cao.
        alpha_tren = int(round(120 + 75 * self._do_sang_bia))
        alpha_duoi = int(round(175 + 55 * self._do_sang_bia))
        scrim = QLinearGradient(0, 0, 0, h)
        scrim.setColorAt(0.0, QColor(8, 8, 12, min(230, alpha_tren)))
        scrim.setColorAt(0.55, QColor(8, 8, 12, min(235, (alpha_tren + alpha_duoi) // 2)))
        scrim.setColorAt(1.0, QColor(8, 8, 12, min(242, alpha_duoi)))
        p.fillRect(self.rect(), scrim)

        glow = QRadialGradient(w * 0.25, h * 0.45, max(220.0, w * 0.42))
        mau_glow = QColor(self._mau_nhan_dong or QColor(MAU["nhan"]))
        mau_glow.setAlpha(55)
        glow.setColorAt(0.0, mau_glow)
        glow.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.fillRect(self.rect(), glow)
        p.end()

    def _font_loi(self, dam: bool = False) -> QFont:
        # Giu co chu dong nhat 22px de khong giat chieu cao khi doi cau hat.
        f = QFont("Segoe UI")
        f.setPixelSize(22)
        f.setWeight(QFont.Weight.Bold if dam else QFont.Weight.Medium)
        return f

    def _hien_loi(self, van_ban: str | None, ghi_chu: str = "") -> None:
        self.danh_sach_loi.clear()
        self._dong_loi = []
        self._chi_so_dang_hat = -1
        if not van_ban:
            self.nhan_trang_thai_loi.setText(
                ghi_chu or "Chưa có lời cho bài hát này."
            )
            return

        dong_lrc = phan_tich_lrc(van_ban)
        f_thuong = self._font_loi(dam=False)
        if dong_lrc:
            self._dong_loi = dong_lrc
            self.nhan_trang_thai_loi.setText(
                ghi_chu or "Lời đồng bộ · Bấm vào câu hát để tua tới"
            )
            for d in dong_lrc:
                muc = QListWidgetItem(d.noi_dung or "♪")
                muc.setData(Qt.ItemDataRole.UserRole, d.thoi_gian_ms)
                muc.setFont(f_thuong)
                muc.setForeground(QColor(255, 255, 255, 138))
                self.danh_sach_loi.addItem(muc)
            return

        self.nhan_trang_thai_loi.setText(ghi_chu or "Lời bài hát")
        for dong in van_ban.splitlines():
            muc = QListWidgetItem(dong.strip() or " ")
            muc.setData(Qt.ItemDataRole.UserRole, -1)
            muc.setFont(f_thuong)
            muc.setForeground(QColor(255, 255, 255, 235))
            self.danh_sach_loi.addItem(muc)

    def _on_dich_vu_cap_nhat(
        self, track_id: int, van_ban, dong_bo: bool, trang_thai: str, ghi_chu: str
    ) -> None:
        hien_tai = -1 if self._track is None else int(self._track.id)
        if track_id != hien_tai:
            return
        if trang_thai == "co_loi":
            self._hien_loi(van_ban, ghi_chu)
        else:
            self._hien_loi(None, ghi_chu)

    def dat_bai(
        self,
        track,
        duong_dan_nhac: Path | None,
        ep_tai_lai: bool = False,
        tu_dong_tai_mang: bool = True,
    ) -> None:
        self._track = track
        self._duong_dan_nhac = duong_dan_nhac
        self._nen_mo = None
        self._khoa_nen_mo = None

        if track is None:
            self._mau_nhan_dong = None
            self._do_sang_bia = 0.25
            self.khung_bia.dat_du_lieu(None, "♪", None)
            self.nhan_ten.setText("Chưa chọn bài hát")
            self.nhan_nghe_si.setText("")
            self.nhan_phu.setText("")
            self.nut_yeu_thich.setChecked(False)
            self.nut_yeu_thich.setEnabled(False)
            self._hien_loi(None, "Chọn một bài hát để xem lời")
            self.update()
            return

        bia = self.cache.lay(track.cover_path, 512)
        self._mau_nhan_dong = mau_chu_dao(bia)
        self._do_sang_bia = _do_sang_anh_bia(bia)
        self.khung_bia.dat_du_lieu(bia, track.title, self._mau_nhan_dong)
        self.nhan_ten.setText(track.title)
        self.nhan_nghe_si.setText(track.artist)
        phut, giay = divmod(max(0, int(track.duration_sec)), 60)
        luot = getattr(track, "play_count", 0)
        self.nhan_phu.setText(f"{phut}:{giay:02d} · {luot} lượt nghe")
        self.nut_yeu_thich.setEnabled(True)
        self.nut_yeu_thich.blockSignals(True)
        self.nut_yeu_thich.setChecked(bool(getattr(track, "is_favorite", False)))
        self.nut_yeu_thich.blockSignals(False)
        self.nut_yeu_thich.update()
        self.update()

        self._dich_vu.tai_loi(
            track,
            duong_dan_nhac,
            ep_tai_lai=ep_tai_lai,
            tu_dong_tai_mang=tu_dong_tai_mang,
        )

    def cap_nhat_vi_tri(self, vi_tri_ms: int) -> None:
        if not self._dong_loi:
            return
        moi = dong_hien_tai(self._dong_loi, vi_tri_ms)
        if moi == self._chi_so_dang_hat:
            return

        cu = self._chi_so_dang_hat
        self._chi_so_dang_hat = moi

        f_thuong = self._font_loi(dam=False)
        if 0 <= cu < self.danh_sach_loi.count():
            item_cu = self.danh_sach_loi.item(cu)
            item_cu.setFont(f_thuong)
            alpha_cu = 95 if cu < moi else 138
            item_cu.setForeground(QColor(255, 255, 255, alpha_cu))

        if 0 <= moi < self.danh_sach_loi.count():
            item_moi = self.danh_sach_loi.item(moi)
            item_moi.setFont(self._font_loi(dam=True))
            item_moi.setForeground(QColor(255, 255, 255, 255))
            self.danh_sach_loi.scrollToItem(
                item_moi, QListWidget.ScrollHint.PositionAtCenter
            )
