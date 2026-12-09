"""Cua so chinh cua Mousike theo thiet ke ytm-rs (TopBar, Sidebar thu gon, Nghe nhanh, Dock day, Toast/Undo)."""

from __future__ import annotations

import random
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import QEvent, QRectF, QSize, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QFont, QPainter
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from musicplayer.config import ghi_khoa, load_config, save_config
from musicplayer.library import Library
from musicplayer.local_import import DUOI_NHAP, nhap_nhac_cuc_bo
from musicplayer.metadata import strip_accents
from musicplayer.playback import Playback
from musicplayer.queue import RepeatMode
from musicplayer.ui.ambient_canvas import NenDongToanCuaSo
from musicplayer.ui.covers import BoNhoDemAnhBia, bo_goc_pixmap, mau_chu_dao
from musicplayer.ui.download_panel import DownloadPanel
from musicplayer.ui.empty_state import TrangThaiRong
from musicplayer.ui.geometry import khoi_phuc_hinh_hoc, luu_hinh_hoc
from musicplayer.ui.logo import icon_app
from musicplayer.ui.lyrics_panel import BangLoiBaiHat
from musicplayer.ui.lyrics_service import DichVuLoiBaiHat
from musicplayer.ui.motion import BoCucChayDong, NutCoPhanHoi
from musicplayer.ui.now_playing_view import ManHinhDangPhat
from musicplayer.ui.player_bar import PlayerBar
from musicplayer.ui.search_page import SearchPage
from musicplayer.ui.settings_page import SettingsPage
from musicplayer.ui.sidebar import Sidebar
from musicplayer.ui.sleep_timer import HenGioTat
from musicplayer.ui.stats_dialog import HopThongKe
from musicplayer.ui.style import sinh_qss
from musicplayer.ui.theme import (
    MAU,
    SO_DO,
    anh_xa_cau_hinh_mau,
    anh_xa_kieu_nen,
    ap_dung_theme,
    la_nen_sang,
)
from musicplayer.ui.titlebar import ThanhTren
from musicplayer.ui.toast import ThanhThongBao
from musicplayer.ui.track_list import TrackListView
from musicplayer.ui.up_next_panel import BangHangDoiPhat
from musicplayer.ui.vector_icons import ve_icon_vector
from musicplayer.ui.win_chrome import (
    ap_dung_nen_kinh_win11,
    ap_dung_thanh_tieu_de_toi,
    bat_aero_snap_win32,
    cai_dat_khung_frameless,
    xu_ly_native_event_frameless,
)
from musicplayer.url_parse import (
    url_danh_sach_tu_text,
    url_nguon_ngoai_tu_text,
    video_id_tu_url,
)

VONG_LAP = [RepeatMode.OFF, RepeatMode.ALL, RepeatMode.ONE]

TIEU_DE_MUC = {
    "tat_ca": "Tất cả bài hát",
    "gan_day": "Nghe gần đây",
    "dang_tai": "Đang tải",
    "tim": "Thêm nhạc từ YouTube",
    "cai_dat": "Cài đặt",
}

SAP_XEP_TUY_CHON = (
    ("mac_dinh", "Mới thêm"),
    ("ngau_nhien", "Ngẫu nhiên"),
    ("ten", "Tên A–Z"),
    ("nghe_si", "Nghệ sĩ"),
    ("thoi_luong", "Thời lượng"),
)

SMART_PLAYLIST_NHAN = {
    "nghe_nhieu": "Nghe nhiều nhất",
    "moi_them": "Mới thêm (30 ngày)",
    "chua_nghe": "Chưa từng nghe",
}


def _dinh_dang_tong_thoi_luong(tong_giay: int) -> str:
    tong_phut = max(0, int(tong_giay)) // 60
    gio, phut = divmod(tong_phut, 60)
    if gio:
        return f"{gio} giờ {phut} phút"
    return f"{phut} phút"


class _NhanTieuDeCoGian(QLabel):
    """Nhan tieu de giu full sizeHint khi rong rai nhung khong ep minimumWidth."""

    def minimumSizeHint(self) -> QSize:
        s = super().minimumSizeHint()
        return QSize(min(72, s.width()), s.height())


class _HopComboCoGian(QComboBox):
    """QComboBox giu full sizeHint cho item dai nhat nhung cho phep cua so thu hep <= 683px."""

    def minimumSizeHint(self) -> QSize:
        s = super().minimumSizeHint()
        return QSize(min(84, s.width()), s.height())


class _KhungPhu(QWidget):
    """Ngan keo ben phai voi tab Sap phat | Loi va nut dong."""

    yeu_cau_chon_tab = Signal(str)
    yeu_cau_dong = Signal()

    def __init__(self, bang_hang_doi, bang_loi, parent=None):
        super().__init__(parent)
        self.setObjectName("khung_phu")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedWidth(290)

        self.nut_tab_hang = NutCoPhanHoi("Sắp phát")
        self.nut_tab_hang.setObjectName("nut_loc_nho")
        self.nut_tab_hang.setCheckable(True)
        self.nut_tab_hang.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_tab_hang.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.nut_tab_hang.setAccessibleName("Mở danh sách sắp phát")
        self.nut_tab_hang.clicked.connect(lambda: self.yeu_cau_chon_tab.emit("hang_doi"))

        self.nut_tab_loi = NutCoPhanHoi("Lời")
        self.nut_tab_loi.setObjectName("nut_loc_nho")
        self.nut_tab_loi.setCheckable(True)
        self.nut_tab_loi.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_tab_loi.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.nut_tab_loi.setAccessibleName("Mở lời bài hát")
        self.nut_tab_loi.clicked.connect(lambda: self.yeu_cau_chon_tab.emit("loi"))

        self.nut_dong = NutCoPhanHoi("✕")
        self.nut_dong.setObjectName("nut_phang")
        self.nut_dong.setFixedSize(26, 26)
        self.nut_dong.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_dong.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.nut_dong.setToolTip("Đóng ngăn kéo")
        self.nut_dong.setAccessibleName("Đóng ngăn kéo phải")
        self.nut_dong.clicked.connect(self.yeu_cau_dong)

        hang_tab = QHBoxLayout()
        hang_tab.setContentsMargins(SO_DO["le"], SO_DO["le_nho"], SO_DO["le_nho"], 0)
        hang_tab.setSpacing(6)
        hang_tab.addWidget(self.nut_tab_hang)
        hang_tab.addWidget(self.nut_tab_loi)
        hang_tab.addStretch(1)
        hang_tab.addWidget(self.nut_dong)

        self.chong = QStackedWidget()
        self.chong.addWidget(bang_hang_doi)
        self.chong.addWidget(bang_loi)
        self._bang_hang_doi = bang_hang_doi
        self._bang_loi = bang_loi

        cot = QVBoxLayout(self)
        cot.setContentsMargins(0, 0, 0, 0)
        cot.setSpacing(0)
        cot.addLayout(hang_tab)
        cot.addWidget(self.chong, 1)

    def currentWidget(self):
        return self.chong.currentWidget()

    def setCurrentWidget(self, w) -> None:
        self.chong.setCurrentWidget(w)
        for nut, muc_tieu in (
            (self.nut_tab_hang, self._bang_hang_doi),
            (self.nut_tab_loi, self._bang_loi),
        ):
            nut.blockSignals(True)
            nut.setChecked(w is muc_tieu)
            nut.blockSignals(False)


class _NutCheDoXem(NutCoPhanHoi):
    """Nut chuyen che do Danh sach <-> Luoi anh bia voi icon vector sac net."""

    def __init__(self, parent=None):
        super().__init__("", parent)
        self.setObjectName("nut_loc_nho")
        self.setCheckable(True)
        self.setFixedSize(30, 30)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self._cap_nhat_goi_y()
        self.toggled.connect(lambda _: self._cap_nhat_goi_y())

    def _cap_nhat_goi_y(self) -> None:
        loi = (
            "Chuyển sang chế độ danh sách"
            if self.isChecked()
            else "Chuyển sang lưới ảnh bìa"
        )
        self.setToolTip(loi)
        self.setAccessibleName(loi)
        self.update()

    def sizeHint(self) -> QSize:
        return QSize(30, 30)

    def minimumSizeHint(self) -> QSize:
        return QSize(30, 30)

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        from PySide6.QtCore import QRectF
        from PySide6.QtGui import QPainter

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        mau = QColor(MAU["nhan_sang"] if self.isChecked() else MAU["chu_vua"])
        ten_icon = "danh_sach" if self.isChecked() else "luoi"
        ve_icon_vector(p, ten_icon, QRectF(self.rect()), mau, co=14.0)
        p.end()


class _TheNgheNhanh(NutCoPhanHoi):
    """Mot o bai hat trong khoi Nghe nhanh (Quick Picks) kieu ytm-rs."""

    yeu_cau_phat_id = Signal(int)

    def __init__(self, cache: BoNhoDemAnhBia, parent=None):
        super().__init__("", ti_le_nhan=0.98, parent=parent)
        self.cache = cache
        self._track_id: int | None = None
        self._ten_goc = ""
        self._phu_goc = ""
        self._cover_path: str | None = None
        self._da_co_bia = False
        self.setObjectName("the_nghe_nhanh")
        self.setFixedHeight(58)
        self.setMinimumWidth(0)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)

        self.nhan_bia = QLabel("♪")
        self.nhan_bia.setFixedSize(46, 46)
        self.nhan_bia.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.nhan_bia.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.nhan_bia.setStyleSheet("background: transparent;")

        self.nhan_ten = QLabel("")
        self.nhan_ten.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        self.nhan_ten.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        f_ten = self.nhan_ten.font()
        f_ten.setPixelSize(13)
        f_ten.setWeight(QFont.Weight.DemiBold) if hasattr(f_ten, "setWeight") else f_ten.setBold(True)
        self.nhan_ten.setFont(f_ten)

        self.nhan_nghe_si = QLabel("")
        self.nhan_nghe_si.setObjectName("chu_vua")
        self.nhan_nghe_si.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        self.nhan_nghe_si.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        f_ns = self.nhan_nghe_si.font()
        f_ns.setPixelSize(12)
        self.nhan_nghe_si.setFont(f_ns)

        self.nhan_thoi_luong = QLabel("")
        self.nhan_thoi_luong.setObjectName("chu_mo")
        self.nhan_thoi_luong.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        cot_chu = QVBoxLayout()
        cot_chu.setContentsMargins(0, 0, 0, 0)
        cot_chu.setSpacing(2)
        cot_chu.addStretch(1)
        cot_chu.addWidget(self.nhan_ten)
        cot_chu.addWidget(self.nhan_nghe_si)
        cot_chu.addStretch(1)

        hang = QHBoxLayout(self)
        hang.setContentsMargins(8, 6, 12, 6)
        hang.setSpacing(10)
        hang.addWidget(self.nhan_bia)
        hang.addLayout(cot_chu, 1)
        hang.addWidget(self.nhan_thoi_luong)

        self.clicked.connect(self._on_bam)

    def _on_bam(self) -> None:
        if self._track_id is not None:
            self.yeu_cau_phat_id.emit(self._track_id)

    def dat_track(self, track) -> None:
        self._track_id = int(track.id)
        self._ten_goc = track.title
        self._phu_goc = track.artist
        self._cover_path = track.cover_path
        self._da_co_bia = False
        phut, giay = divmod(max(0, int(track.duration_sec)), 60)
        self.nhan_thoi_luong.setText(f"{phut}:{giay:02d}")
        self.setToolTip(f"{track.title} — {track.artist}")
        self.setAccessibleName(f"Nghe nhanh: {track.title} — {track.artist}")

        pm = self.cache.lay_bat_dong_bo(track.cover_path, 46) if track.cover_path else None
        if pm is not None and not pm.isNull():
            self.nhan_bia.setPixmap(bo_goc_pixmap(pm, 46, 46, 6))
            self._da_co_bia = True
        else:
            self.nhan_bia.setPixmap(self._tao_bia_placeholder(track.title))
        self._cap_nhat_elide()

    def thu_cap_nhat_bia(self) -> None:
        if self._da_co_bia or not self._cover_path:
            return
        pm = self.cache.lay_bat_dong_bo(self._cover_path, 46)
        if pm is not None and not pm.isNull():
            self.nhan_bia.setPixmap(bo_goc_pixmap(pm, 46, 46, 6))
            self._da_co_bia = True

    def _tao_bia_placeholder(self, title: str):
        from PySide6.QtGui import QBrush, QPainterPath, QPixmap

        pm = QPixmap(46, 46)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, 46, 46), 6, 6)
        p.fillPath(path, QBrush(QColor(MAU["nen_chon"])))
        p.setPen(QColor(MAU["chu_mo"]))
        p.drawText(pm.rect(), Qt.AlignmentFlag.AlignCenter, (title or "♪")[:1].upper())
        p.end()
        return pm

    def _cap_nhat_elide(self) -> None:
        rong = max(60, self.nhan_ten.width() if self.nhan_ten.width() > 20 else 140)
        self.nhan_ten.setText(
            self.nhan_ten.fontMetrics().elidedText(
                self._ten_goc, Qt.TextElideMode.ElideRight, rong
            )
        )
        self.nhan_nghe_si.setText(
            self.nhan_nghe_si.fontMetrics().elidedText(
                self._phu_goc, Qt.TextElideMode.ElideRight, rong
            )
        )

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self._ten_goc:
            self._cap_nhat_elide()


