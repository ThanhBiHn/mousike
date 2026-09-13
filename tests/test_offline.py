"""Chung minh phan thu vien khong can mang.

Ke hoach yeu cau "rut mang roi chay lai list va find". Chan thang socket con
chac chan hon rut day: bat ky no luc mo ket noi nao cung no ngay lap tuc.
"""

import socket

import pytest

from musicplayer.cli import command_find, command_list
from musicplayer.library import Library, NewTrack
from musicplayer.paths import resolve_paths


@pytest.fixture
def library(tmp_path):
    (tmp_path / "data").mkdir()
    lib = Library(resolve_paths(tmp_path))
    lib.add(
        NewTrack(
            video_id="FN7ALfpGxiI",
            title="Nơi này có anh",
            artist="Sơn Tùng M-TP",
            duration_sec=278,
            file_path="Sơn Tùng M-TP/Nơi này có anh [FN7ALfpGxiI].m4a",
            cover_path="FN7ALfpGxiI.webp",
            source="search",
        )
    )
    return lib


@pytest.fixture
def khong_co_mang(monkeypatch):
    def chan(*args, **kwargs):
        raise OSError("Mang da bi chan trong test nay")

    monkeypatch.setattr(socket, "socket", chan)
    monkeypatch.setattr(socket, "create_connection", chan)


def test_list_chay_duoc_khi_mat_mang(library, khong_co_mang, capsys):
    assert command_list(library) == 0
    assert "Nơi này có anh" in capsys.readouterr().out


def test_find_khong_dau_chay_duoc_khi_mat_mang(library, khong_co_mang, capsys):
    assert command_find(library, "noi nay") == 0
    assert "Sơn Tùng M-TP" in capsys.readouterr().out


def test_find_bao_1_khi_khong_khop(library, khong_co_mang):
    assert command_find(library, "bai khong ton tai") == 1


def test_phat_nhac_khong_cham_mang(library, khong_co_mang):
    """Phat nhac phai chay duoc ke ca khi mat mang hoan toan."""
    import random

    from musicplayer.playback import Playback
    from musicplayer.queue import Queue
    from tests.fakes import PlayerGia

    player = PlayerGia()
    queue = Queue(library.all_tracks(), rng=random.Random(1))
    playback = Playback(library, player, queue)

    playback.play_current()
    assert player.state == "playing"
    playback.player.gia_lap_het_bai()
    playback.save_state()
    assert library.load_state().current_track_id is not None


def test_mo_cua_so_khong_cham_mang(library, khong_co_mang, qtbot):
    """Mo giao dien phai chay duoc ke ca khi mat mang hoan toan."""
    import os
    import random

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    from musicplayer.playback import Playback
    from musicplayer.queue import Queue
    from musicplayer.ui.main_window import MainWindow
    from tests.fakes import PlayerGia

    pb = Playback(library, PlayerGia(), Queue(library.all_tracks(), rng=random.Random(1)))
    w = MainWindow(library, pb)
    qtbot.addWidget(w)
    assert w.danh_sach.model().rowCount() == 1

    w.danh_sach.yeu_cau_phat.emit(0)
    assert pb.player.state == "playing"


def test_bat_khay_he_thong_khong_cham_mang(library, khong_co_mang, qtbot):
    """Bat khay he thong phai chay duoc ke ca khi mat mang hoan toan."""
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    from musicplayer.ui.tray import TrayIcon

    khay = TrayIcon()
    khay.cap_nhat_bai(library.all_tracks()[0])
    assert "Nơi này có anh" in khay.toolTip()
    khay.hide()


def test_mo_muc_dang_tai_khong_cham_mang(library, khong_co_mang, qtbot):
    """Mo muc Dang tai phai chay duoc ke ca khi mat mang hoan toan."""
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    from musicplayer.queue_store import QueueStore
    from musicplayer.ui.download_panel import DownloadPanel

    kho = QueueStore(library.paths)
    kho.them("FN7ALfpGxiI", "Bai mot")
    bang = DownloadPanel()
    qtbot.addWidget(bang)
    bang.dat_muc(kho.tat_ca())
    assert bang.danh_sach.count() == 1
    assert "Bai mot" in bang.danh_sach.item(0).text()
    kho.dong()


def test_bat_local_server_khong_cham_mang_ngoai(library, khong_co_mang, qtbot):
    """LocalServer chi bind 127.0.0.1, khong duoc mo ra mang ngoai.

    Fixture khong_co_mang chan socket.socket nen ThreadingHTTPServer khong mo
    duoc. bat_dau phai tra False chu khong duoc nem - dung duong ma cong bi
    chiem cung di qua.
    """
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    from musicplayer.local_server import CauNoi, LocalServer

    s = LocalServer("token", CauNoi(), cong=0)
    assert s.bat_dau() is False
    s.dung()


def test_boc_url_khong_cham_mang(khong_co_mang):
    from musicplayer.url_parse import video_id_tu_url

    assert video_id_tu_url("https://youtu.be/FN7ALfpGxiI") == "FN7ALfpGxiI"
