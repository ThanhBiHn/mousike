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


def _tao_file(library, track_id):
    """Tao file nhac that cho mot ban ghi da them."""
    duong = library.paths.music_dir / library.track_by_id(track_id).file_path
    duong.parent.mkdir(parents=True, exist_ok=True)
    duong.write_bytes(b"nhac gia")
    return duong


def test_xoa_kem_file_thi_file_bien_mat(library):
    """Nhanh delete_file=True truoc day khong co test nao, ma no la nhanh xoa
    nhac that cua nguoi dung."""
    track_id = library.add(make_track())
    duong = _tao_file(library, track_id)
    assert duong.exists()

    library.remove(track_id, delete_file=True)

    assert not duong.exists()
    assert library.exists("abc123") is False


def test_khong_xoa_file_thi_file_con_nguyen(library):
    track_id = library.add(make_track())
    duong = _tao_file(library, track_id)
    library.remove(track_id, delete_file=False)
    assert duong.exists()


def test_xoa_bai_cuoi_thi_don_thu_muc_nghe_si_rong(library):
    """Xoa bai cuoi cua mot nghe si thi con lai mot thu muc rong khong ai dung."""
    track_id = library.add(make_track())
    duong = _tao_file(library, track_id)
    thu_muc = duong.parent

    library.remove(track_id, delete_file=True)

    assert not thu_muc.exists()


def test_thu_muc_con_bai_khac_thi_giu_nguyen(library):
    a = library.add(make_track(video_id="aaa", title="Bai mot"))
    b = library.add(make_track(video_id="bbb", title="Bai hai"))
    _tao_file(library, a)
    duong_b = _tao_file(library, b)

    library.remove(a, delete_file=True)

    assert duong_b.exists()
    assert duong_b.parent.exists()


def test_file_da_mat_thi_xoa_van_chay(library):
    """File bi xoa ben ngoai app roi. Xoa ban ghi khong duoc nem."""
    track_id = library.add(make_track())
    library.remove(track_id, delete_file=True)
    assert library.exists("abc123") is False


def test_xoa_id_khong_ton_tai_thi_khong_nem(library):
    library.remove(9999, delete_file=True)


def test_xoa_kem_file_thi_xoa_luon_anh_bia(library):
    track_id = library.add(make_track())
    _tao_file(library, track_id)
    bia = library.paths.covers_dir / "abc123.jpg"
    bia.write_bytes(b"anh gia")

    library.remove(track_id, delete_file=True)

    assert not bia.exists()


def test_khong_xoa_file_thi_giu_nguyen_anh_bia(library):
    track_id = library.add(make_track())
    bia = library.paths.covers_dir / "abc123.jpg"
    bia.write_bytes(b"anh gia")

    library.remove(track_id, delete_file=False)

    assert bia.exists()
