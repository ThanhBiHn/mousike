import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PySide6.QtWidgets import QCheckBox, QSpinBox  # noqa: E402

from musicplayer.config import load_config  # noqa: E402
from musicplayer.library import Library  # noqa: E402
from musicplayer.paths import resolve_paths  # noqa: E402
from musicplayer.ui.settings_page import SettingsPage, doc_duoc  # noqa: E402


@pytest.fixture
def library(tmp_path):
    (tmp_path / "data").mkdir()
    return Library(resolve_paths(tmp_path))


@pytest.fixture
def trang(qtbot, library):
    t = SettingsPage(library)
    qtbot.addWidget(t)
    return t


def test_cong_tac_media_ghi_dung_khoa(trang, library):
    trang.cong_tac_media.setChecked(False)
    assert load_config(library.paths)["global_media_keys"] is False
    trang.cong_tac_media.setChecked(True)
    assert load_config(library.paths)["global_media_keys"] is True


def test_cong_tac_server_ghi_dung_khoa(trang, library):
    trang.cong_tac_server.setChecked(False)
    assert load_config(library.paths)["local_server_enabled"] is False


def test_cong_tac_clipboard_ghi_dung_khoa(trang, library):
    trang.cong_tac_clipboard.setChecked(False)
    assert load_config(library.paths)["clipboard_watch_enabled"] is False


def test_cong_tac_hien_dung_gia_tri_dang_luu(qtbot, library):
    from musicplayer.config import ghi_khoa

    ghi_khoa(library.paths, "clipboard_watch_enabled", False)
    t = SettingsPage(library)
    qtbot.addWidget(t)
    assert t.cong_tac_clipboard.isChecked() is False


def test_mo_trang_khong_tu_ghi_gi(qtbot, library):
    """Dung cac cong tac luc nap KHONG duoc dem theo mot lan ghi config.

    Neu khong chan thi mo trang Cai dat mot lan la ghi de config bang dung
    cai dang co - vo hai hom nay, nhung la mot duong ghi khong ai goi."""
    from musicplayer.config import lay_token

    token = lay_token(library.paths)
    truoc = library.paths.config_path.read_bytes()
    t = SettingsPage(library)
    qtbot.addWidget(t)
    assert library.paths.config_path.read_bytes() == truoc
    assert load_config(library.paths)["server_token"] == token


def test_khoa_api_luu_khi_roi_o(trang, library):
    trang.o_khoa_api.setText("AIzaTest123")
    trang.o_khoa_api.editingFinished.emit()
    assert load_config(library.paths)["youtube_api_key"] == "AIzaTest123"


def test_khoa_api_che_ky_tu(trang):
    from PySide6.QtWidgets import QLineEdit

    assert trang.o_khoa_api.echoMode() == QLineEdit.EchoMode.Password
    trang.nut_hien_khoa.setChecked(True)
    assert trang.o_khoa_api.echoMode() == QLineEdit.EchoMode.Normal
    trang.nut_hien_khoa.setChecked(False)
    assert trang.o_khoa_api.echoMode() == QLineEdit.EchoMode.Password


def test_ghi_mot_cong_tac_khong_xoa_token(trang, library):
    """Trang nay ghi config nhieu hon moi cho khac trong app."""
    from musicplayer.config import lay_token

    token = lay_token(library.paths)
    trang.cong_tac_media.setChecked(False)
    assert load_config(library.paths)["server_token"] == token


def test_hien_so_bai_va_dung_luong(trang, library):
    thu_muc = library.paths.music_dir / "Nghe si"
    thu_muc.mkdir(parents=True, exist_ok=True)
    (thu_muc / "bai.m4a").write_bytes(b"x" * 2048)
    trang.nap_lai_dung_luong()
    assert "1 file" in trang.nhan_dung_luong.text()
    assert "KB" in trang.nhan_dung_luong.text()


def test_dung_luong_dem_ca_file_mo_coi(trang, library):
    """File mo coi cung chiem cho that, va do chinh la luc can bam Don."""
    (library.paths.music_dir / "la.m4a").write_bytes(b"y" * 4096)
    trang.nap_lai_dung_luong()
    assert "4.0 KB" in trang.nhan_dung_luong.text()


def test_hien_duong_thu_muc_dang_dung(trang, library):
    assert str(library.paths.music_dir) in trang.nhan_thu_muc.text()


