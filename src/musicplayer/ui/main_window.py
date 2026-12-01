import subprocess
import sys

from PySide6.QtCore import QEvent, QRectF, Qt, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QDialogButtonBox,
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
from musicplayer.metadata import strip_accents
from musicplayer.playback import Playback
from musicplayer.queue import RepeatMode
from musicplayer.ui.covers import BoNhoDemAnhBia
from musicplayer.ui.download_panel import DownloadPanel
from musicplayer.ui.empty_state import TrangThaiRong
from musicplayer.ui.geometry import khoi_phuc_hinh_hoc, luu_hinh_hoc
from musicplayer.ui.hero_banner import TheNoiBat
from musicplayer.ui.icons import font_icon
from musicplayer.ui.icons import nhan as nhan_icon
from musicplayer.ui.logo import icon_app
from musicplayer.ui.motion import NutCoPhanHoi
from musicplayer.ui.player_bar import PlayerBar
from musicplayer.ui.search_page import SearchPage
from musicplayer.ui.settings_page import SettingsPage
from musicplayer.ui.sidebar import Sidebar
from musicplayer.ui.sleep_timer import HenGioTat
from musicplayer.ui.style import sinh_qss
from musicplayer.ui.theme import MAU, SO_DO
from musicplayer.ui.track_list import TrackListView
from musicplayer.ui.vector_icons import ve_icon_vector
from musicplayer.ui.win_chrome import ap_dung_thanh_tieu_de_toi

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
    ("ten", "Tên A–Z"),
    ("nghe_si", "Nghệ sĩ"),
    ("thoi_luong", "Thời lượng"),
)


def _dinh_dang_tong_thoi_luong(tong_giay: int) -> str:
    tong_phut = max(0, int(tong_giay)) // 60
    gio, phut = divmod(tong_phut, 60)
    if gio:
        return f"{gio} giờ {phut} phút"
    return f"{phut} phút"


def _icon_tim_kiem() -> QIcon:
    pm = QPixmap(16, 16)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QColor(MAU["chu_mo"]))
    p.setFont(font_icon(10))
    p.drawText(pm.rect(), Qt.AlignmentFlag.AlignCenter, nhan_icon("tim_kiem"))
    p.end()
    return QIcon(pm)


class _NutCheDoXem(NutCoPhanHoi):
    """Nut chuyen che do Danh sach <-> Luoi anh bia voi icon vector sac net."""

    def __init__(self, parent=None):
        super().__init__("", parent)
        self.setObjectName("nut_loc_nho")
        self.setCheckable(True)
        self.setFixedSize(30, 30)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self._cap_nhat_goi_y()
        self.toggled.connect(lambda _: self._cap_nhat_goi_y())

    def _cap_nhat_goi_y(self) -> None:
        self.setToolTip(
            "Chuyển sang chế độ danh sách"
            if self.isChecked()
            else "Chuyển sang lưới ảnh bìa"
        )
        self.update()

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        mau = QColor(MAU["nhan_sang"] if self.isChecked() else MAU["chu_vua"])
        ten_icon = "danh_sach" if self.isChecked() else "luoi"
        ve_icon_vector(p, ten_icon, QRectF(self.rect()), mau, co=14.0)
        p.end()


