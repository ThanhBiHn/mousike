import pytest

from musicplayer.library import AppState, Library, NewTrack
from musicplayer.paths import resolve_paths


@pytest.fixture
def library(tmp_path):
    (tmp_path / "data").mkdir()
    return Library(resolve_paths(tmp_path))


def make_track(video_id="abc123"):
    return NewTrack(
        video_id=video_id,
        title="Noi nay co anh",
        artist="Son Tung M-TP",
        duration_sec=249,
        file_path=f"Son Tung M-TP/Noi nay co anh [{video_id}].m4a",
        cover_path=None,
        source="search",
    )


def test_database_trong_tra_ve_mac_dinh(library):
    state = library.load_state()
    assert state.current_track_id is None
    assert state.position_ms == 0
    assert state.volume == 70
    assert state.repeat_mode == "off"
    assert state.shuffle is False


def test_ghi_roi_doc_lai(library):
    track_id = library.add(make_track())
    library.save_state(
        AppState(
            current_track_id=track_id,
            position_ms=45000,
            volume=30,
            repeat_mode="all",
            shuffle=True,
        )
    )
    state = library.load_state()
    assert state.current_track_id == track_id
    assert state.position_ms == 45000
    assert state.volume == 30
    assert state.repeat_mode == "all"
    assert state.shuffle is True


def test_ghi_nhieu_lan_van_chi_co_mot_dong(library):
    library.save_state(AppState(position_ms=1000))
    library.save_state(AppState(position_ms=2000))
    library.save_state(AppState(position_ms=3000))
    assert library.load_state().position_ms == 3000
    rows = library._conn.execute("SELECT COUNT(*) AS n FROM app_state").fetchone()
    assert rows["n"] == 1


def test_bai_da_bi_xoa_thi_bo_qua(library):
    track_id = library.add(make_track())
    library.save_state(AppState(current_track_id=track_id, position_ms=5000))
    library.remove(track_id, delete_file=False)
    state = library.load_state()
    # Khong co khoa ngoai nen ban ghi van con so cu; cho goi phai tu kiem tra.
    assert library.track_by_id(state.current_track_id) is None


def test_lay_bai_theo_id(library):
    track_id = library.add(make_track())
    track = library.track_by_id(track_id)
    assert track is not None
    assert track.video_id == "abc123"
    assert library.track_by_id(9999) is None
    assert library.track_by_id(None) is None