def test_doc_duoc_doi_don_vi():
    assert doc_duoc(512) == "512 B"
    assert doc_duoc(2048) == "2.0 KB"
    assert doc_duoc(5 * 1024 * 1024) == "5.0 MB"
    assert doc_duoc(3 * 1024**3) == "3.0 GB"


def test_sao_token_dat_vao_clipboard(trang, library, qapp):
    from musicplayer.config import lay_token

    trang.nut_sao_token.click()
    assert qapp.clipboard().text() == lay_token(library.paths)
    assert "sao chép" in trang.nhan_token.text().lower()


def test_don_thu_vien_nhap_lai_file_la(trang, library):
    """Lenh don truoc day chi co o CLI, khong co loi vao tu giao dien."""
    thu_muc = library.paths.music_dir / "Nghe si"
    thu_muc.mkdir(parents=True, exist_ok=True)
    (thu_muc / "Bai la [abcdefghijk].m4a").write_bytes(b"x" * 10)

    trang.nut_don.click()

    assert len(library.all_tracks()) == 1
    assert "nhập lại" in trang.nhan_ket_qua_don.text().lower()


def test_don_khi_khong_co_gi_thi_noi_ro(trang):
    trang.nut_don.click()
    assert "không có gì" in trang.nhan_ket_qua_don.text().lower()


def test_dang_phat_thi_khong_cho_doi(trang):
    """Windows khoa file dang mo: chep thi duoc nhung xoa nguon se hong, de
    lai thu vien nam rai hai noi."""
    trang.dat_nguon_chan(dang_phat=lambda: True, dang_tai=lambda: False)
    assert "phát" in trang.ly_do_khong_doi_duoc().lower()


def test_dang_tai_thi_khong_cho_doi(trang):
    """Worker da nhan music_dir cu, bai tai xong se roi vao thu muc cu."""
    trang.dat_nguon_chan(dang_phat=lambda: False, dang_tai=lambda: True)
    assert "tải" in trang.ly_do_khong_doi_duoc().lower()


def test_ranh_thi_cho_doi(trang):
    trang.dat_nguon_chan(dang_phat=lambda: False, dang_tai=lambda: False)
    assert trang.ly_do_khong_doi_duoc() == ""


def test_mac_dinh_khong_chan(trang):
    """Chua noi nguon chan thi khong duoc tu chan - test va CLI khong co
    playback lan download manager."""
    assert trang.ly_do_khong_doi_duoc() == ""


def test_doi_thu_muc_chuyen_file_va_cap_nhat_paths(trang, library, tmp_path):
    cu = library.paths.music_dir
    (cu / "Nghe si").mkdir(parents=True, exist_ok=True)
    (cu / "Nghe si" / "bai.m4a").write_bytes(b"x" * 64)
    moi = tmp_path / "nhac moi"

    assert trang.doi_thu_muc(str(moi)) == ""

    assert library.paths.music_dir == moi
    assert (moi / "Nghe si" / "bai.m4a").read_bytes() == b"x" * 64
    assert not cu.exists()


def test_doi_thu_muc_ghi_vao_config(trang, library, tmp_path):
    moi = tmp_path / "nhac moi"
    trang.doi_thu_muc(str(moi))
    assert load_config(library.paths)["music_dir"] == str(moi)


def test_doi_thu_muc_cap_nhat_nhan_tren_man_hinh(trang, library, tmp_path):
    moi = tmp_path / "nhac moi"
    trang.doi_thu_muc(str(moi))
    assert str(moi) in trang.nhan_thu_muc.text()


def test_doi_thu_muc_phat_tin_hieu(trang, tmp_path, qtbot):
    with qtbot.waitSignal(trang.da_doi_thu_muc, timeout=1000):
        trang.doi_thu_muc(str(tmp_path / "nhac moi"))


def test_doi_that_bai_thi_khong_dung_toi_paths(trang, library, tmp_path):
    """Chuyen hong thi paths phai y nguyen - khong thi app tro vao thu muc
    khong co gi va thu vien trong nhu mat sach."""
    cu = library.paths.music_dir
    dich = tmp_path / "co san"
    dich.mkdir()
    (dich / "cua ai do.m4a").write_bytes(b"z")

    ly_do = trang.doi_thu_muc(str(dich))

    assert ly_do != ""
    assert library.paths.music_dir == cu
    assert load_config(library.paths)["music_dir"] == ""


