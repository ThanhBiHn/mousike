"""Bo test cho toi uu khoi dong, giao dien anh bia lon (Hero Banner + Album Grid)
va co che tu cap nhat ung dung (app_update).
"""

import os
import subprocess
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QColor, QImage, QPixmap  # noqa: E402
from PySide6.QtWidgets import QListView  # noqa: E402

from musicplayer.app_update import (  # noqa: E402
    ThongTinCapNhat,
    co_ban_moi_hon,
    la_ban_cai_dat,
    phan_tich_release,
    tach_phien_ban,
    tao_script_cap_nhat_portable,
)
from musicplayer.config import load_config  # noqa: E402
from musicplayer.library import Library  # noqa: E402
from musicplayer.paths import resolve_paths  # noqa: E402
from musicplayer.playback import Playback  # noqa: E402
from musicplayer.queue import Queue  # noqa: E402
from musicplayer.ui.covers import BoNhoDemAnhBia  # noqa: E402
from musicplayer.ui.hero_banner import TheNoiBat  # noqa: E402
from musicplayer.ui.main_window import MainWindow  # noqa: E402


class _FakePlayer:
    def __init__(self):
        from PySide6.QtCore import QObject, Signal

        class _Sig(QObject):
            track_finished = Signal()
            position_changed = Signal("qlonglong")
            duration_changed = Signal("qlonglong")
            state_changed = Signal(str)

        self._s = _Sig()
        self.track_finished = self._s.track_finished
        self.position_changed = self._s.position_changed
        self.duration_changed = self._s.duration_changed
        self.state_changed = self._s.state_changed
        self.state = "stopped"
        self.volume = 80
        self.position_ms = 0
        self.duration_ms = 0

    def load(self, path):
        pass

    def play(self):
        self.state = "playing"
        self.state_changed.emit("playing")

    def pause(self):
        self.state = "paused"
        self.state_changed.emit("paused")

    def stop(self):
        self.state = "stopped"
        self.state_changed.emit("stopped")

    def seek(self, ms):
        self.position_ms = ms

    def set_volume(self, vol):
        self.volume = vol


def _tao_anh_bia(duong_dan, mau_hex: str) -> str:
    img = QImage(160, 160, QImage.Format.Format_ARGB32)
    img.fill(QColor(mau_hex))
    img.save(str(duong_dan))
    return str(duong_dan)


def _them_bai(library: Library, vid: str, title: str, artist: str, cover: str | None = None):
    from musicplayer.library import NewTrack

    f = library.paths.music_dir / f"{vid}.m4a"
    f.write_bytes(b"fake")
    tid = library.add(
        NewTrack(
            video_id=vid,
            title=title,
            artist=artist,
            duration_sec=210,
            file_path=f"{vid}.m4a",
            cover_path=cover,
            source="youtube",
        )
    )
    return next(t for t in library.all_tracks() if t.id == tid)


# --- 1. Toi uu khoi dong (lazy imports) -------------------------------------


def test_import_cli_khong_nap_yt_dlp_hay_googleapiclient():
    """Khoi dong app khong duoc keo yt_dlp va googleapiclient vao bo nho."""
    env = dict(os.environ)
    env["PYTHONPATH"] = str(os.path.abspath("src"))
    ket_qua = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import sys, musicplayer.cli, musicplayer.youtube_source; "
                "assert 'yt_dlp' not in sys.modules; "
                "assert 'googleapiclient' not in sys.modules; "
                "print('OK')"
            ),
        ],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "OK" in ket_qua.stdout


def test_tao_youtube_source_khong_goi_build_ngay(tmp_path):
    """Tao YouTubeSource khong duoc cham googleapiclient cho toi khi search()."""
    from musicplayer.youtube_source import YouTubeSource

    src = YouTubeSource("fake-key", tmp_path)
    assert src._youtube_client is None


# --- 2. Tu cap nhat (app_update) --------------------------------------------


def test_so_sanh_phien_ban():
    assert tach_phien_ban("v1.3.0") == (1, 3, 0)
    assert co_ban_moi_hon("1.2.0", "v1.3.0") is True
    assert co_ban_moi_hon("1.3.0", "v1.3.0") is False
    assert co_ban_moi_hon("1.10.0", "1.9.9") is False
    assert co_ban_moi_hon("1.3.0", "1.3.1") is True