class _KhungNgheNhanh(QWidget):
    """Khoi Nghe nhanh (toi da 8 bai, 2-4 cot tuy be rong) khong doi chieu rong toi thieu."""

    yeu_cau_phat_id = Signal(int)

    def __init__(self, cache: BoNhoDemAnhBia, parent=None):
        super().__init__(parent)
        self.setObjectName("hop_trong")
        self._chu_ky_cu: tuple[int, ...] = ()
        self._so_hien = 0
        self._cao_card = 58
        self._khoang_ngang = 10
        self._khoang_doc = 8

        self._tieu_de = QLabel("Nghe nhanh", self)
        self._tieu_de.setObjectName("tieu_de_nhom_cai_dat")

        self._cac_the: list[_TheNgheNhanh] = []
        for _ in range(8):
            the = _TheNgheNhanh(cache, self)
            the.yeu_cau_phat_id.connect(self.yeu_cau_phat_id)
            the.setVisible(False)
            self._cac_the.append(the)
        cache.da_nap.connect(self._on_bia_da_nap)
        self.setMinimumWidth(0)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def minimumSizeHint(self) -> QSize:
        return QSize(180, self._tinh_chieu_cao(3))

    def sizeHint(self) -> QSize:
        w = max(400, self.width())
        return QSize(w, self._tinh_chieu_cao(self._tinh_so_cot(w)))

    def _tinh_so_cot(self, w: int) -> int:
        if w >= 860:
            return 4
        if w >= 560:
            return 3
        return 2

    def _tinh_chieu_cao(self, so_cot: int) -> int:
        so = max(1, min(self._so_hien, so_cot * 2))
        so_hang = (so + so_cot - 1) // so_cot
        h_td = max(20, self._tieu_de.sizeHint().height())
        return h_td + 8 + so_hang * self._cao_card + max(0, so_hang - 1) * self._khoang_doc + 4

    def _bo_tri_luoi(self) -> None:
        w = max(200, self.width())
        so_cot = self._tinh_so_cot(w)
        so_hien = min(self._so_hien, so_cot * 2)
        h_td = max(20, self._tieu_de.sizeHint().height())
        self._tieu_de.setGeometry(0, 2, w, h_td)

        rong_card = max(100, (w - (so_cot - 1) * self._khoang_ngang) // so_cot)
        y_dau = h_td + 10
        for idx, the in enumerate(self._cac_the):
            if idx < so_hien:
                hang = idx // so_cot
                cot = idx % so_cot
                x = cot * (rong_card + self._khoang_ngang)
                y = y_dau + hang * (self._cao_card + self._khoang_doc)
                # Cot cuoi an phan du pixel chia khong het de mep phai thang hang tuyet doi.
                rw = (w - x) if cot == so_cot - 1 else rong_card
                the.setGeometry(x, y, max(80, rw), self._cao_card)
                the.setVisible(True)
            else:
                the.setVisible(False)
        self.setFixedHeight(self._tinh_chieu_cao(so_cot))

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._bo_tri_luoi()

    def cap_nhat(self, tracks: list) -> bool:
        """Nap toi da 8 bai vao khoi Nghe nhanh. Tra False neu khong du du lieu."""
        chon = list(tracks[:8])
        self._so_hien = len(chon)
        if not chon:
            self._chu_ky_cu = ()
            return False
        chu_ky = tuple(int(t.id) for t in chon)
        luon_cap_nhat = chu_ky != self._chu_ky_cu
        self._chu_ky_cu = chu_ky
        for idx, the in enumerate(self._cac_the):
            if idx < len(chon) and luon_cap_nhat:
                the.dat_track(chon[idx])
        self._bo_tri_luoi()
        return True

    def _on_bia_da_nap(self) -> None:
        if not self._so_hien:
            return
        for the in self._cac_the[: self._so_hien]:
            the.thu_cap_nhat_bia()


class MainWindow(QMainWindow):
    """Cua so chinh.

    Chi goi xuong Playback, khong tu dau day lai Queue voi Player - neu tu
    noi, ta se co hai ban logic phat nhac lech nhau.
    """

    can_bao_thu_gon = Signal()
    da_thu_gon = Signal()
    da_hien_lai = Signal()
    yeu_cau_thoat = Signal()
    thu_vien_doi = Signal()

    def __init__(self, library: Library, playback: Playback, parent=None):
        super().__init__(parent)
        self.library = library
        self.playback = playback
        self.muc_hien_tai = "tat_ca"
        self.playlist_hien_tai_id: int | None = None
        self.smart_playlist_hien_tai: str | None = None
        self._loc_yeu_thich = False
        self._mau_nhan_tu_dong = True
        self._kieu_nen = "mesh_dong"
        self._dang_nap_config = False
        self._da_xoa_focus_dau = False
        self.cache = BoNhoDemAnhBia(library.paths.covers_dir)
        self._da_ap_chrome_toi = False
        self._so_bai_hien_tai = 0
        self._co_the_nghe_nhanh = False
        self._rng_xao_tron = random.Random()
        self._khoa_xao_tron: dict[int, float] = {}
        self._chu_ky_sidebar_pl: tuple | None = None

        self._lich_su: list[tuple[str, int | None, str | None, bool]] = [
            ("tat_ca", None, None, False)
        ]
        self._vi_tri_lich_su = 0
        self._dang_di_lich_su = False

        self._frameless = cai_dat_khung_frameless(self)
        self.setWindowTitle("Mousike")
        self.setWindowIcon(icon_app())
        self.setAcceptDrops(True)
        self.resize(1040, 680)
        self.setStyleSheet(sinh_qss())

        # 1. Thanh tren cung (TopBar) + alias tuong thich.
        self.thanh_tren = ThanhTren(frameless=self._frameless)
        self.o_tim = self.thanh_tren.o_tim
        self.nut_them = self.thanh_tren.nut_them
        self.nut_cap_nhat = self.thanh_tren.nut_cap_nhat

        self.thanh_tren.yeu_cau_thu_gon_sidebar.connect(self.doi_thu_gon_sidebar)
        self.thanh_tren.yeu_cau_ve_trang_chu.connect(self._ve_trang_chu)
        self.thanh_tren.yeu_cau_chon_dang_phat.connect(
            lambda: self.chuyen_che_do_dang_phat(True)
        )
        self.thanh_tren.yeu_cau_chon_thu_vien.connect(
            lambda: self.chuyen_che_do_dang_phat(False)
        )
        self.thanh_tren.yeu_cau_chon_tab_phai.connect(self._on_chon_tab_dang_phat)
        self.thanh_tren.yeu_cau_tai_lai_loi.connect(
            lambda: self.man_hinh_dang_phat._on_tai_lai()
        )
        self.thanh_tren.yeu_cau_lui.connect(self.di_lui)
        self.thanh_tren.yeu_cau_toi.connect(self.di_toi)
        self.thanh_tren.yeu_cau_them_nhac.connect(self._on_them_nhac)
        self.thanh_tren.yeu_cau_thong_ke.connect(self._mo_thong_ke)
        self.thanh_tren.yeu_cau_cap_nhat.connect(lambda: self.doi_muc("cai_dat"))
        self.thanh_tren.yeu_cau_thu_nho.connect(self.thu_gon_xuong_khay)
        self.thanh_tren.yeu_cau_phong_to.connect(self._chuyen_phong_to)
        self.thanh_tren.yeu_cau_dong.connect(self.close)

        self.o_tim.textChanged.connect(self._on_loc)
        self.o_tim.returnPressed.connect(self._on_o_tim_enter)
        self.o_tim.installEventFilter(self)

        # 2. Thanh ben (Sidebar) voi playlist ca nhan & keo-tha.
        self.sidebar = Sidebar(self.cache)
        self.sidebar.da_chon.connect(self.doi_muc)
        self.sidebar.yeu_cau_chon_playlist.connect(self._on_sidebar_chon_playlist)
        self.sidebar.yeu_cau_chon_smart.connect(self._on_sidebar_chon_smart)
        self.sidebar.yeu_cau_loc_yeu_thich.connect(self._on_sidebar_yeu_thich)
        self.sidebar.yeu_cau_tao_playlist.connect(
            lambda: self._on_tao_playlist_voi_bai([])
        )
        self.sidebar.yeu_cau_doi_ten_playlist.connect(self._on_doi_ten_playlist)
        self.sidebar.yeu_cau_xuat_m3u_playlist.connect(self._on_xuat_m3u_playlist)
        self.sidebar.yeu_cau_xuat_thu_muc_playlist.connect(
            self._on_xuat_thu_muc_playlist
        )
        self.sidebar.yeu_cau_xoa_playlist.connect(self._on_xoa_playlist)
        self.sidebar.yeu_cau_them_bai_vao_playlist.connect(self._on_them_vao_playlist)

        # 3. Dau trang noi dung thu vien (giau nut trung lap, chi giu tieu de + Phat tat ca + Sap xep + Che do xem).
        self.nhan_tieu_de_trang = _NhanTieuDeCoGian(TIEU_DE_MUC["tat_ca"])
        self.nhan_tieu_de_trang.setObjectName("tieu_de_trang")
        self.nhan_tieu_de_trang.setSizePolicy(
            QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred
        )

        self.nhan_thong_ke_trang = QLabel("")
        self.nhan_thong_ke_trang.setObjectName("thong_ke_trang")
        self.nhan_thong_ke_trang.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        self.nhan_thong_ke_trang.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )

        self.nut_phat_tat_ca = NutCoPhanHoi("Phát tất cả")
        self.nut_phat_tat_ca.setObjectName("nut_loc_nho")
        self.nut_phat_tat_ca.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_phat_tat_ca.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.nut_phat_tat_ca.setAccessibleName("Phát tất cả danh sách hiện tại")
        self.nut_phat_tat_ca.setStyleSheet("padding: 4px 10px;")
        self.nut_phat_tat_ca.setSizePolicy(
            QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed
        )
        self.nut_phat_tat_ca.clicked.connect(self._on_phat_tat_ca)

        self.hop_sap_xep = _HopComboCoGian()
        self.hop_sap_xep.setCursor(Qt.CursorShape.PointingHandCursor)
        self.hop_sap_xep.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.hop_sap_xep.setAccessibleName("Sắp xếp danh sách")
        self.hop_sap_xep.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToContents
        )
        self.hop_sap_xep.setSizePolicy(
            QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed
        )
        for khoa, nhan in SAP_XEP_TUY_CHON:
            self.hop_sap_xep.addItem(nhan, khoa)
        self.hop_sap_xep.currentIndexChanged.connect(lambda _: self.nap_lai_danh_sach())

        self.nut_che_do_xem = _NutCheDoXem()
        self.nut_che_do_xem.toggled.connect(self._on_doi_che_do_xem)

        hang_tieu_de = QHBoxLayout()
        hang_tieu_de.setContentsMargins(0, 0, 0, 0)
        hang_tieu_de.setSpacing(SO_DO["le_nho"])
        hang_tieu_de.addWidget(self.nhan_tieu_de_trang)
        hang_tieu_de.addSpacing(4)
        hang_tieu_de.addWidget(self.nhan_thong_ke_trang, 1)
        hang_tieu_de.addWidget(self.nut_phat_tat_ca)
        hang_tieu_de.addWidget(self.hop_sap_xep)
        hang_tieu_de.addWidget(self.nut_che_do_xem)

        # Dai chip loc nhanh (chi hien o Tat ca bai hat, tu xuong dong khi thu hep).
        self.hang_pill_widget = QWidget()
        self.hang_pill_widget.setObjectName("hop_trong")
        hang_pill = BoCucChayDong(
            self.hang_pill_widget, khoang_ngang=6, khoang_doc=6
        )
        self.nut_pill: dict[str, NutCoPhanHoi] = {}
        for khoa, nhan in (
            ("tat_ca", "Tất cả"),
            ("yeu_thich", "Yêu thích"),
            ("nghe_nhieu", "Nghe nhiều"),
            ("moi_them", "Mới thêm"),
            ("chua_nghe", "Chưa nghe"),
        ):
            pill = NutCoPhanHoi(nhan)
            pill.setObjectName("nut_pill_loc")
            pill.setCheckable(True)
            pill.setCursor(Qt.CursorShape.PointingHandCursor)
            pill.setFocusPolicy(Qt.FocusPolicy.TabFocus)
            pill.setAccessibleName(f"Lọc theo {nhan}")
            pill.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            pill.clicked.connect(lambda _=False, k=khoa: self._on_bam_pill(k))
            self.nut_pill[khoa] = pill
            hang_pill.addWidget(pill)

        # Khoi Nghe nhanh (Quick Picks)
        self.khung_nghe_nhanh = _KhungNgheNhanh(self.cache)
        self.khung_nghe_nhanh.yeu_cau_phat_id.connect(self._on_phat_theo_id)
        self.khung_nghe_nhanh.setVisible(False)

        # 4. Danh sach bai hat & cac trang chuc nang.
        self.danh_sach = TrackListView(self.cache)
        self.danh_sach.yeu_cau_phat.connect(self._on_yeu_cau_phat)
        self.danh_sach.yeu_cau_xoa.connect(self._on_yeu_cau_xoa)
        self.danh_sach.yeu_cau_phat_tiep.connect(self._on_phat_tiep)
        self.danh_sach.yeu_cau_them_cuoi.connect(self._on_them_cuoi)
        self.danh_sach.yeu_cau_doi_yeu_thich.connect(self._on_doi_yeu_thich)
        self.danh_sach.yeu_cau_sua.connect(self._on_sua_bai)
        self.danh_sach.yeu_cau_mo_thu_muc.connect(self._on_mo_thu_muc)
        self.danh_sach.yeu_cau_them_playlist.connect(self._on_them_vao_playlist)
        self.danh_sach.yeu_cau_tao_playlist_voi_bai.connect(
            self._on_tao_playlist_voi_bai
        )
        self.danh_sach.yeu_cau_go_playlist.connect(self._on_go_khoi_playlist)
        self.danh_sach.dat_nguon_playlist(self.library.danh_sach_playlist, False)
        self.danh_sach.installEventFilter(self)

        self.rong_thu_vien = TrangThaiRong(
            "Chưa có bài nào",
            "Thêm bài đầu tiên từ YouTube",
            nhan_nut="Thêm nhạc",
            co_logo=True,
        )
        self.rong_thu_vien.da_bam.connect(self._on_them_nhac)
        self.chong_danh_sach = QStackedWidget()
        self.chong_danh_sach.setObjectName("hop_trong")
        self.chong_danh_sach.addWidget(self.danh_sach)
        self.chong_danh_sach.addWidget(self.rong_thu_vien)

        self.bang_tai = DownloadPanel()
        self.trang_tim = SearchPage(library)
        self.trang_tim.da_xep_hang.connect(self.nap_lai_hang_doi)
        self.trang_tim.yeu_cau_nhap_cuc_bo.connect(self._on_chon_nhap_cuc_bo)
        self.trang_tim.yeu_cau_mo_cai_dat.connect(lambda: self.doi_muc("cai_dat"))

        self.trang_cai_dat = SettingsPage(library)
        if hasattr(playback.player, "configure_audio"):
            self.trang_cai_dat.da_doi_am_thanh.connect(playback.player.configure_audio)
        self.trang_cai_dat.dat_nguon_chan(
            dang_phat=lambda: self.playback.player.state == "playing",
            dang_tai=self._con_bai_dang_tai,
        )
        self.trang_cai_dat.da_doi_thu_muc.connect(self._on_thu_vien_doi_ngoai)
        self.trang_cai_dat.da_don_thu_vien.connect(self._on_thu_vien_doi_ngoai)
        self.trang_cai_dat.da_doi_giao_dien.connect(self.ap_dung_giao_dien)
        self.trang_cai_dat.tim_thay_cap_nhat.connect(self.hien_co_ban_moi)
        self.trang_cai_dat.yeu_cau_thoat_de_cap_nhat.connect(self.yeu_cau_thoat.emit)

        self.chong = QStackedWidget()
        self.chong.setObjectName("hop_trong")
        self.chong.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored
        )
        self.chong.setMinimumHeight(80)
        self.chong.addWidget(self.chong_danh_sach)
        self.chong.addWidget(self.bang_tai)
        self.chong.addWidget(self.trang_tim)
        self.chong.addWidget(self.trang_cai_dat)

        giua = QVBoxLayout()
        giua.setContentsMargins(SO_DO["le_lon"], SO_DO["le"], SO_DO["le_lon"], 0)
        giua.setSpacing(SO_DO["le_nho"] + 2)
        giua.addLayout(hang_tieu_de)
        giua.addWidget(self.hang_pill_widget)
        giua.addWidget(self.khung_nghe_nhanh)
        giua.addWidget(self.chong, 1)

        self.khung_noi_dung = QWidget()
        self.khung_noi_dung.setObjectName("hop_trong")
        self.khung_noi_dung.setLayout(giua)
        khung_noi_dung = self.khung_noi_dung

        # 5. Dich vu loi dung chung + ngan keo phai + man hinh Dang phat.
        self.dich_vu_loi = DichVuLoiBaiHat(self)

        self.bang_hang_doi = BangHangDoiPhat(self.cache)
        self.bang_hang_doi.yeu_cau_nhay.connect(self.playback.nhay_toi_vi_tri_hang)
        self.bang_hang_doi.yeu_cau_di_chuyen.connect(self.playback.di_chuyen_trong_hang)
        self.bang_hang_doi.yeu_cau_go.connect(self._on_go_khoi_hang_doi)

        self.bang_loi = BangLoiBaiHat(dich_vu=self.dich_vu_loi)
        self.bang_loi.yeu_cau_tua.connect(self.playback.seek)

        self.khung_phu = _KhungPhu(self.bang_hang_doi, self.bang_loi)
        self.khung_phu.yeu_cau_chon_tab.connect(self._on_chon_tab_phu)
        self.khung_phu.yeu_cau_dong.connect(self._dong_ngan_phu)
        self.khung_phu.setVisible(False)

        tren = QHBoxLayout()
        tren.setContentsMargins(0, 0, 0, 0)
        tren.setSpacing(0)
        tren.addWidget(self.sidebar)
        tren.addWidget(khung_noi_dung, 1)
        tren.addWidget(self.khung_phu)

        khung_tren = QWidget()
        khung_tren.setObjectName("hop_trong")
        khung_tren.setLayout(tren)

        self.man_hinh_dang_phat = ManHinhDangPhat(
            self.cache, dich_vu=self.dich_vu_loi
        )
        self.man_hinh_dang_phat.dat_an_thanh_tren(True)
        self.man_hinh_dang_phat.dat_nen_doc_lap(False)
        self.man_hinh_dang_phat.yeu_cau_dong.connect(
            lambda: self.chuyen_che_do_dang_phat(False)
        )
        self.man_hinh_dang_phat.yeu_cau_tua.connect(self.playback.seek)
        self.man_hinh_dang_phat.yeu_cau_doi_yeu_thich.connect(
            lambda tid, yt: self._on_doi_yeu_thich([tid], yt)
        )
        self.man_hinh_dang_phat.yeu_cau_doi_tab.connect(self._on_dong_bo_tab_dang_phat)
        self.man_hinh_dang_phat.bang_sap_phat.yeu_cau_nhay.connect(
            self.playback.nhay_toi_vi_tri_hang
        )
        self.man_hinh_dang_phat.bang_sap_phat.yeu_cau_di_chuyen.connect(
            self.playback.di_chuyen_trong_hang
        )
        self.man_hinh_dang_phat.bang_sap_phat.yeu_cau_go.connect(
            self._on_go_khoi_hang_doi
        )

        self.chong_toan_man = QStackedWidget()
        self.chong_toan_man.setObjectName("hop_trong")
        self.chong_toan_man.addWidget(khung_tren)
        self.chong_toan_man.addWidget(self.man_hinh_dang_phat)

        self.thanh_duoi = PlayerBar(self.cache)
        self._noi_thanh_duoi()

        self.hen_gio = HenGioTat(
            lay_am_luong=lambda: self.playback.volume, parent=self
        )
        self.hen_gio.con_lai_doi.connect(self._on_hen_gio_cap_nhat)
        self.hen_gio.trang_thai_doi.connect(
            lambda _bat: self._on_hen_gio_cap_nhat(self.hen_gio.nhan_con_lai)
        )
        self.hen_gio.doi_am_luong_tam.connect(self.playback.player.set_volume)
        self.hen_gio.het_gio.connect(self._on_hen_gio_het)
        self.playback.player.track_finished.connect(self.hen_gio.bao_het_bai)
        self.playback.preload_blocked = lambda: self.hen_gio.che_do_het_bai

        goc = QVBoxLayout()
        goc.setContentsMargins(0, 0, 0, 0)
        goc.setSpacing(0)
        goc.addWidget(self.thanh_tren)
        goc.addWidget(self.chong_toan_man, 1)
        goc.addWidget(self.thanh_duoi)

        self.nen_toan_cua_so = NenDongToanCuaSo()
        self.nen_toan_cua_so.setLayout(goc)
        self.setCentralWidget(self.nen_toan_cua_so)

        self.toast = ThanhThongBao(self)
        if hasattr(playback.player, "error"):
            playback.player.error.connect(self.toast.hien)

        self.playback.track_changed.connect(self._on_doi_bai)
        self.playback.state_changed.connect(self._on_doi_trang_thai)
        self.playback.position_changed.connect(self.thanh_duoi.dat_vi_tri)
        self.playback.position_changed.connect(self.bang_loi.cap_nhat_vi_tri)
        self.playback.position_changed.connect(self.man_hinh_dang_phat.cap_nhat_vi_tri)
        self.playback.duration_changed.connect(self.thanh_duoi.dat_thoi_luong)
        if hasattr(self.playback, "queue_changed"):
            self.playback.queue_changed.connect(self._cap_nhat_bang_hang_doi)

        self.thanh_duoi.dat_am_luong(self.playback.volume)
        self._hen_nap_lai_sau_tai = QTimer(self)
        self._hen_nap_lai_sau_tai.setSingleShot(True)
        self._hen_nap_lai_sau_tai.setInterval(150)
        self._hen_nap_lai_sau_tai.timeout.connect(self._thuc_hien_nap_lai_sau_tai)

        self._cap_nhat_che_do()
        self._dong_bo_bai_khoi_phuc()
        self._cap_nhat_bang_hang_doi()
        self._cap_nhat_sidebar_playlist(ep=True)
        self.nap_lai_danh_sach()

    def nativeEvent(self, eventType, message):
        handled, res = xu_ly_native_event_frameless(
            self, eventType, message, getattr(self, "thanh_tren", None)
        )
        if handled:
            return True, res
        return super().nativeEvent(eventType, message)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if not self._da_ap_chrome_toi:
            self._da_ap_chrome_toi = True
            if self._frameless:
                bat_aero_snap_win32(self)
            ap_dung_thanh_tieu_de_toi(self)
            mica_ok = ap_dung_nen_kinh_win11(self, self._kieu_nen == "mica")
            self.nen_toan_cua_so.dat_kieu_nen(self._kieu_nen, mica_kha_dung=mica_ok)
        if not self._da_xoa_focus_dau:
            self._da_xoa_focus_dau = True
            self.setFocus()
        self.da_hien_lai.emit()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._cap_nhat_hien_nghe_nhanh()
        if hasattr(self, "toast") and self.toast.isVisible():
            self.toast.cap_nhat_vi_tri()

    def _chuyen_phong_to(self) -> None:
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def doi_thu_gon_sidebar(self, thu_gon: bool | None = None) -> None:
        moi = (not self.sidebar.dang_thu_gon()) if thu_gon is None else bool(thu_gon)
        self.sidebar.dat_thu_gon(moi)
        paths = getattr(self, "_paths", None)
        if paths is not None:
            ghi_khoa(paths, "sidebar_thu_gon", moi)

    def _cap_nhat_nut_lich_su(self) -> None:
        self.thanh_tren.dat_trang_thai_lich_su(
            self._vi_tri_lich_su > 0,
            self._vi_tri_lich_su + 1 < len(self._lich_su),
        )

    def _ghi_lich_su(self) -> None:
        if self._dang_di_lich_su:
            return
        trang_thai = (
            self.muc_hien_tai,
            self.playlist_hien_tai_id,
            self.smart_playlist_hien_tai,
            self._loc_yeu_thich,
        )
        if self._lich_su and self._lich_su[self._vi_tri_lich_su] == trang_thai:
            self._cap_nhat_nut_lich_su()
            return
        self._lich_su = self._lich_su[: self._vi_tri_lich_su + 1]
        self._lich_su.append(trang_thai)
        if len(self._lich_su) > 40:
            self._lich_su = self._lich_su[-40:]
        self._vi_tri_lich_su = len(self._lich_su) - 1
        self._cap_nhat_nut_lich_su()

    def _ap_trang_thai_lich_su(
        self, trang_thai: tuple[str, int | None, str | None, bool]
    ) -> None:
        muc, pl_id, smart, yeu_thich = trang_thai
        self._dang_di_lich_su = True
        try:
            self._loc_yeu_thich = bool(yeu_thich)
            self.playlist_hien_tai_id = pl_id if muc == "tat_ca" else None
            self.smart_playlist_hien_tai = smart if muc == "tat_ca" else None
            self.doi_muc(muc)
        finally:
            self._dang_di_lich_su = False
        self._cap_nhat_nut_lich_su()

    def di_lui(self) -> None:
        if self._vi_tri_lich_su <= 0:
            return
        self._vi_tri_lich_su -= 1
        self._ap_trang_thai_lich_su(self._lich_su[self._vi_tri_lich_su])

    def di_toi(self) -> None:
        if self._vi_tri_lich_su + 1 >= len(self._lich_su):
            return
        self._vi_tri_lich_su += 1
        self._ap_trang_thai_lich_su(self._lich_su[self._vi_tri_lich_su])

    def _ve_trang_chu(self) -> None:
        self._loc_yeu_thich = False
        self.playlist_hien_tai_id = None
        self.smart_playlist_hien_tai = None
        self.doi_muc("tat_ca")

    def hien_co_ban_moi(self, thong_tin) -> None:
        if thong_tin is None:
            self.thanh_tren.dat_co_ban_moi(False)
            return
        self.nut_cap_nhat.setText(f"↑ v{thong_tin.phien_ban}")
        self.nut_cap_nhat.setToolTip(
            f"Đã có Mousike v{thong_tin.phien_ban} — bấm để cập nhật"
        )
        self.thanh_tren.dat_co_ban_moi(True)
        self.trang_cai_dat.dat_thong_tin_cap_nhat(thong_tin)

    def _on_doi_che_do_xem(self, bat_luoi: bool) -> None:
        self.danh_sach.dat_che_do_luoi(bat_luoi)
        paths = getattr(self, "_paths", None)
        if paths is not None:
            ghi_khoa(paths, "che_do_luoi", bool(bat_luoi))

    def _on_phat_tat_ca(self) -> None:
        tracks = self._tracks_hien_tai()
        if tracks:
            self.playback.play_tracks(tracks, 0)

    def _on_phat_theo_id(self, track_id: int) -> None:
        tracks = self._tracks_hien_tai()
        for idx, t in enumerate(tracks):
            if t.id == track_id:
                self.playback.play_tracks(tracks, idx)
                return
        tat_ca = self.library.all_tracks()
        for idx, t in enumerate(tat_ca):
            if t.id == track_id:
                self.playback.play_tracks(tat_ca, idx)
                return

    def _cap_nhat_hien_nghe_nhanh(self) -> None:
        hien = (
            self._co_the_nghe_nhanh
            and self.muc_hien_tai == "tat_ca"
            and self.playlist_hien_tai_id is None
            and self.smart_playlist_hien_tai is None
            and not self._loc_yeu_thich
            and not self.o_tim.text().strip()
            and self.height() >= 520
        )
        self.khung_nghe_nhanh.setVisible(hien)

    def _noi_thanh_duoi(self) -> None:
        self.thanh_duoi.yeu_cau_phat_dung.connect(self.playback.toggle_pause)
        self.thanh_duoi.yeu_cau_bai_sau.connect(self.playback.next)
        self.thanh_duoi.yeu_cau_bai_truoc.connect(self.playback.previous)
        self.thanh_duoi.yeu_cau_tua.connect(self.playback.seek)
        self.thanh_duoi.yeu_cau_am_luong.connect(self.playback.set_volume)
        self.thanh_duoi.yeu_cau_ngau_nhien.connect(self._on_ngau_nhien)
        self.thanh_duoi.yeu_cau_lap.connect(self._on_doi_lap)
        self.thanh_duoi.yeu_cau_hen_gio.connect(self._mo_menu_hen_gio)
        self.thanh_duoi.yeu_cau_toc_do.connect(self.playback.set_playback_rate)
        self.thanh_duoi.yeu_cau_mo_hang_doi.connect(
            lambda: self.chuyen_ngan_phu("hang_doi")
        )
        self.thanh_duoi.yeu_cau_mo_loi.connect(lambda: self.chuyen_ngan_phu("loi"))
        self.thanh_duoi.yeu_cau_mo_dang_phat.connect(
            lambda: self.chuyen_che_do_dang_phat()
        )
        self.thanh_duoi.yeu_cau_doi_yeu_thich.connect(
            lambda tid, yt: self._on_doi_yeu_thich([tid], yt)
        )

    def _cap_nhat_tieu_de_cua_so(self) -> None:
        dang = self.playback.queue.current
        if dang is not None and self.playback.player.state == "playing":
            goc = f"{dang.title} — Mousike"
        else:
            goc = "Mousike"
        con_lai = self.hen_gio.nhan_con_lai
        self.setWindowTitle(f"{goc} · {con_lai}" if con_lai else goc)

    def _on_hen_gio_cap_nhat(self, nhan: str) -> None:
        self.thanh_duoi.dat_hen_gio(self.hen_gio.dang_bat, nhan)
        self._cap_nhat_tieu_de_cua_so()

    def _on_hen_gio_het(self) -> None:
        self.playback.player.pause()
        self._cap_nhat_tieu_de_cua_so()

    def tao_menu_hen_gio(self) -> QMenu:
        menu = QMenu(self)
        for phut in (15, 30, 45, 60):
            muc = menu.addAction(f"{phut} phút")
            muc.triggered.connect(lambda _=False, p=phut: self.hen_gio.dat_phut(p))
        het_bai = menu.addAction("Hết bài hiện tại")
        het_bai.triggered.connect(self.hen_gio.dat_het_bai)
        if self.hen_gio.dang_bat:
            menu.addSeparator()
            huy = menu.addAction(f"Tắt hẹn giờ ({self.hen_gio.nhan_con_lai})")
            huy.triggered.connect(self.hen_gio.huy)
        return menu

    def _mo_menu_hen_gio(self) -> None:
        menu = self.tao_menu_hen_gio()
        vi_tri = self.thanh_duoi.nut_hen_gio.mapToGlobal(
            self.thanh_duoi.nut_hen_gio.rect().topLeft()
        )
        menu.exec(vi_tri)

    def _on_doi_trang_thai(self, trang_thai: str) -> None:
        self.thanh_duoi.dat_trang_thai(trang_thai)
        dang_chay = trang_thai == "playing"
        self.danh_sach.dat_dang_chay(dang_chay)
        self.man_hinh_dang_phat.dat_dang_phat(dang_chay)
        self.nen_toan_cua_so.dat_dang_phat(dang_chay)
        self._cap_nhat_tieu_de_cua_so()

    def _on_ngau_nhien(self, bat: bool) -> None:
        self.playback.set_shuffle(bat)
        self._cap_nhat_che_do()

    def _on_doi_lap(self) -> None:
        ke_tiep = VONG_LAP[
            (VONG_LAP.index(self.playback.queue.repeat) + 1) % len(VONG_LAP)
        ]
        self.playback.set_repeat(ke_tiep)
        self._cap_nhat_che_do()

    def _cap_nhat_che_do(self) -> None:
        self.thanh_duoi.dat_che_do(
            shuffle=self.playback.queue.shuffle,
            repeat=str(self.playback.queue.repeat),
        )

    def _dong_bo_bai_khoi_phuc(self) -> None:
        """Hien bai dang nghe va vi tri da khoi phuc len PlayerBar luc mo cua so."""
        dang = self.playback.queue.current
        if dang is None:
            return
        self.thanh_duoi.dat_bai(dang)
        dang_chay = self.playback.player.state == "playing"
        self.man_hinh_dang_phat.dat_dang_phat(dang_chay)
        self._cap_nhat_bang_loi(dang, tu_dong_tai_mang=False)
        self._cap_nhat_mau_tu_bai(dang)
        if dang.duration_sec > 0:
            self.thanh_duoi.dat_thoi_luong(dang.duration_sec * 1000)
        vi_tri = self.playback.vi_tri_khoi_phuc_ms
        if vi_tri > 0:
            self.thanh_duoi.dat_vi_tri(vi_tri)

    def _on_thu_vien_doi_ngoai(self) -> None:
        self._cap_nhat_sidebar_playlist(ep=True)
        self.nap_lai_danh_sach()
        self.trang_tim.lam_moi_da_co()
        self.thu_vien_doi.emit()

    def _on_yeu_cau_phat(self, dong: int) -> None:
        """Danh sach dang hien tro thanh hang doi."""
        self.playback.play_tracks(self._tracks_hien_tai(), dong)

    def _on_doi_bai(self, track) -> None:
        self.thanh_duoi.dat_bai(track)
        self.danh_sach.dat_bai_dang_phat(track.id if track else None)
        self._cap_nhat_tieu_de_cua_so()
        self._cap_nhat_bang_hang_doi()
        dang_mo_loi = (
            self.khung_phu.isVisibleTo(self)
            and self.khung_phu.currentWidget() is self.bang_loi
        )
        dang_mo_man_hinh_phat = self.dang_o_man_hinh_dang_phat()
        self._cap_nhat_bang_loi(
            track, tu_dong_tai_mang=dang_mo_loi or dang_mo_man_hinh_phat
        )
        self._cap_nhat_mau_tu_bai(track)

    def _cap_nhat_bang_hang_doi(self) -> None:
        ds = self.playback.queue.danh_sach_hang_doi()
        vt = self.playback.queue.vi_tri_hien_tai()
        self.bang_hang_doi.dat_hang_doi(ds, vt)
        self.man_hinh_dang_phat.bang_sap_phat.dat_hang_doi(ds, vt)

    def _cap_nhat_bang_loi(self, track, tu_dong_tai_mang: bool = False) -> None:
        duong_dan = (
            (self.library.paths.music_dir / track.file_path).resolve()
            if track is not None
            else None
        )
        self.bang_loi.dat_bai(track, duong_dan, tu_dong_tai_mang=tu_dong_tai_mang)
        self.man_hinh_dang_phat.dat_bai(
            track, duong_dan, tu_dong_tai_mang=tu_dong_tai_mang
        )

    def dang_o_man_hinh_dang_phat(self) -> bool:
        return self.chong_toan_man.currentWidget() is self.man_hinh_dang_phat

    def chuyen_che_do_dang_phat(self, bat: bool | None = None) -> None:
        mo = (not self.dang_o_man_hinh_dang_phat()) if bat is None else bool(bat)
        if mo:
            self.chong_toan_man.setCurrentWidget(self.man_hinh_dang_phat)
            if not self.man_hinh_dang_phat._dong_loi:
                self._cap_nhat_bang_loi(
                    self.playback.queue.current, tu_dong_tai_mang=True
                )
        else:
            self.chong_toan_man.setCurrentIndex(0)
        self.thanh_tren.dat_che_do_dang_phat(mo)
        self.thanh_duoi.dat_che_do_dang_phat(mo)
        self.nen_toan_cua_so.dat_che_do_dang_phat(mo)
        self.thanh_tren.dat_tab_dang_phat(self.man_hinh_dang_phat.tab_hien_tai())

    def _on_chon_tab_dang_phat(self, ten: str) -> None:
        self.man_hinh_dang_phat.chuyen_tab(ten)

    def _on_dong_bo_tab_dang_phat(self, ten: str) -> None:
        self.thanh_tren.dat_tab_dang_phat(ten)
        paths = getattr(self, "_paths", None)
        if paths is not None and not self._dang_nap_config:
            ghi_khoa(paths, "tab_dang_phat", ten)

    def _cap_nhat_mau_tu_bai(self, track) -> None:
        """Cap nhat nen dong canvas & vien sang PlayerBar — 0 setStyleSheet()."""
        pm = None
        mau = None
        khoa = None
        if self._mau_nhan_tu_dong and track is not None and track.cover_path:
            pm = self.cache.lay(track.cover_path, 256)
            mau = mau_chu_dao(pm)
            khoa = track.cover_path
        self.nen_toan_cua_so.dat_anh_bia(pm, khoa=khoa)
        self.thanh_duoi.dat_mau_nhan(mau)

    def ap_dung_giao_dien(self) -> None:
        cfg = load_config(self.library.paths)
        che_do, mau_nhan = anh_xa_cau_hinh_mau(cfg)
        kieu_nen = anh_xa_kieu_nen(cfg)
        self._mau_nhan_tu_dong = bool(cfg.get("mau_nhan_tu_dong", True))
        self._kieu_nen = kieu_nen
        ap_dung_theme(che_do_mau=che_do, mau_nhan=mau_nhan)
        mica_ok = ap_dung_nen_kinh_win11(self, kieu_nen == "mica")
        self.nen_toan_cua_so.dat_kieu_nen(kieu_nen, mica_kha_dung=mica_ok)
        self._cap_nhat_mau_tu_bai(self.playback.queue.current)
        self._lam_moi_style_toan_app()

    def _lam_moi_style_toan_app(self) -> None:
        self.setStyleSheet(sinh_qss())
        ap_dung_thanh_tieu_de_toi(self)
        self.thanh_tren.lam_moi_logo()
        self.thanh_tren.dat_che_do_dang_phat(self.dang_o_man_hinh_dang_phat())
        self.thanh_duoi.dat_che_do_dang_phat(self.dang_o_man_hinh_dang_phat())
        self.sidebar._to_mau()
        self.nen_toan_cua_so.lam_moi_theme()
        self.danh_sach.viewport().update()
        self.thanh_duoi.update()
        self.man_hinh_dang_phat.update()

    def _on_chon_tab_phu(self, ten: str) -> None:
        widget = self.bang_hang_doi if ten == "hang_doi" else self.bang_loi
        self.khung_phu.setCurrentWidget(widget)
        self.khung_phu.setVisible(True)
        self.thanh_duoi.dat_trang_thai_ngan_phu(ten)
        if ten == "hang_doi":
            self._cap_nhat_bang_hang_doi()
        elif not self.bang_loi.co_noi_dung:
            self._cap_nhat_bang_loi(self.playback.queue.current, tu_dong_tai_mang=True)

    def _dong_ngan_phu(self) -> None:
        self.khung_phu.setVisible(False)
        self.thanh_duoi.dat_trang_thai_ngan_phu(None)

    def chuyen_ngan_phu(self, ten: str) -> None:
        widget = self.bang_hang_doi if ten == "hang_doi" else self.bang_loi
        if self.khung_phu.isVisibleTo(self) and self.khung_phu.currentWidget() is widget:
            self._dong_ngan_phu()
            return
        self._on_chon_tab_phu(ten)

    def _ten_playlist_theo_id(self, playlist_id: int | None) -> str | None:
        if playlist_id is None:
            return None
        for pl in self.library.danh_sach_playlist():
            if pl.id == playlist_id:
                return pl.name
        return None

    def _ten_playlist_hien_tai(self) -> str | None:
        ten = self._ten_playlist_theo_id(self.playlist_hien_tai_id)
        if ten is None and self.playlist_hien_tai_id is not None:
            self.playlist_hien_tai_id = None
        return ten

    def _cap_nhat_sidebar_playlist(self, ep: bool = False) -> None:
        playlists = self.library.danh_sach_playlist()
        bia_theo_id: dict[int, str | None] = {}
        for pl in playlists:
            bia_pl = None
            for t in self.library.bai_trong_playlist(pl.id):
                if t.cover_path:
                    bia_pl = t.cover_path
                    break
            bia_theo_id[pl.id] = bia_pl
        chu_ky = (
            tuple((pl.id, pl.name, pl.so_bai, bia_theo_id.get(pl.id)) for pl in playlists),
            self.playlist_hien_tai_id,
            self.smart_playlist_hien_tai,
            self._loc_yeu_thich,
        )
        if not ep and chu_ky == self._chu_ky_sidebar_pl:
            return
        self._chu_ky_sidebar_pl = chu_ky
        self.sidebar.dat_danh_sach_playlist(
            playlists,
            playlist_dang_chon=self.playlist_hien_tai_id,
            smart_dang_chon=self.smart_playlist_hien_tai,
            loc_yeu_thich=self._loc_yeu_thich,
            cache=self.cache,
            bia_theo_id=bia_theo_id,
        )

    def _dong_bo_lua_chon_sidebar(self) -> None:
        co_nhom_con = (
            self.muc_hien_tai == "tat_ca"
            and (
                self.playlist_hien_tai_id is not None
                or self.smart_playlist_hien_tai is not None
                or self._loc_yeu_thich
            )
        )
        if co_nhom_con:
            self.sidebar.bo_chon_het()
        else:
            self.sidebar.chon(self.muc_hien_tai)

    def _cap_nhat_tieu_de_trang(self, thong_ke: str = "") -> None:
        if self.muc_hien_tai == "tat_ca":
            ten_pl = self._ten_playlist_hien_tai() or SMART_PLAYLIST_NHAN.get(
                self.smart_playlist_hien_tai
            )
            if ten_pl is None and self._loc_yeu_thich:
                ten_pl = "Bài hát yêu thích"
        else:
            ten_pl = None
        tieu_de = ten_pl or TIEU_DE_MUC.get(self.muc_hien_tai, "Mousike")
        cat = self.nhan_tieu_de_trang.fontMetrics().elidedText(
            tieu_de, Qt.TextElideMode.ElideRight, 420
        )
        self.nhan_tieu_de_trang.setText(cat)
        self.nhan_tieu_de_trang.setToolTip(tieu_de if cat != tieu_de else "")
        self.nhan_thong_ke_trang.setText(thong_ke)

    def _on_bam_pill(self, khoa: str) -> None:
        if khoa == "tat_ca":
            self._loc_yeu_thich = False
            self.chon_playlist(None)
            return
        if khoa == "yeu_thich":
            self._loc_yeu_thich = not self._loc_yeu_thich
            if self._loc_yeu_thich:
                self.smart_playlist_hien_tai = None
            self._dong_bo_lua_chon_sidebar()
            self._cap_nhat_sidebar_playlist()
            self._ghi_lich_su()
            self.nap_lai_danh_sach()
            return
        self._loc_yeu_thich = False
        self.chon_smart_playlist(khoa)

    def _dong_bo_pills(self) -> None:
        if not hasattr(self, "nut_pill"):
            return
        dang_yeu_thich = self._loc_yeu_thich
        dang_smart = self.smart_playlist_hien_tai
        dang_tat_ca = (
            not dang_yeu_thich
            and dang_smart is None
            and self.playlist_hien_tai_id is None
        )
        for k, nut in self.nut_pill.items():
            nut.blockSignals(True)
            if k == "tat_ca":
                nut.setChecked(dang_tat_ca)
            elif k == "yeu_thich":
                nut.setChecked(dang_yeu_thich)
            else:
                nut.setChecked(dang_smart == k)
            nut.blockSignals(False)

    def _bao_dam_man_thu_vien(self) -> None:
        if self.dang_o_man_hinh_dang_phat():
            self.chuyen_che_do_dang_phat(False)

    def _on_sidebar_chon_playlist(self, playlist_id: int) -> None:
        self._bao_dam_man_thu_vien()
        self._loc_yeu_thich = False
        self.playlist_hien_tai_id = playlist_id
        self.smart_playlist_hien_tai = None
        if self.muc_hien_tai != "tat_ca":
            self.doi_muc("tat_ca")
            return
        self.danh_sach.dat_nguon_playlist(self.library.danh_sach_playlist, True)
        self._dong_bo_lua_chon_sidebar()
        self._cap_nhat_sidebar_playlist()
        self._ghi_lich_su()
        self.nap_lai_danh_sach()

    def _on_sidebar_chon_smart(self, khoa: str) -> None:
        self._bao_dam_man_thu_vien()
        self._loc_yeu_thich = False
        self.smart_playlist_hien_tai = khoa
        self.playlist_hien_tai_id = None
        if self.muc_hien_tai != "tat_ca":
            self.doi_muc("tat_ca")
            return
        self.danh_sach.dat_nguon_playlist(self.library.danh_sach_playlist, False)
        self._dong_bo_lua_chon_sidebar()
        self._cap_nhat_sidebar_playlist()
        self._ghi_lich_su()
        self.nap_lai_danh_sach()

    def _on_sidebar_yeu_thich(self) -> None:
        self._bao_dam_man_thu_vien()
        self._loc_yeu_thich = not self._loc_yeu_thich or self.muc_hien_tai != "tat_ca"
        self.playlist_hien_tai_id = None
        self.smart_playlist_hien_tai = None
        if self.muc_hien_tai != "tat_ca":
            self.doi_muc("tat_ca")
            return
        self.danh_sach.dat_nguon_playlist(self.library.danh_sach_playlist, False)
        self._dong_bo_lua_chon_sidebar()
        self._cap_nhat_sidebar_playlist()
        self._ghi_lich_su()
        self.nap_lai_danh_sach()

    def chon_playlist(self, playlist_id: int | None) -> None:
        self._bao_dam_man_thu_vien()
        self.smart_playlist_hien_tai = None
        self.playlist_hien_tai_id = playlist_id
        if self.muc_hien_tai != "tat_ca":
            self.doi_muc("tat_ca")
            return
        self.danh_sach.dat_nguon_playlist(
            self.library.danh_sach_playlist, playlist_id is not None
        )
        self._dong_bo_lua_chon_sidebar()
        self._cap_nhat_sidebar_playlist()
        self._ghi_lich_su()
        self.nap_lai_danh_sach()

    def chon_smart_playlist(self, khoa: str | None) -> None:
        self._bao_dam_man_thu_vien()
        self.smart_playlist_hien_tai = khoa
        self.playlist_hien_tai_id = None
        if self.muc_hien_tai != "tat_ca":
            self.doi_muc("tat_ca")
            return
        self.danh_sach.dat_nguon_playlist(self.library.danh_sach_playlist, False)
        self._dong_bo_lua_chon_sidebar()
        self._cap_nhat_sidebar_playlist()
        self._ghi_lich_su()
        self.nap_lai_danh_sach()

    def _xuat_tracks_m3u(self, tracks: list, mac_dinh: str = "playlist.m3u") -> None:
        if not tracks:
            return
        tep, _ = QFileDialog.getSaveFileName(
            self, "Xuất playlist (.m3u)", mac_dinh, "M3U Playlist (*.m3u)"
        )
        if not tep:
            return
        so = self.library.xuat_playlist_m3u(tracks, Path(tep))
        self.toast.hien(f"Đã xuất {so} bài ra {Path(tep).name}")

    def _xuat_tracks_thu_muc(self, tracks: list) -> None:
        if not tracks:
            return
        thu_muc = QFileDialog.getExistingDirectory(
            self, "Chọn thư mục hoặc USB để xuất nhạc"
        )
        if not thu_muc:
            return
        so, _ = self.library.xuat_playlist_ra_thu_muc(tracks, Path(thu_muc))
        self.toast.hien(f"Đã xuất {so} bài vào thư mục")

    def _on_xuat_m3u_playlist(self, playlist_id: int) -> None:
        ten = self._ten_playlist_theo_id(playlist_id) or "playlist"
        self._xuat_tracks_m3u(
            self.library.bai_trong_playlist(playlist_id), f"{ten}.m3u"
        )

    def _on_xuat_thu_muc_playlist(self, playlist_id: int) -> None:
        self._xuat_tracks_thu_muc(self.library.bai_trong_playlist(playlist_id))

    def _mo_thong_ke(self) -> None:
        hop = HopThongKe(self.library.thong_ke_thu_vien(), self)
        hop.yeu_cau_phat_bai.connect(self._on_phat_theo_id)
        hop.exec()

    def _on_them_vao_playlist(self, playlist_id: int, track_ids: list[int]) -> None:
        so = self.library.them_vao_playlist(playlist_id, track_ids)
        self._cap_nhat_sidebar_playlist(ep=True)
        if so:
            ten = self._ten_playlist_theo_id(playlist_id) or "playlist"
            self.toast.hien(f"Đã thêm {so} bài vào “{ten}”")

    def _on_tao_playlist_voi_bai(self, track_ids: list[int]) -> None:
        ten, ok = QInputDialog.getText(self, "Tạo playlist mới", "Tên playlist:")
        if not ok or not ten.strip():
            return
        try:
            pl = self.library.tao_playlist(ten)
        except ValueError:
            return
        if track_ids:
            self.library.them_vao_playlist(pl.id, track_ids)
        self._cap_nhat_sidebar_playlist(ep=True)
        self.chon_playlist(pl.id)
        self.toast.hien(f"Đã tạo playlist “{pl.name}”")

    def _on_go_khoi_playlist(self, track_ids: list[int]) -> None:
        if self.playlist_hien_tai_id is None or not track_ids:
            return
        pid = self.playlist_hien_tai_id
        ids = list(track_ids)
        self.library.xoa_khoi_playlist(pid, ids)
        self._cap_nhat_sidebar_playlist(ep=True)
        self.nap_lai_danh_sach()

        def hoan_tac() -> None:
            self.library.them_vao_playlist(pid, ids)
            self._cap_nhat_sidebar_playlist(ep=True)
            self.nap_lai_danh_sach()

        self.toast.hien(f"Đã gỡ {len(ids)} bài khỏi playlist", hoan_tac=hoan_tac)

    def _on_doi_ten_playlist(self, playlist_id: int) -> None:
        ten_cu = self._ten_playlist_theo_id(playlist_id) or ""
        ten_moi, ok = QInputDialog.getText(
            self, "Đổi tên playlist", "Tên mới:", text=ten_cu
        )
        if not ok or not ten_moi.strip():
            return
        try:
            self.library.doi_ten_playlist(playlist_id, ten_moi)
        except ValueError:
            return
        self._cap_nhat_sidebar_playlist(ep=True)
        self.nap_lai_danh_sach()

    def _on_xoa_playlist(self, playlist_id: int) -> None:
        ten = self._ten_playlist_theo_id(playlist_id)
        if ten is None:
            return
        ids_cu = [t.id for t in self.library.bai_trong_playlist(playlist_id)]
        self.library.xoa_playlist(playlist_id)
        if self.playlist_hien_tai_id == playlist_id:
            self.playlist_hien_tai_id = None
            self.danh_sach.dat_nguon_playlist(self.library.danh_sach_playlist, False)
        self._cap_nhat_sidebar_playlist(ep=True)
        self._dong_bo_lua_chon_sidebar()
        self.nap_lai_danh_sach()

        def hoan_tac() -> None:
            try:
                pl_moi = self.library.tao_playlist(ten)
            except ValueError:
                return
            if ids_cu:
                self.library.them_vao_playlist(pl_moi.id, ids_cu)
            self._cap_nhat_sidebar_playlist(ep=True)
            self.chon_playlist(pl_moi.id)

        self.toast.hien(f"Đã xoá playlist “{ten}”", hoan_tac=hoan_tac)

    def _on_go_khoi_hang_doi(self, vi_tri: int) -> None:
        ds = self.playback.queue.danh_sach_hang_doi()
        if not 0 <= vi_tri < len(ds):
            return
        _, bai_go = ds[vi_tri]
        if not self.playback.go_khoi_hang(vi_tri):
            return

        def hoan_tac() -> None:
            self.playback.them_vao_cuoi([bai_go])
            ds_moi = self.playback.queue.danh_sach_hang_doi()
            idx_cuoi = next(
                (i for i, (_, t) in enumerate(ds_moi) if t.id == bai_go.id),
                None,
            )
            if idx_cuoi is not None:
                self.playback.di_chuyen_trong_hang(
                    idx_cuoi, min(vi_tri, len(ds_moi) - 1)
                )

        self.toast.hien(
            f"Đã gỡ “{bai_go.title}” khỏi hàng đợi", hoan_tac=hoan_tac
        )

    def doi_muc(self, ten: str) -> None:
        if self.dang_o_man_hinh_dang_phat():
            self.chuyen_che_do_dang_phat(False)
        if not self._dang_di_lich_su:
            bam_tat_ca_tu_sidebar = ten == "tat_ca" and self.sender() is self.sidebar
            if ten != "tat_ca" or bam_tat_ca_tu_sidebar:
                self.playlist_hien_tai_id = None
                self.smart_playlist_hien_tai = None
                self._loc_yeu_thich = False

        self.muc_hien_tai = ten
        if ten != "tat_ca":
            self.playlist_hien_tai_id = None
            self.smart_playlist_hien_tai = None
            self._loc_yeu_thich = False
            self.danh_sach.dat_nguon_playlist(self.library.danh_sach_playlist, False)
        else:
            self.danh_sach.dat_nguon_playlist(
                self.library.danh_sach_playlist,
                self.playlist_hien_tai_id is not None,
            )

        if ten == "dang_tai":
            self.chong.setCurrentWidget(self.bang_tai)
        elif ten == "tim":
            self.chong.setCurrentWidget(self.trang_tim)
        elif ten == "cai_dat":
            self.chong.setCurrentWidget(self.trang_cai_dat)
            self.trang_cai_dat.nap_lai_dung_luong()
        else:
            self.chong.setCurrentWidget(self.chong_danh_sach)

        self._dong_bo_lua_chon_sidebar()
        self._cap_nhat_sidebar_playlist()

        o_thu_vien = ten in ("tat_ca", "gan_day")
        self.hang_pill_widget.setVisible(ten == "tat_ca")
        self.hop_sap_xep.setVisible(o_thu_vien)
        self.nut_che_do_xem.setVisible(o_thu_vien)
        self.nut_phat_tat_ca.setVisible(o_thu_vien and self._so_bai_hien_tai > 0)
        self._cap_nhat_tieu_de_trang("")
        if ten == "dang_tai":
            self.nap_lai_hang_doi()
        self.nap_lai_danh_sach()
        self._cap_nhat_hien_nghe_nhanh()
        self._ghi_lich_su()

    def _on_phat_tiep(self, tracks: list) -> None:
        so = self.playback.chen_ke_tiep(tracks)
        if so:
            self.toast.hien(f"Đã xếp {so} bài phát tiếp theo")

    def _on_them_cuoi(self, tracks: list) -> None:
        so = self.playback.them_vao_cuoi(tracks)
        if so:
            self.toast.hien(f"Đã thêm {so} bài vào cuối hàng đợi")

    def _on_doi_yeu_thich(self, ids: list[int], yeu_thich: bool) -> None:
        id_tap = {int(tid) for tid in ids}
        for track_id in id_tap:
            self.library.dat_yeu_thich(track_id, yeu_thich)
            moi = self.library.track_by_id(track_id)
            if moi is not None:
                self.playback.cap_nhat_track(moi)
        self.nap_lai_danh_sach()

    def sua_thong_tin_bai(self, track_id: int, title: str, artist: str) -> bool:
        """Cap nhat ten bai va nghe si khong mo hop thoai."""
        try:
            moi = self.library.cap_nhat_thong_tin(track_id, title, artist)
        except ValueError:
            return False
        if moi is None:
            return False
        self.playback.cap_nhat_track(moi)
        self.nap_lai_danh_sach()
        return True

    def _on_sua_bai(self, track_id: int) -> None:
        track = self.library.track_by_id(track_id)
        if track is None:
            return
        hop = QDialog(self)
        hop.setWindowTitle("Sửa thông tin bài hát")
        hop.setMinimumWidth(380)

        o_ten = QLineEdit(track.title)
        o_nghe_si = QLineEdit(track.artist)

        bieu_mau = QFormLayout()
        bieu_mau.setSpacing(SO_DO["le_nho"])
        bieu_mau.addRow("Tên bài:", o_ten)
        bieu_mau.addRow("Nghệ sĩ:", o_nghe_si)

        nut_hop = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        nut_hop.button(QDialogButtonBox.StandardButton.Save).setText("Lưu")
        nut_hop.button(QDialogButtonBox.StandardButton.Cancel).setText("Huỷ")
        nut_hop.accepted.connect(hop.accept)
        nut_hop.rejected.connect(hop.reject)

        cot = QVBoxLayout(hop)
        cot.setContentsMargins(
            SO_DO["le_lon"], SO_DO["le_lon"], SO_DO["le_lon"], SO_DO["le_lon"]
        )
        cot.setSpacing(SO_DO["le"])
        cot.addLayout(bieu_mau)
        cot.addWidget(nut_hop)

        if hop.exec() == QDialog.DialogCode.Accepted:
            self.sua_thong_tin_bai(track_id, o_ten.text(), o_nghe_si.text())

    def _on_mo_thu_muc(self, track_id: int) -> None:
        track = self.library.track_by_id(track_id)
        if track is None:
            return
        tep = (self.library.paths.music_dir / track.file_path).resolve()
        if sys.platform == "win32" and tep.exists():
            subprocess.Popen(["explorer", f"/select,{tep}"])
            return
        thu_muc = tep.parent if tep.parent.exists() else self.library.paths.music_dir
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(thu_muc)))

    def loi_xac_nhan_xoa(self, ids: list) -> str:
        """Chu trong hop xac nhan xoa bai."""
        if len(ids) == 1:
            track = self.library.track_by_id(ids[0])
            ten = f"“{track.title}”" if track else "bài này"
            return (
                f"Xoá {ten} khỏi thư viện?\n\n"
                "File nhạc sẽ bị xoá khỏi ổ đĩa và không khôi phục được."
            )
        return (
            f"Xoá {len(ids)} bài khỏi thư viện?\n\n"
            "Các file nhạc sẽ bị xoá khỏi ổ đĩa và không khôi phục được."
        )

    def _on_yeu_cau_xoa(self, ids: list) -> None:
        from PySide6.QtWidgets import QMessageBox

        if not ids:
            return
        hop = QMessageBox(self)
        hop.setWindowTitle("Xoá khỏi thư viện")
        hop.setText(self.loi_xac_nhan_xoa(ids))
        hop.setIcon(QMessageBox.Icon.Warning)
        hop.setStandardButtons(
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel
        )
        hop.button(QMessageBox.StandardButton.Yes).setText("Xoá")
        hop.button(QMessageBox.StandardButton.Cancel).setText("Huỷ")
        hop.setDefaultButton(QMessageBox.StandardButton.Cancel)
        if hop.exec() == QMessageBox.StandardButton.Yes:
            self.xoa_bai(ids)

    def xoa_bai(self, ids: list) -> None:
        """Xoa that khoi thu vien va hang doi."""
        if not ids:
            return
        id_tap = set(ids)
        dang_phat = self.playback.queue.current
        xoa_dang_phat = dang_phat is not None and dang_phat.id in id_tap
        if xoa_dang_phat:
            self.playback.player.stop()

        for track_id in ids:
            self.library.remove(track_id, delete_file=True)

        self.playback.queue.xoa_theo_ids(id_tap)
        self._cap_nhat_bang_hang_doi()
        if xoa_dang_phat:
            self.thanh_duoi.dat_bai(self.playback.queue.current)

        self._cap_nhat_sidebar_playlist(ep=True)
        self.nap_lai_danh_sach()
        self.trang_tim.lam_moi_da_co()
        self.thu_vien_doi.emit()

    def _con_bai_dang_tai(self) -> bool:
        manager = getattr(self, "download_manager", None)
        if manager is None:
            return False
        from musicplayer.queue_store import TrangThai

        return any(
            m.status in (TrangThai.CHO, TrangThai.DANG_TAI)
            for m in manager.queue_store.tat_ca()
        )

    def _on_loc(self, _chu: str) -> None:
        if self.muc_hien_tai in ("tat_ca", "gan_day"):
            self.nap_lai_danh_sach()

    def _on_o_tim_enter(self) -> None:
        txt = self.o_tim.text().strip()
        if not txt:
            return
        la_url = bool(
            video_id_tu_url(txt)
            or url_danh_sach_tu_text(txt)
            or url_nguon_ngoai_tu_text(txt)
        )
        if la_url or self.muc_hien_tai == "tim":
            self._on_them_nhac()
            self.trang_tim.o_tim.setText(txt)
            self.o_tim.blockSignals(True)
            self.o_tim.clear()
            self.o_tim.blockSignals(False)
            self.trang_tim._on_tim()
            return
        if self.muc_hien_tai not in ("tat_ca", "gan_day"):
            self.doi_muc("tat_ca")

    def _khoa_ngau_nhien(self, track_id: int) -> float:
        khoa = self._khoa_xao_tron.get(track_id)
        if khoa is None:
            khoa = self._rng_xao_tron.random()
            self._khoa_xao_tron[track_id] = khoa
        return khoa

    def xao_tron_lai_danh_sach(self, rng: random.Random | None = None) -> None:
        if rng is not None:
            self._rng_xao_tron = rng
        self._khoa_xao_tron.clear()
        idx = self.hop_sap_xep.findData("ngau_nhien")
        if idx >= 0:
            self.hop_sap_xep.blockSignals(True)
            self.hop_sap_xep.setCurrentIndex(idx)
            self.hop_sap_xep.blockSignals(False)
        self.nap_lai_danh_sach()

    def _sap_xep_tracks(self, tracks: list) -> list:
        khoa = self.hop_sap_xep.currentData()
        if khoa == "ngau_nhien":
            if (
                self.muc_hien_tai == "gan_day"
                or self.smart_playlist_hien_tai is not None
            ):
                return tracks
            return sorted(tracks, key=lambda t: self._khoa_ngau_nhien(t.id))
        if khoa == "ten":
            return sorted(tracks, key=lambda t: strip_accents(t.title))
        if khoa == "nghe_si":
            return sorted(
                tracks,
                key=lambda t: (strip_accents(t.artist), strip_accents(t.title)),
            )
        if khoa == "thoi_luong":
            return sorted(tracks, key=lambda t: t.duration_sec, reverse=True)
        return tracks

    def _tracks_hien_tai(self) -> list:
        chu = self.o_tim.text().strip()
        if self.muc_hien_tai == "gan_day":
            tracks = self.library.recent_tracks()
            if chu:
                khop = {t.id for t in self.library.search(chu)}
                tracks = [t for t in tracks if t.id in khop]
        elif self.playlist_hien_tai_id is not None:
            tracks = self.library.bai_trong_playlist(self.playlist_hien_tai_id)
            if chu:
                khop = {t.id for t in self.library.search(chu)}
                tracks = [t for t in tracks if t.id in khop]
        elif self.smart_playlist_hien_tai is not None:
            if self.smart_playlist_hien_tai == "nghe_nhieu":
                tracks = self.library.smart_nghe_nhieu_nhat()
            elif self.smart_playlist_hien_tai == "moi_them":
                tracks = self.library.smart_moi_them(30)
            else:
                tracks = self.library.smart_chua_nghe()
            if chu:
                khop = {t.id for t in self.library.search(chu)}
                tracks = [t for t in tracks if t.id in khop]
        else:
            tracks = self.library.search(chu) if chu else self.library.all_tracks()

        if self._loc_yeu_thich:
            tracks = [t for t in tracks if t.is_favorite]
        return self._sap_xep_tracks(tracks)

    def _tinh_nghe_nhanh(self, tracks: list) -> list:
        if (
            self.muc_hien_tai != "tat_ca"
            or self.playlist_hien_tai_id is not None
            or self.smart_playlist_hien_tai is not None
            or self._loc_yeu_thich
            or self.o_tim.text().strip()
            or len(tracks) < 12
        ):
            return []
        da_chon: list = []
        id_da_co: set[int] = set()
        nguon = (
            list(self.library.recent_tracks()[:8])
            + [t for t in tracks if t.is_favorite][:8]
            + list(self.library.smart_nghe_nhieu_nhat(8))
        )
        for t in nguon:
            if t.id not in id_da_co:
                id_da_co.add(t.id)
                da_chon.append(t)
                if len(da_chon) >= 8:
                    break
        return da_chon

    def nap_lai_danh_sach(self) -> None:
        if self.muc_hien_tai in ("dang_tai", "tim", "cai_dat"):
            return
        self._dong_bo_pills()
        tracks = self._tracks_hien_tai()
        self._so_bai_hien_tai = len(tracks)
        self.nut_phat_tat_ca.setVisible(len(tracks) > 0)
        self.danh_sach.dat_tracks(tracks)
        dang = self.playback.queue.current
        self.danh_sach.dat_bai_dang_phat(dang.id if dang else None)

        picks = self._tinh_nghe_nhanh(tracks)
        self._co_the_nghe_nhanh = self.khung_nghe_nhanh.cap_nhat(picks)
        self._cap_nhat_hien_nghe_nhanh()

        self._cap_nhat_rong(len(tracks), self.o_tim.text().strip())
        if tracks:
            tong_giay = sum(t.duration_sec for t in tracks)
            self._cap_nhat_tieu_de_trang(
                f"{len(tracks)} bài · {_dinh_dang_tong_thoi_luong(tong_giay)}"
            )
        else:
            self._cap_nhat_tieu_de_trang("")

    def _cap_nhat_rong(self, so_bai: int, chu_loc: str) -> None:
        if so_bai:
            self.chong_danh_sach.setCurrentWidget(self.danh_sach)
            return
        if chu_loc:
            self.rong_thu_vien.dat_chu(
                f"Không có bài nào khớp “{chu_loc}”", "Thử chữ khác"
            )
            self.rong_thu_vien.hien_nut(False)
        elif self._loc_yeu_thich:
            self.rong_thu_vien.dat_chu(
                "Chưa có bài yêu thích nào",
                "Bấm biểu tượng trái tim hoặc chuột phải để thêm vào Yêu thích",
            )
            self.rong_thu_vien.hien_nut(False)
        elif self.playlist_hien_tai_id is not None:
            self.rong_thu_vien.dat_chu(
                "Playlist chưa có bài nào",
                "Kéo bài từ thư viện thả vào playlist ở thanh bên để thêm",
            )
            self.rong_thu_vien.hien_nut(False)
        elif self.smart_playlist_hien_tai is not None:
            self.rong_thu_vien.dat_chu(
                "Danh sách thông minh chưa có bài nào",
                "Nghe thêm nhạc hoặc nhập bài mới để danh sách tự cập nhật",
            )
            self.rong_thu_vien.hien_nut(False)
        else:
            self.rong_thu_vien.dat_chu(
                "Chưa có bài nào", "Thêm bài đầu tiên từ YouTube"
            )
            self.rong_thu_vien.hien_nut(True)
        self.chong_danh_sach.setCurrentWidget(self.rong_thu_vien)

    def xu_ly_phim_tat(self, key: int, modifiers, dang_go_chu: bool = False) -> bool:
        """Xu ly phim tat trong ung dung."""
        co_ctrl = bool(modifiers & Qt.KeyboardModifier.ControlModifier)
        co_shift = bool(modifiers & Qt.KeyboardModifier.ShiftModifier)

        if co_ctrl and key == Qt.Key.Key_F:
            self._bao_dam_man_thu_vien()
            if self.muc_hien_tai not in ("tat_ca", "gan_day"):
                self.doi_muc("tat_ca")
            self.o_tim.setFocus()
            self.o_tim.selectAll()
            return True

        if co_ctrl and key == Qt.Key.Key_N:
            self._on_them_nhac()
            return True

        if co_ctrl and key == Qt.Key.Key_T:
            self._mo_menu_hen_gio()
            return True

        if co_ctrl and key == Qt.Key.Key_L:
            self.chuyen_ngan_phu("loi")
            return True

        if co_ctrl and key == Qt.Key.Key_U:
            self.chuyen_ngan_phu("hang_doi")
            return True

        if co_ctrl and key == Qt.Key.Key_P:
            self.chuyen_che_do_dang_phat()
            return True

        if key == Qt.Key.Key_Escape and self.o_tim.text():
            self.o_tim.clear()
            return True

        if key == Qt.Key.Key_Escape and self.dang_o_man_hinh_dang_phat():
            self.chuyen_che_do_dang_phat(False)
            return True

        if dang_go_chu:
            return False

        if key == Qt.Key.Key_Space and not co_ctrl:
            self.playback.toggle_pause()
            return True

        if co_ctrl and key == Qt.Key.Key_Right:
            self.playback.next()
            return True

        if co_ctrl and key == Qt.Key.Key_Left:
            self.playback.previous()
            return True

        if key == Qt.Key.Key_Right and not co_ctrl:
            self.playback.tua_tuong_doi(15000 if co_shift else 5000)
            return True

        if key == Qt.Key.Key_Left and not co_ctrl:
            self.playback.tua_tuong_doi(-15000 if co_shift else -5000)
            return True

        if co_ctrl and key == Qt.Key.Key_Up:
            moi = self.playback.doi_am_luong_tuong_doi(5)
            self.thanh_duoi.dat_am_luong(moi)
            return True

        if co_ctrl and key == Qt.Key.Key_Down:
            moi = self.playback.doi_am_luong_tuong_doi(-5)
            self.thanh_duoi.dat_am_luong(moi)
            return True

        if key == Qt.Key.Key_M and not co_ctrl:
            self.thanh_duoi._on_bam_loa()
            return True

        return False

    def eventFilter(self, obj, event) -> bool:
        if event.type() == QEvent.Type.KeyPress:
            dang_go = isinstance(obj, QLineEdit)
            if self.xu_ly_phim_tat(event.key(), event.modifiers(), dang_go_chu=dang_go):
                return True
        return super().eventFilter(obj, event)

    def keyPressEvent(self, event) -> None:
        dang_go = isinstance(QApplication.focusWidget(), QLineEdit)
        if self.xu_ly_phim_tat(event.key(), event.modifiers(), dang_go_chu=dang_go):
            event.accept()
            return
        super().keyPressEvent(event)

    def _hien_bai_xem_truoc_len_ui(self, tat_ca: list) -> None:
        gan_day = self.library.recent_tracks(1)
        bai_mau = gan_day[0] if gan_day else tat_ca[0]
        self.thanh_duoi.dat_bai(bai_mau)
        duong_dan = (self.library.paths.music_dir / bai_mau.file_path).resolve()
        self.man_hinh_dang_phat.dat_bai(bai_mau, duong_dan, tu_dong_tai_mang=False)
        self._cap_nhat_mau_tu_bai(bai_mau)
        if bai_mau.duration_sec > 0:
            self.thanh_duoi.dat_thoi_luong(bai_mau.duration_sec * 1000)
        if not self.playback.queue.danh_sach_hang_doi():
            ds_xem = [(i, t) for i, t in enumerate(tat_ca[:40])]
            vt = next((i for i, t in enumerate(tat_ca[:40]) if t.id == bai_mau.id), 0)
            self.man_hinh_dang_phat.bang_sap_phat.dat_hang_doi(ds_xem, vt)

    def dat_config(self, config: dict, paths) -> None:
        self._dang_nap_config = True
        try:
            self._config = config
            self._paths = paths
            self._mau_nhan_tu_dong = bool(config.get("mau_nhan_tu_dong", True))
            self.sidebar.dat_thu_gon(bool(config.get("sidebar_thu_gon", False)))

            bat_luoi = bool(config.get("che_do_luoi", False))
            self.nut_che_do_xem.blockSignals(True)
            self.nut_che_do_xem.setChecked(bat_luoi)
            self.nut_che_do_xem.blockSignals(False)
            self.nut_che_do_xem._cap_nhat_goi_y()
            self.danh_sach.dat_che_do_luoi(bat_luoi)

            tab_luu = config.get("tab_dang_phat", "sap_phat")
            if tab_luu not in ("sap_phat", "loi"):
                tab_luu = "sap_phat"
            self.man_hinh_dang_phat.chuyen_tab(tab_luu)
            self.thanh_tren.dat_tab_dang_phat(tab_luu)

            self.ap_dung_giao_dien()
            if config.get("xao_tron_khi_mo", True):
                self.xao_tron_lai_danh_sach()

            # Phuong an 3: mo thang man hinh Dang phat tran vien khi thu vien da co bai hat.
            tat_ca = self.library.all_tracks()
            if tat_ca:
                if self.playback.queue.current is None:
                    self._hien_bai_xem_truoc_len_ui(tat_ca)
                else:
                    self._cap_nhat_mau_tu_bai(self.playback.queue.current)
                self.chuyen_che_do_dang_phat(True)
            else:
                self.chuyen_che_do_dang_phat(False)
        finally:
            self._dang_nap_config = False

    def khoi_phuc_hinh_hoc_da_luu(self) -> None:
        khoi_phuc_hinh_hoc(self, self.library.load_state().window_geometry)

    def luu_trang_thai(self) -> None:
        """Ghi hinh hoc va cho dang nghe xuong dia."""
        cu = self.library.load_state()
        cu.window_geometry = luu_hinh_hoc(self)
        self.library.save_state(cu)
        self.playback.save_state()

    def closeEvent(self, event) -> None:
        """Bam X la THOAT HAN."""
        self.hen_gio.huy()
        self.trang_tim.dung()
        self.luu_trang_thai()
        event.accept()
        self.yeu_cau_thoat.emit()

    def thu_gon_xuong_khay(self) -> None:
        """An cua so xuong khay he thong va bat MiniOverlay."""
        self.luu_trang_thai()
        self._bao_thu_gon_lan_dau()
        self.setWindowState(self.windowState() & ~Qt.WindowState.WindowMinimized)
        self.hide()
        self.da_thu_gon.emit()

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() != QEvent.Type.WindowStateChange:
            return
        if hasattr(self, "thanh_tren"):
            self.thanh_tren.dat_trang_thai_phong_to(self.isMaximized())
        if not self.isMinimized():
            return
        self.thu_gon_xuong_khay()

    def _bao_thu_gon_lan_dau(self) -> None:
        config = getattr(self, "_config", None)
        if config is None or config.get("da_bao_thu_gon_khay"):
            return
        tren_dia = load_config(self._paths)
        tren_dia["da_bao_thu_gon_khay"] = True
        save_config(self._paths, tren_dia)
        config["da_bao_thu_gon_khay"] = True
        self.can_bao_thu_gon.emit()

    def dat_download_manager(self, manager) -> None:
        self.download_manager = manager
        self.trang_tim.dat_xep_hang(manager.them, manager.them_nhieu)
        manager.hang_doi_doi.connect(self.nap_lai_hang_doi)
        manager.tien_trinh.connect(self.bang_tai.dat_tien_trinh)
        self.bang_tai.yeu_cau_thu_lai.connect(manager.thu_lai)
        self.bang_tai.yeu_cau_xoa.connect(manager.xoa)
        self.bang_tai.yeu_cau_thu_lai_tat_ca.connect(manager.thu_lai_tat_ca_loi)
        self.bang_tai.yeu_cau_xoa_da_xong.connect(manager.xoa_da_xong)
        manager.tai_xong.connect(lambda _: self._hen_nap_lai_sau_tai.start())
        self.bang_tai.yeu_cau_doi_tam_dung.connect(manager.doi_tam_dung)
        manager.tam_dung_thu_cong_doi.connect(self.bang_tai.dat_tam_dung)
        self.bang_tai.dat_tam_dung(manager.dang_tam_dung_thu_cong())
        self.nap_lai_hang_doi()

    def nhap_file_tu_duong_dan(self, duong_dan: list[Path]) -> tuple[int, int]:
        da_nhap, bo_qua = nhap_nhac_cuc_bo(self.library, duong_dan)
        if da_nhap:
            self.nap_lai_danh_sach()
            self.trang_tim.lam_moi_da_co()
            self.thu_vien_doi.emit()
            self.toast.hien(
                f"Đã nhập {da_nhap} bài từ máy"
                + (f" (bỏ qua {bo_qua})" if bo_qua else "")
            )
        return da_nhap, bo_qua

    def _on_chon_nhap_cuc_bo(self) -> None:
        duoi = " ".join(f"*{d}" for d in sorted(DUOI_NHAP))
        files, _ = QFileDialog.getOpenFileNames(
            self, "Chọn file nhạc từ máy", "", f"File nhạc ({duoi})"
        )
        if not files:
            return
        da_nhap, bo_qua = self.nhap_file_tu_duong_dan([Path(f) for f in files])
        self.trang_tim.nhan_trang_thai.setText(
            f"Đã nhập {da_nhap} bài từ máy, bỏ qua {bo_qua} bài trùng/lỗi"
        )

    def dragEnterEvent(self, event) -> None:
        mime = event.mimeData()
        if mime.hasUrls():
            for url in mime.urls():
                if url.isLocalFile():
                    p = Path(url.toLocalFile())
                    if p.is_dir() or p.suffix.lower() in DUOI_NHAP:
                        event.acceptProposedAction()
                        return
        super().dragEnterEvent(event)

    def dropEvent(self, event) -> None:
        mime = event.mimeData()
        if mime.hasUrls():
            duong_dan = [
                Path(u.toLocalFile()) for u in mime.urls() if u.isLocalFile()
            ]
            if duong_dan:
                self.nhap_file_tu_duong_dan(duong_dan)
                event.acceptProposedAction()
                return
        super().dropEvent(event)

    def _thuc_hien_nap_lai_sau_tai(self) -> None:
        self.nap_lai_danh_sach()
        self.trang_tim.lam_moi_da_co()

    def nap_lai_hang_doi(self) -> None:
        manager = getattr(self, "download_manager", None)
        if manager is None:
            return
        from musicplayer.queue_store import TrangThai

        muc = manager.queue_store.tat_ca()
        self.bang_tai.dat_muc(muc)
        so_dang_tai = sum(
            1 for m in muc if m.status in (TrangThai.CHO, TrangThai.DANG_TAI)
        )
        so_loi = sum(1 for m in muc if m.status == TrangThai.THAT_BAI)
        self.sidebar.dat_badge_tai(so_dang_tai, so_loi)
        if self.muc_hien_tai == "dang_tai":
            phan = []
            if so_dang_tai:
                phan.append(f"{so_dang_tai} đang tải/chờ")
            if so_loi:
                phan.append(f"{so_loi} thất bại")
            self._cap_nhat_tieu_de_trang(" · ".join(phan))

    def _on_them_nhac(self) -> None:
        manager = getattr(self, "download_manager", None)
        if manager is not None:
            self.trang_tim.dat_xep_hang(manager.them, manager.them_nhieu)
        self.doi_muc("tim")
        self.trang_tim.o_tim.setFocus()
