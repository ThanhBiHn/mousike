import pytest

from musicplayer.library import Library, NewTrack, video_id_tu_ten_file
from musicplayer.paths import resolve_paths


@pytest.fixture
def library(tmp_path):
    (tmp_path / "data").mkdir()
    return Library(resolve_paths(tmp_path))


def tao_file(library, duong_dan_tuong_doi: str):
    tep = library.paths.music_dir / duong_dan_tuong_doi
    tep.parent.mkdir(parents=True, exist_ok=True)
    tep.write_bytes(b"gia lam file nhac")
    return tep


def test_doc_video_id_tu_ten_file():
    assert video_id_tu_ten_file("Noi nay co anh [FN7ALfpGxiI].m4a") == "FN7ALfpGxiI"


def test_ten_file_khong_co_video_id():
    assert video_id_tu_ten_file("bai khong ro.m4a") is None
    assert video_id_tu_ten_file("khong [].m4a") is None


def test_xoa_ban_ghi_tro_toi_file_da_mat(library):
    track_id = library.add(
        NewTrack("FN7ALfpGxiI", "Bai mot", "Ca si", 200, "Ca si/Bai mot [FN7ALfpGxiI].m4a", None, "search")
    )
    ket_qua = library.cleanup_orphans()
    assert ket_qua.ban_ghi_da_xoa == [track_id]
    assert library.all_tracks() == []


def test_giu_ban_ghi_co_file_that(library):
    tao_file(library, "Ca si/Bai mot [FN7ALfpGxiI].m4a")
    library.add(
        NewTrack("FN7ALfpGxiI", "Bai mot", "Ca si", 200, "Ca si/Bai mot [FN7ALfpGxiI].m4a", None, "search")
    )
    ket_qua = library.cleanup_orphans()
    assert ket_qua.ban_ghi_da_xoa == []
    assert len(library.all_tracks()) == 1


def test_tim_ra_file_mo_coi(library):
    tep = tao_file(library, "Ca si/Bai la [dQw4w9WgXcQ].m4a")
    assert library.cleanup_orphans().file_mo_coi == [tep]


def test_KHONG_BAO_GIO_xoa_file_mo_coi(library):
    """Xoa ban ghi tro toi file da mat thi vo hai, nhung xoa file nhac la mat
    vinh vien - biet dau nguoi dung tu chep vao."""
    tep = tao_file(library, "Ca si/Bai la [dQw4w9WgXcQ].m4a")
    library.cleanup_orphans()
    assert tep.exists()


def test_bo_qua_file_khong_phai_nhac(library):
    tao_file(library, "Ca si/ghi chu.txt")
    assert library.cleanup_orphans().file_mo_coi == []


def test_bo_qua_thu_muc_tam(library):
    """music/.tmp la cho yt-dlp tai do, khong phai file mo coi."""
    tao_file(library, ".tmp/dang-tai.m4a")
    assert library.cleanup_orphans().file_mo_coi == []


def test_thu_muc_nhac_rong_khong_no(library):
    ket_qua = library.cleanup_orphans()
    assert ket_qua.ban_ghi_da_xoa == []
    assert ket_qua.file_mo_coi == []


def test_nhap_lai_dung_video_id_va_ten_tu_ten_file(library):
    tep = tao_file(library, "Sơn Tùng M-TP/Nơi này có anh [FN7ALfpGxiI].m4a")
    assert library.nhap_lai_file_mo_coi([tep]) == 1
    track = library.all_tracks()[0]
    assert track.video_id == "FN7ALfpGxiI"
    assert track.title == "Nơi này có anh"
    assert track.artist == "Sơn Tùng M-TP"
    assert track.source == "nhap_lai"


def test_nhap_lai_bo_qua_file_khong_co_video_id(library):
    tep = tao_file(library, "Ca si/bai khong ro.m4a")
    assert library.nhap_lai_file_mo_coi([tep]) == 0
    assert library.all_tracks() == []


def test_nhap_lai_khong_gay_khi_bai_da_co(library):
    tep = tao_file(library, "Ca si/Bai mot [FN7ALfpGxiI].m4a")
    library.add(
        NewTrack("FN7ALfpGxiI", "Bai mot", "Ca si", 200, "Ca si/Bai mot [FN7ALfpGxiI].m4a", None, "search")
    )
    assert library.nhap_lai_file_mo_coi([tep]) == 0


def test_don_roi_nhap_lai_thi_bai_quay_ve_thu_vien(library):
    """Chuoi day du: ban ghi mat -> don -> tim thay file -> nhap lai."""
    tep = tao_file(library, "Ca si/Bai mot [FN7ALfpGxiI].m4a")
    ket_qua = library.cleanup_orphans()
    assert ket_qua.file_mo_coi == [tep]
    library.nhap_lai_file_mo_coi(ket_qua.file_mo_coi)
    assert library.exists("FN7ALfpGxiI")
    assert library.cleanup_orphans().file_mo_coi == []
