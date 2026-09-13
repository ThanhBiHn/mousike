"""Guard cho buoc loc cua scripts/dong_goi_installer.py.

Loc sot mot thu muc data/ thi khoa YouTube API va token cua tien ich di thang
vao MousikeSetup.exe roi ra khoi may - khong lay lai duoc. Do la ly do buoc
kiem do co bai test rieng, con phan goi ISCC thi khong.

Loc sot music/ con mot hau qua thu hai: app cai vao may moi thay data/ canh
exe se chay o che do portable, ghi vao thu muc chuong trinh - noi Windows
khong cho ghi.
"""

import importlib.util
from pathlib import Path

import pytest

GOC = Path(__file__).parent.parent


def nap_script():
    """Nap scripts/dong_goi_installer.py - no khong nam trong goi musicplayer.

    Chay duoc vi o muc module chi co hang so va dinh nghia ham; main() nam sau
    if __name__ nen import khong khoi dong gi.
    """
    duong = GOC / "scripts" / "dong_goi_installer.py"
    spec = importlib.util.spec_from_file_location("dong_goi_installer", duong)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def script():
    return nap_script()


def _staging_sach(thu_muc: Path) -> None:
    (thu_muc / "Mousike.exe").write_bytes(b"gia")
    (thu_muc / "_internal").mkdir()


def test_staging_sach_thi_qua(script, tmp_path, monkeypatch):
    _staging_sach(tmp_path)
    monkeypatch.setattr(script, "TRUNG_GIAN", tmp_path)
    script.kiem_trung_gian()


@pytest.mark.parametrize("ten", ["data", "music"])
def test_bat_duoc_thu_muc_phai_loai(script, tmp_path, monkeypatch, ten):
    _staging_sach(tmp_path)
    (tmp_path / ten).mkdir()
    monkeypatch.setattr(script, "TRUNG_GIAN", tmp_path)

    with pytest.raises(SystemExit) as loi:
        script.kiem_trung_gian()
    assert ten in str(loi.value)


def test_bat_duoc_file_tao_loi_tat(script, tmp_path, monkeypatch):
    _staging_sach(tmp_path)
    (tmp_path / "Tao loi tat.bat").write_text("echo gia")
    monkeypatch.setattr(script, "TRUNG_GIAN", tmp_path)

    with pytest.raises(SystemExit) as loi:
        script.kiem_trung_gian()
    assert "Tao loi tat.bat" in str(loi.value)


@pytest.mark.parametrize("thieu", ["Mousike.exe", "_internal"])
def test_bat_duoc_thieu_thanh_phan(script, tmp_path, monkeypatch, thieu):
    _staging_sach(tmp_path)
    duong = tmp_path / thieu
    duong.rmdir() if duong.is_dir() else duong.unlink()
    monkeypatch.setattr(script, "TRUNG_GIAN", tmp_path)

    with pytest.raises(SystemExit) as loi:
        script.kiem_trung_gian()
    assert thieu in str(loi.value)


def test_iss_tro_toi_file_ngon_ngu_co_that():
    iss = (GOC / "installer" / "mousike.iss").read_text(encoding="utf-8-sig")
    assert 'MessagesFile: "Vietnamese.isl"' in iss
    assert (GOC / "installer" / "Vietnamese.isl").is_file()


def test_ma_trang_cua_file_ngon_ngu_la_0():
    """LanguageCodePage phai la 0, khong phai 1258.

    Ban tai ve tu jrsoftware de 1258. File thi ma UTF-8, ma 1258 bao Inno doc
    no nhu cp1258 - toan bo chu tieng Viet trong trinh cai ra rac. Loi nay chi
    lo khi mo trinh cai bang mat, khong loi bien dich nao bao ca.
    """
    isl = (GOC / "installer" / "Vietnamese.isl").read_text(encoding="utf-8")
    assert "LanguageCodePage=0" in isl
    assert "LanguageCodePage=1258" not in isl


def test_danh_sach_loai_khop_voi_file_iss(script):
    """File .iss phai canh bao dung nhung thu muc ma script that su loai bo.

    Doi THU_MUC_LOAI ma quen sua .iss thi lan sau nguoi doc .iss se tin nham.
    """
    iss = (GOC / "installer" / "mousike.iss").read_text(encoding="utf-8-sig")
    for ten in script.THU_MUC_LOAI:
        assert f"{ten}/" in iss, f".iss khong nhac toi {ten}/"
