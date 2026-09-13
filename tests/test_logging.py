import logging

from musicplayer.logging_setup import cai_dat_log, loc_nhay_cam
from musicplayer.paths import resolve_paths

KHOA_THAT = "AIza" + "0" * 35


def test_loc_khoa_api_dang_AIza():
    assert KHOA_THAT not in loc_nhay_cam(f"dang goi voi key={KHOA_THAT}")
    assert "***" in loc_nhay_cam(f"key={KHOA_THAT}")


def test_loc_khoa_api_trong_json():
    chuoi = '{"youtube_api_key": "' + KHOA_THAT + '", "js_runtimes": ["node"]}'
    da_loc = loc_nhay_cam(chuoi)
    assert KHOA_THAT not in da_loc
    assert "js_runtimes" in da_loc


def test_khong_dong_toi_chuoi_vo_hai():
    chuoi = "Dang tai NOI NAY CO ANH bang client tv"
    assert loc_nhay_cam(chuoi) == chuoi


def test_ghi_log_ra_dung_file(tmp_path):
    (tmp_path / "data").mkdir()
    paths = resolve_paths(tmp_path)
    cai_dat_log(paths)
    logging.getLogger("musicplayer.thu").info("dong thu nghiem")
    logging.shutdown()
    assert paths.log_path.exists()
    assert "dong thu nghiem" in paths.log_path.read_text(encoding="utf-8")


def test_khoa_api_khong_bao_gio_xuong_file_log(tmp_path):
    """Ro ri vao day la ro ri vao mot file nam mai tren dia."""
    (tmp_path / "data").mkdir()
    paths = resolve_paths(tmp_path)
    cai_dat_log(paths)
    logging.getLogger("musicplayer.thu").info("goi API voi key=%s", KHOA_THAT)
    logging.shutdown()
    noi_dung = paths.log_path.read_text(encoding="utf-8")
    assert KHOA_THAT not in noi_dung
    assert "***" in noi_dung


def test_goi_hai_lan_khong_nhan_doi_dong(tmp_path):
    (tmp_path / "data").mkdir()
    paths = resolve_paths(tmp_path)
    cai_dat_log(paths)
    cai_dat_log(paths)
    logging.getLogger("musicplayer.thu").info("chi mot lan")
    logging.shutdown()
    noi_dung = paths.log_path.read_text(encoding="utf-8")
    assert noi_dung.count("chi mot lan") == 1