def test_phan_tich_release_github():
    payload = {
        "tag_name": "v1.4.0",
        "name": "Mousike v1.4.0",
        "body": "Sua loi va toi uu",
        "html_url": "https://github.com/hungntv210/mousike/releases/tag/v1.4.0",
        "assets": [
            {
                "name": "MousikeSetup.exe",
                "browser_download_url": "https://example.com/MousikeSetup.exe",
                "url": "https://api.github.com/repos/x/y/releases/assets/1",
            },
            {
                "name": "Mousike-1.4.0-portable.zip",
                "browser_download_url": "https://example.com/Mousike-1.4.0-portable.zip",
                "url": "https://api.github.com/repos/x/y/releases/assets/2",
            },
        ],
    }
    tt = phan_tich_release(payload, "1.3.0")
    assert tt is not None
    assert tt.phien_ban == "1.4.0"
    assert tt.ten_file_setup == "MousikeSetup.exe"
    assert tt.ten_file_portable == "Mousike-1.4.0-portable.zip"
    assert phan_tich_release(payload, "1.4.0") is None


def test_nhan_dien_ban_cai_dat_va_script_portable(tmp_path):
    assert la_ban_cai_dat(tmp_path) is False
    (tmp_path / "unins000.exe").write_bytes(b"mz")
    assert la_ban_cai_dat(tmp_path) is True

    script = tao_script_cap_nhat_portable(tmp_path, tmp_path / "extracted", 4321)
    assert "4321" in script
    assert "/XD data music" in script
    assert "/XF config.json" in script
    assert "Mousike.exe" in script


# --- 3. Hero Banner & Album Cover Grid Mode ---------------------------------


def test_hero_banner_ve_duoc_co_va_khong_co_anh_bia(qtbot, tmp_path):
    (tmp_path / "data").mkdir()
    lib = Library(resolve_paths(tmp_path))
    cache = BoNhoDemAnhBia(lib.paths.covers_dir)
    bia = _tao_anh_bia(lib.paths.covers_dir / "hero.png", "#c95b7a")
    t1 = _them_bai(lib, "vid00000001", "Chạy Ngay Đi", "Sơn Tùng M-TP", cover=bia)
    t2 = _them_bai(lib, "vid00000002", "Không Ảnh Bìa", "Nghệ sĩ B", cover=None)

    banner = TheNoiBat(cache)
    banner.resize(620, 104)
    qtbot.addWidget(banner)
    banner.show()

    for track, dang_phat in ((t1, True), (t2, False)):
        banner.dat_bai(track)
        banner.dat_dang_phat(dang_phat)
        pm = QPixmap(banner.size())
        banner.render(pm)
        assert not pm.isNull()


def test_main_window_hero_banner_va_che_do_luoi(qtbot, tmp_path):
    (tmp_path / "data").mkdir()
    paths = resolve_paths(tmp_path)
    lib = Library(paths)
    bia = _tao_anh_bia(paths.covers_dir / "c1.png", "#4f6ef7")
    _them_bai(lib, "vid00000011", "Bài Một", "Nghệ sĩ Một", cover=bia)
    _them_bai(lib, "vid00000012", "Bài Hai", "Nghệ sĩ Hai", cover=bia)

    playback = Playback(lib, _FakePlayer(), Queue(lib.all_tracks()))
    win = MainWindow(lib, playback)
    win.dat_config(load_config(paths), paths)
    qtbot.addWidget(win)
    win.resize(900, 620)
    win.show()

    # Rang buoc minimumWidth <= 683 van duoc giu nguyen
    assert win.minimumWidth() <= 683
    # Hero banner hien khi co bai, khong loc va chieu cao >= 530
    assert win.banner_noi_bat.isVisible()

    # Thu nho xuong 480px -> banner tu dong an de khong chiem cho
    win.resize(700, 480)
    assert not win.banner_noi_bat.isVisible()

    # Phong lai 620px -> banner hien lai; go loc -> an
    win.resize(900, 620)
    assert win.banner_noi_bat.isVisible()
    win.o_tim.setText("Bài Một")
    assert not win.banner_noi_bat.isVisible()
    win.o_tim.clear()
    assert win.banner_noi_bat.isVisible()

    # Chuyen sang che do Luoi anh bia (IconMode) va luu config
    assert not win.danh_sach.dang_che_do_luoi()
    win.nut_che_do_xem.setChecked(True)
    assert win.danh_sach.dang_che_do_luoi()
    assert win.danh_sach.viewMode() == QListView.ViewMode.IconMode
    assert load_config(paths)["che_do_luoi"] is True

    # Ve thu ca cua so o che do luoi khong loi
    pm = QPixmap(win.size())
    win.render(pm)
    assert not pm.isNull()

    # Hien chip cap nhat khi co ban moi
    assert not win.nut_cap_nhat.isVisible()
    win.hien_co_ban_moi(
        ThongTinCapNhat(
            phien_ban="1.9.0",
            ten_ban="Mousike v1.9.0",
            ghi_chu="",
            url_trang="https://example.com",
        )
    )
    assert win.nut_cap_nhat.isVisible()
    assert "1.9.0" in win.nut_cap_nhat.text()
    assert win.trang_cai_dat.nut_cap_nhat_ngay.isVisibleTo(win.trang_cai_dat)