def test_dang_phat_thi_doi_thu_muc_tra_ly_do_chu_khong_chuyen(
    trang, library, tmp_path
):
    cu = library.paths.music_dir
    trang.dat_nguon_chan(dang_phat=lambda: True, dang_tai=lambda: False)
    ly_do = trang.doi_thu_muc(str(tmp_path / "nhac moi"))
    assert ly_do != ""
    assert library.paths.music_dir == cu
    assert not (tmp_path / "nhac moi").exists()


def test_nhan_ket_qua_an_khi_chua_lam_gi(trang):
    """Nhan rong van chiem chieu cao, de the hut ra mot khoang trong."""
    trang.show()
    assert not trang.nhan_ket_qua_don.isVisible()
    assert not trang.nhan_token.isVisible()


def test_nhan_ket_qua_hien_sau_khi_don(trang):
    trang.show()
    trang.nut_don.click()
    assert trang.nhan_ket_qua_don.isVisible()


def test_nhan_token_hien_sau_khi_sao(trang, qapp):
    trang.show()
    trang.nut_sao_token.click()
    assert trang.nhan_token.isVisible()


def test_nut_sao_token_giu_dung_be_rong_cua_no(trang):
    """Nhan ben canh an di thi nut thanh muc duy nhat trong hang va layout
    gian no ra - trong nhu mot thanh chan ngang the. Da gap dung loi nay o
    nut "Them nhac" ngoai man hinh chinh.

    So voi sizeHint chu khong voi mot con so go cung: doi chu tren nut la con
    so do sai, ma loi that thi van khong bat duoc.
    """
    trang.resize(700, 600)
    trang.show()
    assert trang.nut_sao_token.width() == trang.nut_sao_token.sizeHint().width()


def test_khong_nut_nao_tren_trang_gian_het_chieu_ngang(trang):
    """Quet ca trang chu khong chi mot nut: loi nay da xuat hien hai lan."""
    trang.resize(700, 600)
    trang.show()
    rong = trang.width()
    for nut in (
        trang.nut_doi_thu_muc,
        trang.nut_don,
        trang.nut_hien_khoa,
        trang.nut_sao_token,
    ):
        assert nut.width() < rong / 2, f"{nut.text()} rong {nut.width()}/{rong}"


def test_cai_dat_am_thanh_luu_va_phat_tin_hieu(trang, library, qtbot):
    controls = {box.accessibleName(): box for box in trang.findChildren(QSpinBox)}
    crossfade = controls["Chuyển bài mượt (Crossfade)"]
    assert crossfade.value() == 3
    with qtbot.waitSignal(trang.da_doi_am_thanh) as changed:
        crossfade.setValue(4)
    assert changed.args[0]["audio_crossfade_sec"] == 4

    adaptive = next(box for box in trang.findChildren(QCheckBox) if box.text() == "Crossfade thích ứng")
    assert adaptive.isEnabled() and adaptive.isChecked()
    with qtbot.waitSignal(trang.da_doi_am_thanh):
        adaptive.setChecked(False)
    assert load_config(library.paths)["audio_adaptive_crossfade"] is False

    with qtbot.waitSignal(trang.da_doi_am_thanh):
        controls["Equalizer 1 kHz (dB)"].setValue(6)
    config = load_config(library.paths)
    assert config["audio_crossfade_sec"] == 4
    assert config["audio_eq_db"][5] == 6


def test_beatmatch_requires_crossfade_and_preserves_preference(trang, library, qtbot):
    crossfade = next(
        control for control in trang.findChildren(QSpinBox)
        if control.accessibleName() == "Chuyển bài mượt (Crossfade)"
    )
    beatmatch = next(
        control for control in trang.findChildren(QCheckBox)
        if control.text() == "Căn nhịp khi chuyển bài"
    )
    assert beatmatch.isEnabled() and not beatmatch.isChecked()
    with qtbot.waitSignal(trang.da_doi_am_thanh) as changed:
        beatmatch.setChecked(True)
    assert changed.args[0]["audio_beatmatch_crossfade"] is True
    crossfade.setValue(0)
    assert not beatmatch.isEnabled()
    assert load_config(library.paths)["audio_beatmatch_crossfade"] is True
    crossfade.setValue(3)
    assert beatmatch.isEnabled() and beatmatch.isChecked()
