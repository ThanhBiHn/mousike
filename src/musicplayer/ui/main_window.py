from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from musicplayer.config import load_config, save_config
from musicplayer.library import Library
from musicplayer.playback import Playback
from musicplayer.queue import RepeatMode
from musicplayer.ui.covers import BoNhoDemAnhBia
from musicplayer.ui.download_panel import DownloadPanel
from musicplayer.ui.geometry import khoi_phuc_hinh_hoc, luu_hinh_hoc
from musicplayer.ui.player_bar import PlayerBar
from musicplayer.ui.style import sinh_qss
from musicplayer.ui.theme import SO_DO
from musicplayer.ui.track_list import TrackListView

VONG_LAP = [RepeatMode.OFF, RepeatMode.ALL, RepeatMode.ONE]


class MainWindow(QMainWindow):
    """Cua so chinh.

    Chi goi xuong Playback, khong tu dau day lai Queue voi Player - neu tu
    noi, ta se co hai ban logic phat nhac lech nhau.
    """

    can_bao_thu_gon = Signal()

    def __init__(self, library: Library, playback: Playback, parent=None):
        super().__init__(parent)
        self.library = library
        self.playback = playback
        self.muc_hien_tai = "tat_ca"
        self.cache = BoNhoDemAnhBia(library.paths.covers_dir)

        self.setWindowTitle("MusicPlayer")
        self.resize(900, 600)
        self.setStyleSheet(sinh_qss())

        self.sidebar = QListWidget()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(SO_DO["sidebar_rong"])
        for ten_hien, khoa in (
            ("Tất cả bài hát", "tat_ca"),
            ("Nghe gần đây", "gan_day"),
            ("Đang tải", "dang_tai"),
        ):
            muc = QListWidgetItem(ten_hien)
            muc.setData(Qt.ItemDataRole.UserRole, khoa)
            self.sidebar.addItem(muc)
        self.sidebar.setCurrentRow(0)
        self.sidebar.currentItemChanged.connect(self._on_doi_sidebar)

        self.o_tim = QLineEdit()
        self.o_tim.setPlaceholderText("Lọc trong thư viện...")
        self.o_tim.textChanged.connect(self._on_loc)

        self.nut_them = QPushButton("+ Thêm nhạc")
        self.nut_them.clicked.connect(self._on_them_nhac)

        hang_tren = QHBoxLayout()
        hang_tren.addWidget(self.o_tim, 1)
        hang_tren.addWidget(self.nut_them)

        self.danh_sach = TrackListView(self.cache)
        self.danh_sach.yeu_cau_phat.connect(self._on_yeu_cau_phat)

        self.bang_tai = DownloadPanel()
        self.chong = QStackedWidget()
        self.chong.addWidget(self.danh_sach)
        self.chong.addWidget(self.bang_tai)

        giua = QVBoxLayout()
        giua.setContentsMargins(SO_DO["le"], SO_DO["le"], SO_DO["le"], 0)
        giua.setSpacing(SO_DO["le"])
        giua.addLayout(hang_tren)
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
        self.playback.state_changed.connect(self.thanh_duoi.dat_trang_thai)
        self.playback.position_changed.connect(self.thanh_duoi.dat_vi_tri)
        self.playback.duration_changed.connect(self.thanh_duoi.dat_thoi_luong)

        self.thanh_duoi.dat_am_luong(self.playback.volume)
        self._cap_nhat_che_do()
        self.nap_lai_danh_sach()

    def _noi_thanh_duoi(self) -> None:
        self.thanh_duoi.yeu_cau_phat_dung.connect(self.playback.toggle_pause)
        self.thanh_duoi.yeu_cau_bai_sau.connect(self.playback.next)
        self.thanh_duoi.yeu_cau_bai_truoc.connect(self.playback.previous)
        self.thanh_duoi.yeu_cau_tua.connect(self.playback.seek)
        self.thanh_duoi.yeu_cau_am_luong.connect(self.playback.set_volume)
        self.thanh_duoi.yeu_cau_ngau_nhien.connect(self._on_ngau_nhien)
        self.thanh_duoi.yeu_cau_lap.connect(self._on_doi_lap)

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
        self.danh_sach.dat_bai_dang_phat(track.id if track else None)

    def _on_doi_sidebar(self, muc, truoc) -> None:
        if muc is not None:
            self.doi_muc(muc.data(Qt.ItemDataRole.UserRole))

    def doi_muc(self, ten: str) -> None:
        self.muc_hien_tai = ten
        self.chong.setCurrentWidget(
            self.bang_tai if ten == "dang_tai" else self.danh_sach
        )
        # O loc chi loc thu vien, khong loc hang doi tai.
        self.o_tim.setEnabled(ten != "dang_tai")
        self.nap_lai_danh_sach()

    def _on_loc(self, chu: str) -> None:
        self.nap_lai_danh_sach()

    def _tracks_hien_tai(self) -> list:
        chu = self.o_tim.text().strip()
        if self.muc_hien_tai == "gan_day":
            tracks = self.library.recent_tracks()
            if chu:
                khop = {t.id for t in self.library.search(chu)}
                tracks = [t for t in tracks if t.id in khop]
            return tracks
        return self.library.search(chu) if chu else self.library.all_tracks()

    def nap_lai_danh_sach(self) -> None:
        if self.muc_hien_tai == "dang_tai":
            return
        self.danh_sach.dat_tracks(self._tracks_hien_tai())
        dang = self.playback.queue.current
        self.danh_sach.dat_bai_dang_phat(dang.id if dang else None)

    def dat_config(self, config: dict, paths) -> None:
        self._config = config
        self._paths = paths

    def khoi_phuc_hinh_hoc_da_luu(self) -> None:
        khoi_phuc_hinh_hoc(self, self.library.load_state().window_geometry)

    def closeEvent(self, event) -> None:
        """Bam X thi an cua so, khong thoat app.

        hide() mot minh da du de go khoi thanh tac vu va giu nguyen hinh hoc -
        khong can dong cham gi toi co cua so.
        """
        # Ghi hinh hoc truoc, roi de playback.save_state() lam phan con lai.
        # save_state doc window_geometry dang co roi giu nguyen, nen thu tu nay
        # cho ca hai thu deu moi. Chep tay nam truong cua AppState o day se sot
        # ngay khi co ai them truong thu sau.
        cu = self.library.load_state()
        cu.window_geometry = luu_hinh_hoc(self)
        self.library.save_state(cu)
        self.playback.save_state()

        config = getattr(self, "_config", None)
        if config is not None and not config.get("da_bao_thu_gon_khay"):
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

        self.hide()
        event.ignore()

    def dat_download_manager(self, manager) -> None:
        self.download_manager = manager
        manager.hang_doi_doi.connect(self.nap_lai_hang_doi)
        manager.tien_trinh.connect(self.bang_tai.dat_tien_trinh)
        self.bang_tai.yeu_cau_thu_lai.connect(manager.thu_lai)
        self.bang_tai.yeu_cau_xoa.connect(manager.xoa)
        manager.tai_xong.connect(lambda _: self.nap_lai_danh_sach())
        self.nap_lai_hang_doi()

    def nap_lai_hang_doi(self) -> None:
        manager = getattr(self, "download_manager", None)
        if manager is None:
            return
        self.bang_tai.dat_muc(manager.queue_store.tat_ca())

    def _on_them_nhac(self) -> None:
        # Nap muon de cua so mo duoc ke ca khi chua co hop thoai tim kiem.
        from musicplayer.ui.search_dialog import SearchDialog

        manager = getattr(self, "download_manager", None)
        hop = SearchDialog(
            self.library,
            self,
            xep_hang=manager.them if manager is not None else None,
        )
        hop.da_xep_hang.connect(self.nap_lai_hang_doi)
        hop.exec()
