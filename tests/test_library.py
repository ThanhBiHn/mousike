import pytest

from musicplayer.library import Library, NewTrack
from musicplayer.paths import resolve_paths


@pytest.fixture
def library(tmp_path):
    (tmp_path / "data").mkdir()
    return Library(resolve_paths(tmp_path))


def make_track(video_id="abc123", title="Nơi này có anh", artist="Sơn Tùng M-TP"):
    return NewTrack(
        video_id=video_id,
        title=title,
        artist=artist,
        duration_sec=249,
        file_path=f"{artist}/{title} [{video_id}].m4a",
        cover_path=f"{video_id}.jpg",
        source="search",
    )


def test_them_va_kiem_tra_ton_tai(library):
    assert library.exists("abc123") is False
    library.add(make_track())
    assert library.exists("abc123") is True


def test_khong_them_trung_video_id(library):
    library.add(make_track())
    with pytest.raises(ValueError):
        library.add(make_track())


def test_tim_kiem_khong_dau(library):
    library.add(make_track())
    assert len(library.search("noi nay")) == 1
    assert len(library.search("NƠI NÀY")) == 1
    assert len(library.search("son tung")) == 1
    assert len(library.search("khong co bai nay")) == 0


def test_xoa_ban_ghi(library):
    track_id = library.add(make_track())
    library.remove(track_id, delete_file=False)
    assert library.exists("abc123") is False
