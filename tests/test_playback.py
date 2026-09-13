import random

import pytest

from musicplayer.library import AppState, Library, NewTrack
from musicplayer.paths import resolve_paths
from musicplayer.playback import Playback
from musicplayer.queue import Queue, RepeatMode
from tests.fakes import PlayerGia


@pytest.fixture
def library(tmp_path):
    (tmp_path / "data").mkdir()
    lib = Library(resolve_paths(tmp_path))
    for i in range(3):
        lib.add(
            NewTrack(
                video_id=f"vid{i}",
                title=f"Bai {i}",
                artist="Ca si",
                duration_sec=200,
                file_path=f"Ca si/Bai {i} [vid{i}].m4a",
                cover_path=None,
                source="search",
            )
        )
    return lib


@pytest.fixture
def playback(library):
    player = PlayerGia()
    queue = Queue(library.all_tracks(), rng=random.Random(1))
    return Playback(library, player, queue)


def test_phat_thi_goi_player_voi_duong_dan_tuyet_doi(playback, library):
    playback.play_current()
    duong_dan = playback.player.da_phat[0]
    assert duong_dan.is_absolute()
    assert str(library.paths.music_dir) in str(duong_dan)


def test_het_bai_thi_tu_chuyen_sang_bai_ke(playback):
    playback.play_current()
    dau = playback.queue.current
    playback.player.gia_lap_het_bai()
    assert playback.queue.current is not dau
    assert len(playback.player.da_phat) == 2


def test_het_bai_cuoi_khi_tat_lap_thi_dung_han(playback):
    playback.queue.jump_to(2)
    playback.play_current()
    playback.player.gia_lap_het_bai()
    assert playback.player.state == "stopped"


def test_bai_truoc_duoi_3_giay_thi_lui_bai(playback):
    playback.queue.jump_to(1)
    playback.play_current()
    playback.player.position_ms = 1500
    playback.previous()
    assert playback.queue.current_index == 0


def test_bai_truoc_qua_3_giay_thi_tua_ve_dau(playback):
    playback.queue.jump_to(1)
    playback.play_current()
    playback.player.position_ms = 9000
    playback.previous()
    assert playback.queue.current_index == 1
    assert playback.player.position_ms == 0


def test_tam_dung_roi_tiep_tuc(playback):
    playback.play_current()
    playback.toggle_pause()
    assert playback.player.state == "paused"
    playback.toggle_pause()
    assert playback.player.state == "playing"


def test_luu_trang_thai(playback, library):
    playback.queue.jump_to(1)
    playback.play_current()
    playback.player.position_ms = 12345
    playback.set_volume(42)
    playback.set_repeat(RepeatMode.ALL)
    playback.save_state()

    state = library.load_state()
    assert state.current_track_id == playback.queue.current.id
    assert state.position_ms == 12345
    assert state.volume == 42
    assert state.repeat_mode == "all"


def test_khoi_phuc_trang_thai_o_che_do_tam_dung(playback, library):
    tracks = library.all_tracks()
    library.save_state(
        AppState(
            current_track_id=tracks[1].id,
            position_ms=30000,
            volume=25,
            repeat_mode="one",
            shuffle=False,
        )
    )
    playback.restore_state()
    assert playback.queue.current.id == tracks[1].id
    assert playback.player.position_ms == 30000
    assert playback.volume == 25
    assert playback.queue.repeat == RepeatMode.ONE
    # Mo app len ma nhac no ngay la hanh vi kho chiu.
    assert playback.player.state != "playing"


def test_khoi_phuc_khi_bai_da_bi_xoa_thi_khong_no(playback, library):
    library.save_state(AppState(current_track_id=9999, position_ms=5000))
    playback.restore_state()
    assert playback.player.state != "playing"
