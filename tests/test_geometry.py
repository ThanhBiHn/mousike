import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PySide6.QtWidgets import QMainWindow  # noqa: E402

from musicplayer.config import DEFAULTS, load_config, save_config  # noqa: E402
from musicplayer.paths import resolve_paths  # noqa: E402
from musicplayer.ui.geometry import khoi_phuc_hinh_hoc, luu_hinh_hoc  # noqa: E402


@pytest.fixture
def cua_so(qtbot):
    w = QMainWindow()
    qtbot.addWidget(w)
    return w


def test_luu_ra_chuoi_khong_rong(cua_so):
    cua_so.resize(800, 500)
    assert luu_hinh_hoc(cua_so)


def test_luu_roi_khoi_phuc_ra_dung_kich_thuoc(qtbot, cua_so):
    # Man hinh ao cua che do offscreen chi 800x800, ma restoreGeometry kep cua
    # so vao vung man hinh kha dung. Nen phai dung kich thuoc vua man hinh,
    # khong thi test se do vi bi kep chu khong phai vi code sai.
    cua_so.resize(640, 480)
    chuoi = luu_hinh_hoc(cua_so)

    khac = QMainWindow()
    qtbot.addWidget(khac)
    assert khoi_phuc_hinh_hoc(khac, chuoi) is True
    assert khac.size().width() == 640
    assert khac.size().height() == 480


def test_cua_so_qua_to_thi_bi_kep_vao_man_hinh(qtbot, cua_so):
    """Kep lai la hanh vi mong muon, khong phai loi.

    Neu khong kep, cua so luu tu man hinh lon se khoi phuc ra ngoai vung nhin
    duoc khi nguoi dung chuyen sang man hinh nho hon.
    """
    from PySide6.QtWidgets import QApplication

    rong_man_hinh = QApplication.primaryScreen().availableGeometry().width()
    cua_so.resize(rong_man_hinh + 400, 480)
    chuoi = luu_hinh_hoc(cua_so)

    khac = QMainWindow()
    qtbot.addWidget(khac)
    khoi_phuc_hinh_hoc(khac, chuoi)
    assert khac.size().width() <= rong_man_hinh


def test_chuoi_rong_thi_bao_that_bai(cua_so):
    assert khoi_phuc_hinh_hoc(cua_so, None) is False
    assert khoi_phuc_hinh_hoc(cua_so, "") is False


def test_chuoi_hong_khong_lam_sap(cua_so):
    """Nguoi dung co the sua tay database, hoac chuoi duoc luu tu mot cau hinh
    man hinh khac."""
    assert khoi_phuc_hinh_hoc(cua_so, "khong-phai-base64-@@@") is False
    assert khoi_phuc_hinh_hoc(cua_so, "YWJjZA==") is False


def test_config_co_hai_khoa_moi():
    assert DEFAULTS["global_media_keys"] is True
    assert DEFAULTS["da_bao_thu_gon_khay"] is False


def test_ghi_config_roi_doc_lai(tmp_path):
    (tmp_path / "data").mkdir()
    paths = resolve_paths(tmp_path)
    config = load_config(paths)
    config["da_bao_thu_gon_khay"] = True
    save_config(paths, config)
    assert load_config(paths)["da_bao_thu_gon_khay"] is True


def test_ghi_config_khong_lam_mat_khoa_khac(tmp_path):
    (tmp_path / "data").mkdir()
    paths = resolve_paths(tmp_path)
    config = load_config(paths)
    config["youtube_api_key"] = "khoa-cua-toi"
    save_config(paths, config)

    config2 = load_config(paths)
    config2["global_media_keys"] = False
    save_config(paths, config2)

    cuoi = load_config(paths)
    assert cuoi["youtube_api_key"] == "khoa-cua-toi"
    assert cuoi["global_media_keys"] is False
    assert cuoi["player_clients"] == DEFAULTS["player_clients"]


def test_config_cu_khong_co_khoa_moi_van_nap_duoc(tmp_path):
    """Config cua nguoi dung da ton tai tu truoc khi co hai khoa nay."""
    import json

    (tmp_path / "data").mkdir()
    paths = resolve_paths(tmp_path)
    paths.config_path.write_text(
        json.dumps({"youtube_api_key": "cu"}), encoding="utf-8"
    )
    config = load_config(paths)
    assert config["youtube_api_key"] == "cu"
    assert config["global_media_keys"] is True
    assert config["da_bao_thu_gon_khay"] is False