class MainWindow(QMainWindow):
    """Cua so chinh.

    Chi goi xuong Playback, khong tu dau day lai Queue voi Player - neu tu
    noi, ta se co hai ban logic phat nhac lech nhau.
    """

    can_bao_thu_gon = Signal()
    da_thu_gon = Signal()
    da_hien_lai = Signal()
    # Bam X la thoat han. Cua so khong tu goi app.quit() - cli noi tin hieu
    # nay vao cho don dep chung, cung cho ma muc Thoat cua khay di qua.
    yeu_cau_thoat = Signal()
    # Phat ra khi thu vien thay doi (xoa bai, don thu vien, doi thu muc) de
    # cap nhat TapVideoDaCo cho LocalServer/extension.
    thu_vien_doi = Signal()

    def __init__(self, library: Library, playback: Playback, parent=None):
        super().__init__(parent)
        self.library = library
        self.playback = playback
        self.muc_hien_tai = "tat_ca"
        self.playlist_hien_tai_id: int | None = None
        self.cache = BoNhoDemAnhBia(library.paths.covers_dir)
        self._da_ap_chrome_toi = False
        self._so_bai_hien_tai = 0

        self.setWindowTitle("Mousike")
        self.setWindowIcon(icon_app())
        self.resize(900, 600)
        self.setStyleSheet(sinh_qss())

        self.sidebar = Sidebar(self.cache)
        self.sidebar.da_chon.connect(self.doi_muc)

        self.nhan_tieu_de_trang = QLabel(TIEU_DE_MUC["tat_ca"])
        self.nhan_tieu_de_trang.setObjectName("tieu_de_trang")
        self.nhan_thong_ke_trang = QLabel("")
        self.nhan_thong_ke_trang.setObjectName("thong_ke_trang")
        self.nhan_thong_ke_trang.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom
        )
        self.nhan_thong_ke_trang.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )

        self.nut_cap_nhat = NutCoPhanHoi("")
        self.nut_cap_nhat.setObjectName("nut_loc_nho")
        self.nut_cap_nhat.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_cap_nhat.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.nut_cap_nhat.setSizePolicy(
            QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed
        )
        self.nut_cap_nhat.setVisible(False)
        self.nut_cap_nhat.clicked.connect(lambda: self.doi_muc("cai_dat"))

        self.nut_playlist = NutCoPhanHoi("Playlist ▾")
        self.nut_playlist.setObjectName("nut_loc_nho")
        self.nut_playlist.setCheckable(True)
        self.nut_playlist.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_playlist.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.nut_playlist.setSizePolicy(
            QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed
        )
        self.nut_playlist.clicked.connect(self._mo_menu_playlist)

        self.nut_loc_yeu_thich = NutCoPhanHoi("★ Yêu thích")
        self.nut_loc_yeu_thich.setObjectName("nut_loc_nho")
        self.nut_loc_yeu_thich.setCheckable(True)
        self.nut_loc_yeu_thich.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_loc_yeu_thich.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.nut_loc_yeu_thich.setSizePolicy(
            QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed
        )
        self.nut_loc_yeu_thich.toggled.connect(lambda _: self.nap_lai_danh_sach())

        self.hop_sap_xep = QComboBox()
        self.hop_sap_xep.setCursor(Qt.CursorShape.PointingHandCursor)
        self.hop_sap_xep.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.hop_sap_xep.setSizePolicy(
            QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed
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
        hang_tieu_de.addWidget(self.nhan_thong_ke_trang, 1)
        hang_tieu_de.addWidget(self.nut_cap_nhat)
        hang_tieu_de.addWidget(self.nut_playlist)
        hang_tieu_de.addWidget(self.nut_loc_yeu_thich)
        hang_tieu_de.addWidget(self.hop_sap_xep)

        self.o_tim = QLineEdit()
        self.o_tim.setPlaceholderText("Lọc trong thư viện... (Ctrl+F)")
        self.o_tim.setClearButtonEnabled(True)
        self.o_tim.addAction(_icon_tim_kiem(), QLineEdit.ActionPosition.LeadingPosition)
        self.o_tim.textChanged.connect(self._on_loc)
        self.o_tim.installEventFilter(self)

        self.nut_them = NutCoPhanHoi("Thêm nhạc")
        self.nut_them.setObjectName("nut_chinh")
        self.nut_them.setCursor(Qt.CursorShape.PointingHandCursor)
        # An o loc di thi nut tro thanh muc duy nhat trong hang, va layout
        # gian no ra het chieu ngang. Fixed de no giu dung be rong cua minh.
        self.nut_them.setSizePolicy(
            QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed
        )
        self.nut_them.clicked.connect(self._on_them_nhac)

        hang_tren = QHBoxLayout()
        hang_tren.setSpacing(SO_DO["le_nho"])
        # He so 100 va 1: khi o loc hien, no chiem gan het cho; khi no an di,
        # khoang dem hut het phan trong va nut van nam sat ben phai. Khong co
        # khoang dem thi nut troi vao giua man hinh.
        hang_tren.addWidget(self.o_tim, 100)
        hang_tren.addStretch(1)
        hang_tren.addWidget(self.nut_che_do_xem)
        hang_tren.addWidget(self.nut_them)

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
        self.chong_danh_sach.addWidget(self.danh_sach)
        self.chong_danh_sach.addWidget(self.rong_thu_vien)

        self.banner_noi_bat = TheNoiBat(self.cache)
        self.banner_noi_bat.yeu_cau_phat_dung.connect(self._on_banner_phat_dung)
        self.banner_noi_bat.setVisible(False)

        self.bang_tai = DownloadPanel()
        self.trang_tim = SearchPage(library)
        self.trang_tim.da_xep_hang.connect(self.nap_lai_hang_doi)

        self.trang_cai_dat = SettingsPage(library)
        self.trang_cai_dat.dat_nguon_chan(
            dang_phat=lambda: self.playback.player.state == "playing",
            dang_tai=self._con_bai_dang_tai,
        )
        self.trang_cai_dat.da_doi_thu_muc.connect(self._on_thu_vien_doi_ngoai)
        self.trang_cai_dat.da_don_thu_vien.connect(self._on_thu_vien_doi_ngoai)
        self.trang_cai_dat.tim_thay_cap_nhat.connect(self.hien_co_ban_moi)
        self.trang_cai_dat.yeu_cau_thoat_de_cap_nhat.connect(self.yeu_cau_thoat.emit)

        self.chong = QStackedWidget()
        self.chong.addWidget(self.chong_danh_sach)
        self.chong.addWidget(self.bang_tai)
        self.chong.addWidget(self.trang_tim)
        self.chong.addWidget(self.trang_cai_dat)

        giua = QVBoxLayout()
        giua.setContentsMargins(SO_DO["le_lon"], SO_DO["le"], SO_DO["le_lon"], 0)
        giua.setSpacing(SO_DO["le"])
        giua.addLayout(hang_tieu_de)
        giua.addLayout(hang_tren)
        giua.addWidget(self.banner_noi_bat)
        giua.addWidget(self.chong, 1)

        tren = QHBoxLayout()
        tren.setContentsMargins(0, 0, 0, 0)
        tren.setSpacing(0)
        tren.addWidget(self.sidebar)
        khung_giua = QWidget()
        khung_giua.setLayout(giua)
        tren.addWidget(khung_giua, 1)

        self.thanh_duoi = PlayerBar(self.cache)
        self._noi_thanh_duoi()

        self.hen_gio = HenGioTat(lay_am_luong=lambda: self.playback.volume, parent=self)
        self.hen_gio.con_lai_doi.connect(self._on_hen_gio_cap_nhat)
        self.hen_gio.trang_thai_doi.connect(
            lambda bat: self._on_hen_gio_cap_nhat(self.hen_gio.nhan_con_lai)
        )
        self.hen_gio.doi_am_luong_tam.connect(self.playback.player.set_volume)
        self.hen_gio.het_gio.connect(self._on_hen_gio_het)
        self.playback.player.track_finished.connect(self.hen_gio.bao_het_bai)

        goc = QVBoxLayout()
        goc.setContentsMargins(0, 0, 0, 0)
        goc.setSpacing(0)
        khung_tren = QWidget()
        khung_tren.setLayout(tren)
        goc.addWidget(khung_tren, 1)
        goc.addWidget(self.thanh_duoi)

        trung_tam = QWidget()
        trung_tam.setLayout(goc)
        self.setCentralWidget(trung_tam)

        self.playback.track_changed.connect(self._on_doi_bai)
        self.playback.state_changed.connect(self._on_doi_trang_thai)
        self.playback.position_changed.connect(self.thanh_duoi.dat_vi_tri)
        self.playback.duration_changed.connect(self.thanh_duoi.dat_thoi_luong)

        self.thanh_duoi.dat_am_luong(self.playback.volume)
        self._cap_nhat_che_do()
        self._dong_bo_bai_khoi_phuc()
        self.nap_lai_danh_sach()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if not self._da_ap_chrome_toi:
            self._da_ap_chrome_toi = True
            ap_dung_thanh_tieu_de_toi(self)
        self.da_hien_lai.emit()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._cap_nhat_hien_banner()

    def hien_co_ban_moi(self, thong_tin) -> None:
        if thong_tin is None:
            self.nut_cap_nhat.setVisible(False)
            return
        self.nut_cap_nhat.setText(f"↑ v{thong_tin.phien_ban}")
        self.nut_cap_nhat.setToolTip(
            f"Đã có Mousike v{thong_tin.phien_ban} — bấm để cập nhật"
        )
        self.nut_cap_nhat.setVisible(True)
        self.trang_cai_dat.dat_thong_tin_cap_nhat(thong_tin)

    def _on_doi_che_do_xem(self, bat_luoi: bool) -> None:
        self.danh_sach.dat_che_do_luoi(bat_luoi)
        paths = getattr(self, "_paths", None)
        if paths is not None:
            ghi_khoa(paths, "che_do_luoi", bool(bat_luoi))

    def _on_banner_phat_dung(self) -> None:
        if self.playback.queue.current is not None:
            self.playback.toggle_pause()
            return
        tracks = self._tracks_hien_tai()
        if tracks:
            self.playback.play_tracks(tracks, 0)

    def _cap_nhat_hien_banner(self) -> None:
        nen_hien = (
            self.muc_hien_tai == "tat_ca"
            and self._so_bai_hien_tai > 0
            and not self.o_tim.text().strip()
            and self.height() >= 530
        )
        self.banner_noi_bat.setVisible(nen_hien)

    def _noi_thanh_duoi(self) -> None:
        self.thanh_duoi.yeu_cau_phat_dung.connect(self.playback.toggle_pause)
        self.thanh_duoi.yeu_cau_bai_sau.connect(self.playback.next)
        self.thanh_duoi.yeu_cau_bai_truoc.connect(self.playback.previous)
        self.thanh_duoi.yeu_cau_tua.connect(self.playback.seek)
        self.thanh_duoi.yeu_cau_am_luong.connect(self.playback.set_volume)
        self.thanh_duoi.yeu_cau_ngau_nhien.connect(self._on_ngau_nhien)
        self.thanh_duoi.yeu_cau_lap.connect(self._on_doi_lap)
        self.thanh_duoi.yeu_cau_hen_gio.connect(self._mo_menu_hen_gio)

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
        self.sidebar.dat_trang_thai_phat(dang_chay)
        self.banner_noi_bat.dat_dang_phat(dang_chay)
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
        """Hien bai dang nghe va vi tri da khoi phuc len PlayerBar luc mo cua so.

        restore_state() chay truoc khi MainWindow duoc dung nen cua so khong
        nhan duoc track_changed luc khoi dong.
        """
        dang = self.playback.queue.current
        if dang is None:
            return
        self.thanh_duoi.dat_bai(dang)
        self.sidebar.dat_bai_dang_phat(dang)
        self.banner_noi_bat.dat_bai(dang)
        dang_chay = self.playback.player.state == "playing"
        self.sidebar.dat_trang_thai_phat(dang_chay)
        self.banner_noi_bat.dat_dang_phat(dang_chay)
        if dang.duration_sec > 0:
            self.thanh_duoi.dat_thoi_luong(dang.duration_sec * 1000)
        vi_tri = self.playback.vi_tri_khoi_phuc_ms
        if vi_tri > 0:
            self.thanh_duoi.dat_vi_tri(vi_tri)

    def _on_thu_vien_doi_ngoai(self) -> None:
        self.nap_lai_danh_sach()
        self.trang_tim.lam_moi_da_co()
        self.thu_vien_doi.emit()

    def _on_yeu_cau_phat(self, dong: int) -> None:
        """Danh sach dang hien tro thanh hang doi.

        Khong duoc noi thang vao playback.play_index: chi so DONG tren man hinh
        khong phai chi so trong HANG DOI. Loc thu vien con mot bai roi bam dup
        dong 0 se phat bai dau cua ca thu vien, va bai vua tai ve thi khong co
        trong hang doi cu nen bam cung khong ra.
        """
        self.playback.play_tracks(self._tracks_hien_tai(), dong)

    def _on_doi_bai(self, track) -> None:
        self.thanh_duoi.dat_bai(track)
        self.sidebar.dat_bai_dang_phat(track)
        self.banner_noi_bat.dat_bai(track)
        self.danh_sach.dat_bai_dang_phat(track.id if track else None)
        self._cap_nhat_tieu_de_cua_so()

    def _ten_playlist_hien_tai(self) -> str | None:
        if self.playlist_hien_tai_id is None:
            return None
        for pl in self.library.danh_sach_playlist():
            if pl.id == self.playlist_hien_tai_id:
                return pl.name
        self.playlist_hien_tai_id = None
        return None

    def _cap_nhat_tieu_de_trang(self, thong_ke: str = "") -> None:
        ten_pl = (
            self._ten_playlist_hien_tai() if self.muc_hien_tai == "tat_ca" else None
        )
        tieu_de = ten_pl or TIEU_DE_MUC.get(self.muc_hien_tai, "Mousike")
        self.nhan_tieu_de_trang.setText(tieu_de)
        self.nhan_thong_ke_trang.setText(thong_ke)
        self.nut_playlist.blockSignals(True)
        self.nut_playlist.setChecked(ten_pl is not None)
        self.nut_playlist.setText(f"{ten_pl} ▾" if ten_pl else "Playlist ▾")
        self.nut_playlist.blockSignals(False)

    def chon_playlist(self, playlist_id: int | None) -> None:
        self.playlist_hien_tai_id = playlist_id
        self.danh_sach.dat_nguon_playlist(
            self.library.danh_sach_playlist, playlist_id is not None
        )
        self.nap_lai_danh_sach()

    def tao_menu_playlist(self) -> QMenu:
        menu = QMenu(self)
        tat_ca = menu.addAction("Tất cả thư viện")
        tat_ca.triggered.connect(lambda: self.chon_playlist(None))
        cac_pl = self.library.danh_sach_playlist()
        if cac_pl:
            menu.addSeparator()
            for pl in cac_pl:
                dau = "● " if pl.id == self.playlist_hien_tai_id else ""
                muc = menu.addAction(f"{dau}{pl.name} ({pl.so_bai})")
                muc.triggered.connect(
                    lambda _=False, pid=pl.id: self.chon_playlist(pid)
                )
        menu.addSeparator()
        tao = menu.addAction("＋ Tạo playlist mới...")
        tao.triggered.connect(lambda: self._on_tao_playlist_voi_bai([]))
        if self.playlist_hien_tai_id is not None:
            doi_ten = menu.addAction("Đổi tên playlist này...")
            doi_ten.triggered.connect(self._on_doi_ten_playlist_hien_tai)
            xoa = menu.addAction("Xoá playlist này")
            xoa.triggered.connect(self._on_xoa_playlist_hien_tai)
        return menu

    def _mo_menu_playlist(self) -> None:
        self.nut_playlist.setChecked(self.playlist_hien_tai_id is not None)
        menu = self.tao_menu_playlist()
        vi_tri = self.nut_playlist.mapToGlobal(self.nut_playlist.rect().bottomLeft())
        menu.exec(vi_tri)

    def _on_them_vao_playlist(self, playlist_id: int, track_ids: list[int]) -> None:
        so = self.library.them_vao_playlist(playlist_id, track_ids)
        if so:
            self.nhan_thong_ke_trang.setText(f"Đã thêm {so} bài vào playlist")

    def _on_tao_playlist_voi_bai(self, track_ids: list[int]) -> None:
        ten, ok = QInputDialog.getText(
            self, "Tạo playlist mới", "Tên playlist:"
        )
        if not ok or not ten.strip():
            return
        try:
            pl = self.library.tao_playlist(ten)
        except ValueError:
            return
        if track_ids:
            self.library.them_vao_playlist(pl.id, track_ids)
        self.chon_playlist(pl.id)

    def _on_go_khoi_playlist(self, track_ids: list[int]) -> None:
        if self.playlist_hien_tai_id is None:
            return
        self.library.xoa_khoi_playlist(self.playlist_hien_tai_id, track_ids)
        self.nap_lai_danh_sach()

    def _on_doi_ten_playlist_hien_tai(self) -> None:
        if self.playlist_hien_tai_id is None:
            return
        ten_cu = self._ten_playlist_hien_tai() or ""
        ten_moi, ok = QInputDialog.getText(
            self, "Đổi tên playlist", "Tên mới:", text=ten_cu
        )
        if not ok or not ten_moi.strip():
            return
        try:
            self.library.doi_ten_playlist(self.playlist_hien_tai_id, ten_moi)
        except ValueError:
            return
        self.nap_lai_danh_sach()

    def _on_xoa_playlist_hien_tai(self) -> None:
        if self.playlist_hien_tai_id is None:
            return
        self.library.xoa_playlist(self.playlist_hien_tai_id)
        self.chon_playlist(None)

    def doi_muc(self, ten: str) -> None:
        self.muc_hien_tai = ten
        if ten != "tat_ca":
            self.playlist_hien_tai_id = None
            self.danh_sach.dat_nguon_playlist(self.library.danh_sach_playlist, False)
        if ten == "dang_tai":
            self.chong.setCurrentWidget(self.bang_tai)
        elif ten == "tim":
            self.chong.setCurrentWidget(self.trang_tim)
        elif ten == "cai_dat":
            self.chong.setCurrentWidget(self.trang_cai_dat)
            self.trang_cai_dat.nap_lai_dung_luong()
        else:
            self.chong.setCurrentWidget(self.chong_danh_sach)

        if ten == "tim":
            self.sidebar.bo_chon_het()
        else:
            self.sidebar.chon(ten)

        # O loc chi loc thu vien. Truoc ban nay no van HIEN o trang Dang tai,
        # noi no khong lam gi ca - chi bi lam mo di.
        o_thu_vien = ten in ("tat_ca", "gan_day")
        self.o_tim.setVisible(o_thu_vien)
        self.nut_playlist.setVisible(ten == "tat_ca")
        self.nut_loc_yeu_thich.setVisible(o_thu_vien)
        self.hop_sap_xep.setVisible(o_thu_vien)
        self.nut_che_do_xem.setVisible(o_thu_vien)
        self.nut_them.setVisible(ten not in ("tim", "cai_dat"))
        self._cap_nhat_tieu_de_trang("")
        if ten == "dang_tai":
            self.nap_lai_hang_doi()
        self.nap_lai_danh_sach()
        self._cap_nhat_hien_banner()

    def _on_phat_tiep(self, tracks: list) -> None:
        so = self.playback.chen_ke_tiep(tracks)
        if so:
            self.nhan_thong_ke_trang.setText(f"Đã xếp {so} bài phát tiếp theo")

    def _on_them_cuoi(self, tracks: list) -> None:
        so = self.playback.them_vao_cuoi(tracks)
        if so:
            self.nhan_thong_ke_trang.setText(f"Đã thêm {so} bài vào cuối hàng đợi")

    def _on_doi_yeu_thich(self, ids: list[int], yeu_thich: bool) -> None:
        for track_id in ids:
            self.library.dat_yeu_thich(track_id, yeu_thich)
            moi = self.library.track_by_id(track_id)
            if moi is not None:
                self.playback.cap_nhat_track(moi)
        self.nap_lai_danh_sach()

    def sua_thong_tin_bai(self, track_id: int, title: str, artist: str) -> bool:
        """Cap nhat ten bai va nghe si khong mo hop thoai (dung cho ca UI va test)."""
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
        cot.setContentsMargins(SO_DO["le_lon"], SO_DO["le_lon"], SO_DO["le_lon"], SO_DO["le_lon"])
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
        """Chu trong hop xac nhan. Tach rieng de test doc duoc ma khong phai
        mo hop thoai that - hop thoai that chan luong va test se treo."""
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
        # Mac dinh la Huy: bam Enter theo phan xa thi khong mat gi.
        hop.setDefaultButton(QMessageBox.StandardButton.Cancel)
        if hop.exec() == QMessageBox.StandardButton.Yes:
            self.xoa_bai(ids)

    def xoa_bai(self, ids: list) -> None:
        """Xoa that, khong hoi lai. Hop xac nhan nam o _on_yeu_cau_xoa."""
        if not ids:
            return
        id_tap = set(ids)
        dang_phat = self.playback.queue.current
        xoa_dang_phat = dang_phat is not None and dang_phat.id in id_tap
        if xoa_dang_phat:
            # Windows khoa file dang mo: unlink that bai IM LANG, ban ghi bien
            # mat ma file van nam do, va nut Don se nhap lai chinh bai do.
            self.playback.player.stop()

        for track_id in ids:
            self.library.remove(track_id, delete_file=True)

        self.playback.queue.xoa_theo_ids(id_tap)
        if xoa_dang_phat:
            self.thanh_duoi.dat_bai(self.playback.queue.current)
            self.sidebar.dat_bai_dang_phat(self.playback.queue.current)
            self.banner_noi_bat.dat_bai(self.playback.queue.current)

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

    def _on_loc(self, chu: str) -> None:
        self.nap_lai_danh_sach()

    def _sap_xep_tracks(self, tracks: list) -> list:
        khoa = self.hop_sap_xep.currentData()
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
        else:
            tracks = self.library.search(chu) if chu else self.library.all_tracks()

        if self.nut_loc_yeu_thich.isChecked():
            tracks = [t for t in tracks if t.is_favorite]
        return self._sap_xep_tracks(tracks)

    def nap_lai_danh_sach(self) -> None:
        if self.muc_hien_tai in ("dang_tai", "tim", "cai_dat"):
            return
        tracks = self._tracks_hien_tai()
        self._so_bai_hien_tai = len(tracks)
        self.danh_sach.dat_tracks(tracks)
        dang = self.playback.queue.current
        self.danh_sach.dat_bai_dang_phat(dang.id if dang else None)
        self.banner_noi_bat.dat_bai(dang or (tracks[0] if tracks else None))
        self._cap_nhat_hien_banner()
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
            # Bam "Them nhac" o day la vo nghia: van de la chu dang loc, khong
            # phai thu vien trong.
            self.rong_thu_vien.hien_nut(False)
        elif self.nut_loc_yeu_thich.isChecked():
            self.rong_thu_vien.dat_chu(
                "Chưa có bài yêu thích nào",
                "Chuột phải vào bài hát rồi chọn “Thêm vào Yêu thích”",
            )
            self.rong_thu_vien.hien_nut(False)
        elif self.playlist_hien_tai_id is not None:
            self.rong_thu_vien.dat_chu(
                "Playlist chưa có bài nào",
                "Chuột phải vào bài hát trong thư viện để thêm vào playlist này",
            )
            self.rong_thu_vien.hien_nut(False)
        else:
            self.rong_thu_vien.dat_chu(
                "Chưa có bài nào", "Thêm bài đầu tiên từ YouTube"
            )
            self.rong_thu_vien.hien_nut(True)
        self.chong_danh_sach.setCurrentWidget(self.rong_thu_vien)

    def xu_ly_phim_tat(self, key: int, modifiers, dang_go_chu: bool = False) -> bool:
        """Xu ly phim tat trong ung dung. Tra True neu da xu ly.

        Khi con tro dang nam trong o nhap chu (QLineEdit), chi cho phep cac to
        hop Ctrl+F, Ctrl+N, Ctrl+T va Escape - khong bao gio chan Space, M hay mui ten.
        """
        co_ctrl = bool(modifiers & Qt.KeyboardModifier.ControlModifier)
        co_shift = bool(modifiers & Qt.KeyboardModifier.ShiftModifier)

        if co_ctrl and key == Qt.Key.Key_F:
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

        if key == Qt.Key.Key_Escape and self.o_tim.text():
            self.o_tim.clear()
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

    def dat_config(self, config: dict, paths) -> None:
        self._config = config
        self._paths = paths
        bat_luoi = bool(config.get("che_do_luoi", False))
        self.nut_che_do_xem.blockSignals(True)
        self.nut_che_do_xem.setChecked(bat_luoi)
        self.nut_che_do_xem.blockSignals(False)
        self.nut_che_do_xem._cap_nhat_goi_y()
        self.danh_sach.dat_che_do_luoi(bat_luoi)

    def khoi_phuc_hinh_hoc_da_luu(self) -> None:
        khoi_phuc_hinh_hoc(self, self.library.load_state().window_geometry)

    def luu_trang_thai(self) -> None:
        """Ghi hinh hoc va cho dang nghe xuong dia."""
        # Ghi hinh hoc truoc, roi de playback.save_state() lam phan con lai.
        # save_state doc window_geometry dang co roi giu nguyen, nen thu tu nay
        # cho ca hai thu deu moi. Chep tay nam truong cua AppState o day se sot
        # ngay khi co ai them truong thu sau.
        cu = self.library.load_state()
        cu.window_geometry = luu_hinh_hoc(self)
        self.library.save_state(cu)
        self.playback.save_state()

    def closeEvent(self, event) -> None:
        """Bam X la THOAT HAN.

        Truoc day X chi an cua so di. Doi vai: X thoat, nut thu nho moi la thu
        ve khay.

        Van luu trang thai truoc khi thoat - thoat ma mat cho dang nghe thi te
        hon truoc.
        """
        self.hen_gio.huy()
        self.luu_trang_thai()
        event.accept()
        self.yeu_cau_thoat.emit()

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() != QEvent.Type.WindowStateChange:
            return
        if not self.isMinimized():
            return

        self.luu_trang_thai()
        self._bao_thu_gon_lan_dau()
        # Go co thu nho TRUOC khi an. hide() luc dang thu nho thi lan sau
        # show() cua so hien lai VAN o trang thai thu nho - trong nhu bam vao
        # icon khay ma khong co gi xay ra.
        self.setWindowState(self.windowState() & ~Qt.WindowState.WindowMinimized)
        self.hide()
        self.da_thu_gon.emit()

    def _bao_thu_gon_lan_dau(self) -> None:
        config = getattr(self, "_config", None)
        if config is None or config.get("da_bao_thu_gon_khay"):
            return
        # Doc lai tu dia roi moi ghi, KHONG ghi de bang cai dict dang giu.
        # Dict nay nap tu luc khoi dong app; tu do toi gio da co nguoi khac
        # ghi vao config - lay_token() sinh server_token ngay sau do la mot.
        # Ghi de bang ban cu la xoa sach token, va loi lo ra tan lan mo app
        # sau voi thong bao "Token sai" chang chi vao dau ca.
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
        manager.tai_xong.connect(lambda _: self.nap_lai_danh_sach())
        # Bai vua tai xong phai chuyen nhan "Da co" ngay tren trang tim kiem.
        manager.tai_xong.connect(lambda _: self.trang_tim.lam_moi_da_co())
        self.nap_lai_hang_doi()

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
        self.trang_tim.dat_xep_hang(
            manager.them if manager is not None else None,
            manager.them_nhieu if manager is not None else None,
        )
        self.doi_muc("tim")
        self.trang_tim.o_tim.setFocus()
