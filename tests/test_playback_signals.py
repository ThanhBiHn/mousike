import random

import pytest

from musicplayer.library import Library, NewTrack
from musicplayer.paths import resolve_paths
from musicplayer.playback import Playback
from musicplayer.queue import Queue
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
    return Playback(
        library, PlayerGia(), Queue(library.all_tracks(), rng=random.Random(1))
    )


def test_phat_bai_thi_bao_doi_bai(playback):
    nhan = []
    playback.track_changed.connect(lambda t: nhan.append(t))
    playback.play_index(1)
    assert len(nhan) == 1
    assert nhan[0].title == "Bai 1"


def test_bai_sau_thi_bao_doi_bai(playback):
    nhan = []
    playback.play_current()
    playback.track_changed.connect(lambda t: nhan.append(t))
    playback.next()
    assert len(nhan) == 1


def test_het_bai_tu_chuyen_cung_bao_doi_bai(playback):
    nhan = []
    playback.play_current()
    playback.track_changed.connect(lambda t: nhan.append(t))
    playback.player.gia_lap_het_bai()
    assert len(nhan) == 1


def test_het_hang_doi_thi_bao_doi_bai_voi_None(playback):
    nhan = []
    playback.queue.jump_to(2)
    playback.play_current()
    playback.track_changed.connect(lambda t: nhan.append(t))
    playback.player.gia_lap_het_bai()
    assert nhan == [None]


def test_chuyen_tiep_tin_hieu_vi_tri(playback):
    nhan = []
    playback.position_changed.connect(lambda ms: nhan.append(ms))
    playback.player.position_changed.emit(1234)
    assert nhan == [1234]


def test_chuyen_tiep_tin_hieu_trang_thai(playback):
    nhan = []
    playback.state_changed.connect(lambda s: nhan.append(s))
    playback.player.state_changed.emit("paused")
    assert nhan == ["paused"]


def test_chuyen_tiep_tin_hieu_thoi_luong(playback):
    nhan = []
    playback.duration_changed.connect(lambda ms: nhan.append(ms))
    playback.player.duration_changed.emit(278000)
    assert nhan == [278000]


def test_seek_goi_xuong_player(playback):
    playback.play_current()
    playback.seek(45000)
    assert playback.player.position_ms == 45000


def test_ghi_nghe_gan_day_sau_10_giay(playback, library):
    playback.play_current()
    bai = playback.queue.current

    playback.player.position_ms = 4000
    playback.save_state()
    assert library.track_by_id(bai.id).last_played_at is None

    playback.player.position_ms = 11000
    playback.save_state()
    assert library.track_by_id(bai.id).last_played_at is not None


def test_moi_bai_chi_ghi_mot_lan(playback, library):
    playback.play_current()
    bai = playback.queue.current
    playback.player.position_ms = 11000
    playback.save_state()
    lan_dau = library.track_by_id(bai.id).last_played_at
    playback.player.position_ms = 20000
    playback.save_state()
    assert library.track_by_id(bai.id).last_played_at == lan_dau


def test_nghe_gan_day_sap_theo_thu_tu_moi_nhat(library):
    tracks = library.all_tracks()
    library.mark_played(tracks[2].id)
    library.mark_played(tracks[0].id)
    gan_day = library.recent_tracks()
    assert [t.id for t in gan_day] == [tracks[0].id, tracks[2].id]


def test_nghe_gan_day_bo_qua_bai_chua_nghe(library):
    library.mark_played(library.all_tracks()[1].id)
    assert len(library.recent_tracks()) == 1


def test_di_tru_giu_nguyen_du_lieu_cu(tmp_path):
    """Database that cua nguoi dung da co du lieu truoc khi co cot moi."""
    import sqlite3

    (tmp_path / "data").mkdir()
    paths = resolve_paths(tmp_path)

    # Dung bang tracks kieu cu, khong co cot last_played_at
    conn = sqlite3.connect(paths.db_path)
    conn.executescript(
        """
        CREATE TABLE tracks (
            id INTEGER PRIMARY KEY,
            video_id TEXT UNIQUE NOT NULL,
            title TEXT NOT NULL,
            artist TEXT NOT NULL,
            title_norm TEXT NOT NULL,
            artist_norm TEXT NOT NULL,
            duration_sec INTEGER NOT NULL,
            file_path TEXT NOT NULL,
            cover_path TEXT,
            source TEXT NOT NULL,
            added_at TEXT NOT NULL
        );
        INSERT INTO tracks VALUES
          (1,'cu','Bai cu','Ca si cu','bai cu','ca si cu',200,'a.m4a',NULL,
           'search','2026-01-01T00:00:00+00:00');
        """
    )
    conn.commit()
    conn.close()

    lib = Library(paths)
    tracks = lib.all_tracks()
    assert len(tracks) == 1
    assert tracks[0].title == "Bai cu"
    assert tracks[0].last_played_at is None


def test_play_tracks_thay_hang_doi_va_phat_dung_bai(playback, library):
    """Danh sach dang hien tro thanh hang doi.

    Khong co ham nay thi chi so DONG tren man hinh bi dung lam chi so trong
    HANG DOI, nen loc thu vien roi bam dup se phat sai bai.
    """
    tracks = library.all_tracks()
    con_lai = [tracks[2]]
    nhan = []
    playback.track_changed.connect(lambda t: nhan.append(t))

    playback.play_tracks(con_lai, 0)
    assert playback.queue.current.id == tracks[2].id
    assert len(playback.queue.tracks) == 1
    assert nhan[-1].id == tracks[2].id


def test_play_tracks_nhan_duoc_bai_moi_them_sau_khi_mo_app(playback, library):
    """Bai tai ve sau khi mo cua so cung phai vao duoc hang doi."""
    from musicplayer.library import NewTrack

    library.add(
        NewTrack(
            video_id="moi",
            title="Bai moi",
            artist="Ca si",
            duration_sec=200,
            file_path="Ca si/Bai moi [moi].m4a",
            cover_path=None,
            source="search",
        )
    )
    tat_ca = library.all_tracks()
    assert len(tat_ca) == 4
    playback.play_tracks(tat_ca, 0)
    assert len(playback.queue.tracks) == 4


def test_play_tracks_danh_sach_rong_thi_dung(playback):
    playback.play_current()
    playback.play_tracks([], 0)
    assert playback.player.state == "stopped"
