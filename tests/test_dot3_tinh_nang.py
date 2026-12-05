import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PySide6.QtCore import QObject, Signal  # noqa: E402

from musicplayer.library import Library, NewTrack  # noqa: E402
from musicplayer.paths import resolve_paths  # noqa: E402
from musicplayer.playback import Playback  # noqa: E402
from musicplayer.queue import Queue  # noqa: E402
from musicplayer.ui.main_window import MainWindow  # noqa: E402
from musicplayer.ui.search_page import SearchPage  # noqa: E402
from musicplayer.ui.sleep_timer import HenGioTat  # noqa: E402


class _PlayerGia(QObject):
    state_changed = Signal(str)
    position_changed = Signal("qlonglong")
    duration_changed = Signal("qlonglong")
    track_finished = Signal()
    error_occurred = Signal(str)

    def __init__(self):
        super().__init__()
        self.state = "stopped"
        self.volume = 80
        self.position_ms = 0
        self.duration_ms = 200_000
        self.lich_su_am_luong: list[int] = []

    def play(self, path):
        self.state = "playing"
        self.state_changed.emit("playing")

    def pause(self):
        self.state = "paused"
        self.state_changed.emit("paused")

    def resume(self):
        self.state = "playing"
        self.state_changed.emit("playing")

    def stop(self):
        self.state = "stopped"
        self.state_changed.emit("stopped")

    def seek(self, ms):
        self.position_ms = int(ms)
        self.position_changed.emit(int(ms))

    def set_volume(self, v):
        self.volume = int(v)
        self.lich_su_am_luong.append(int(v))


def _tao_thu_vien(tmp_path):
    (tmp_path / "data").mkdir(exist_ok=True)
    paths = resolve_paths(tmp_path)
    paths.music_dir.mkdir(parents=True, exist_ok=True)
    lib = Library(paths)
    for i in range(1, 4):
        vid = f"vid0000000{i}"
        (paths.music_dir / f"{vid}.m4a").write_bytes(b"fake")
        lib.add(
            NewTrack(
                video_id=vid,
                title=f"Bai {i}",
                artist=f"Ca si {i}",
                duration_sec=180 + i * 20,
                file_path=f"{vid}.m4a",
                cover_path=None,
                source="search",
            )
        )
    return lib


# --- Sleep Timer (HenGioTat) ------------------------------------------------


def test_hen_gio_dem_nguoc_mo_dan_va_khoi_phuc_am_luong(qapp):
    am_luong = [80]
    da_het = []

    hg = HenGioTat(lay_am_luong=lambda: am_luong[0])
    hg.doi_am_luong_tam.connect(lambda v: am_luong.__setitem__(0, v))
    hg.het_gio.connect(lambda: da_het.append(True))

    hg.dat_phut(1)
    assert hg.dang_bat is True
    assert hg.nhan_con_lai == "1:00"

    # Gia lap con 4 giay -> di qua 3 giay cuoi mo dan -> het gio
    hg._giay_con_lai = 4
    hg._nhip()  # con 3s -> bat dau giam am luong
    assert am_luong[0] < 80
    hg._nhip()  # 2s
    hg._nhip()  # 1s
    hg._nhip()  # 0s -> het gio & khoi phuc am luong goc 80
    assert da_het == [True]
    assert hg.dang_bat is False
    assert am_luong[0] == 80


def test_hen_gio_het_bai_dung_khi_het_bai(qapp):
    da_het = []
    hg = HenGioTat()
    hg.het_gio.connect(lambda: da_het.append(True))

    hg.dat_het_bai()
    assert hg.dang_bat is True
    assert hg.nhan_con_lai == "Hết bài"

    hg.bao_het_bai()
    assert da_het == [True]
    assert hg.dang_bat is False


# --- Custom Playlists (Library + MainWindow) --------------------------------


def test_playlist_crud_va_don_khi_xoa_bai(tmp_path):
    lib = _tao_thu_vien(tmp_path)
    tracks = lib.all_tracks()

    pl = lib.tao_playlist("Nhạc tập trung")
    assert pl.name == "Nhạc tập trung"

    with pytest.raises(ValueError):
        lib.tao_playlist("Nhạc tập trung")

    assert lib.them_vao_playlist(pl.id, [tracks[0].id, tracks[1].id]) == 2
    # Them trung bi bo qua
    assert lib.them_vao_playlist(pl.id, [tracks[0].id]) == 0
    assert [t.id for t in lib.bai_trong_playlist(pl.id)] == [tracks[0].id, tracks[1].id]

    lib.doi_ten_playlist(pl.id, "Chill tối")
    assert lib.danh_sach_playlist()[0].name == "Chill tối"
    assert lib.danh_sach_playlist()[0].so_bai == 2

    # Xoa bai khoi thu vien phai tu go khoi playlist_tracks
    lib.remove(tracks[0].id, delete_file=True)
    assert [t.id for t in lib.bai_trong_playlist(pl.id)] == [tracks[1].id]

    lib.xoa_khoi_playlist(pl.id, [tracks[1].id])
    assert lib.bai_trong_playlist(pl.id) == []

    lib.xoa_playlist(pl.id)
    assert lib.danh_sach_playlist() == []


def test_main_window_playlist_va_tieu_de_dong_va_hen_gio(qtbot, tmp_path):
    lib = _tao_thu_vien(tmp_path)
    tracks = lib.all_tracks()
    player = _PlayerGia()
    pb = Playback(lib, player, Queue(tracks))
    win = MainWindow(lib, pb)
    qtbot.addWidget(win)

    pl = lib.tao_playlist("Code đêm")
    lib.them_vao_playlist(pl.id, [tracks[0].id])
    win.chon_playlist(pl.id)
    assert win.danh_sach.model().rowCount() == 1
    assert win.nhan_tieu_de_trang.text() == "Code đêm"
    assert win.sidebar._nut_playlist[pl.id].isChecked() is True

    # Phat nhac -> tieu de cua so hien ten bai
    pb.play_tracks(tracks, 0)
    assert tracks[0].title in win.windowTitle()

    # Bat hen gio -> tieu de cua so hien dem nguoc & nut hen gio bat
    win.hen_gio.dat_phut(15)
    assert "15:00" in win.windowTitle()
    assert win.thanh_duoi.nut_hen_gio.isChecked() is True

    # Hết giờ -> tam dung nhac
    win.hen_gio._giay_con_lai = 1
    win.hen_gio._nhip()
    assert player.state == "paused"
    assert win.thanh_duoi.nut_hen_gio.isChecked() is False

    # Be rong toi thieu van dam bao <= 683px
    win.show()
    assert win.minimumWidth() <= 683


# --- SearchPage: Dan link video le truc tiep khong ton API ------------------


def test_search_page_dan_link_video_le_xep_thang_khong_goi_api(qtbot, tmp_path):
    lib = _tao_thu_vien(tmp_path)
    da_xep = []
    goi_api = []

    trang = SearchPage(
        lib,
        tao_source=lambda: goi_api.append(True),
        xep_hang=lambda vid, ten: da_xep.append((vid, ten)) or True,
    )
    qtbot.addWidget(trang)

    trang.o_tim.setText("https://youtu.be/dQw4w9WgXcQ")
    with qtbot.waitSignal(trang.da_xep_hang, timeout=1000):
        trang.nut_tim.click()

    assert da_xep == [("dQw4w9WgXcQ", "dQw4w9WgXcQ")]
    assert goi_api == []
    assert trang.o_tim.text() == ""
    trang.close()
