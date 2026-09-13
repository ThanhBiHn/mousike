import json
import zipfile

import pytest

from musicplayer import ytdlp_update as cn
from musicplayer.paths import resolve_paths


@pytest.fixture
def paths(tmp_path):
    (tmp_path / "data").mkdir()
    return resolve_paths(tmp_path)


def test_tach_phien_ban_dang_ngay():
    assert cn.tach_phien_ban("2026.08.19") == (2026, 8, 19)


def test_tach_phien_ban_chuoi_la_tra_None():
    assert cn.tach_phien_ban("") is None
    assert cn.tach_phien_ban("khong-phai-so") is None
    assert cn.tach_phien_ban("2026.08.19.dev1") is None


def test_can_cap_nhat_khi_pypi_moi_hon():
    assert cn.can_cap_nhat("2026.08.19", "2026.09.01") is True


def test_khong_can_khi_dang_chay_moi_hon_hoac_bang():
    assert cn.can_cap_nhat("2026.09.01", "2026.08.19") is False
    assert cn.can_cap_nhat("2026.08.19", "2026.08.19") is False


def test_khong_can_khi_pypi_khong_tra_loi():
    """Mat mang thi khong duoc coi la co ban moi."""
    assert cn.can_cap_nhat("2026.08.19", None) is False


def test_khong_can_khi_chuoi_la():
    """Khong doan. Chuoi la thi coi nhu khong can cap nhat."""
    assert cn.can_cap_nhat("2026.08.19", "rac") is False
    assert cn.can_cap_nhat("rac", "2026.09.01") is False


def test_ban_dang_chay_doc_duoc():
    assert cn.tach_phien_ban(cn.ban_dang_chay()) is not None


def test_phien_ban_ban_dong_goi_doc_duoc_ma_khong_import():
    """find_spec chi tim cho file, khong chay module.

    Import yt_dlp vao day se lam sys.modules tro vao ban dong goi, va luc do
    chen sys.path khong con tac dung - tu pha dung tinh nang cap nhat.
    """
    assert cn.tach_phien_ban(cn.phien_ban_ban_dong_goi() or "") is not None


def test_chua_tai_gi_thi_phien_ban_da_tai_la_None(paths):
    assert cn.phien_ban_da_tai(paths) is None


def test_doc_phien_ban_da_tai_bang_quet_chu(paths):
    thu_muc = paths.ytdlp_dir / "yt_dlp"
    thu_muc.mkdir(parents=True)
    (thu_muc / "version.py").write_text(
        '__version__ = "2026.09.01"\nRELEASE_GIT_HEAD = "abc"\n', encoding="utf-8"
    )
    assert cn.phien_ban_da_tai(paths) == "2026.09.01"


def test_version_py_hong_thi_tra_None(paths):
    thu_muc = paths.ytdlp_dir / "yt_dlp"
    thu_muc.mkdir(parents=True)
    (thu_muc / "version.py").write_text("khong co gi o day", encoding="utf-8")
    assert cn.phien_ban_da_tai(paths) is None


def test_tai_ban_moi_giai_nen_wheel(paths, monkeypatch, tmp_path):
    """Wheel chi la mot file zip. Giai nen thang vao data/ytdlp."""
    wheel = tmp_path / "gia.whl"
    with zipfile.ZipFile(wheel, "w") as z:
        z.writestr("yt_dlp/__init__.py", "")
        z.writestr("yt_dlp/version.py", '__version__ = "2026.09.01"\n')

    monkeypatch.setattr(cn, "_tai_bytes", lambda url, timeout: wheel.read_bytes())
    monkeypatch.setattr(cn, "_url_wheel", lambda pb, timeout: "http://gia/x.whl")

    assert cn.tai_ban_moi(paths, "2026.09.01") is True
    assert (paths.ytdlp_dir / "yt_dlp" / "version.py").exists()
    assert cn.phien_ban_da_tai(paths) == "2026.09.01"


def test_tai_ban_moi_de_len_ban_cu(paths, monkeypatch, tmp_path):
    """Tai lan hai khong duoc de lai rac cua lan mot."""
    cu = paths.ytdlp_dir / "yt_dlp"
    cu.mkdir(parents=True)
    (cu / "rac_cu.py").write_text("x", encoding="utf-8")

    wheel = tmp_path / "gia.whl"
    with zipfile.ZipFile(wheel, "w") as z:
        z.writestr("yt_dlp/version.py", '__version__ = "2026.09.01"\n')
    monkeypatch.setattr(cn, "_tai_bytes", lambda url, timeout: wheel.read_bytes())
    monkeypatch.setattr(cn, "_url_wheel", lambda pb, timeout: "http://gia/x.whl")

    assert cn.tai_ban_moi(paths, "2026.09.01") is True
    assert not (paths.ytdlp_dir / "yt_dlp" / "rac_cu.py").exists()


def test_tai_that_bai_thi_tra_False_khong_nem(paths, monkeypatch):
    """Mat mang khong duoc lam app khong mo duoc."""

    def no(url, timeout):
        raise OSError("mat mang")

    monkeypatch.setattr(cn, "_tai_bytes", no)
    monkeypatch.setattr(cn, "_url_wheel", lambda pb, timeout: "http://gia/x.whl")
    assert cn.tai_ban_moi(paths, "2026.09.01") is False


def test_khong_tim_duoc_wheel_thi_tra_False(paths, monkeypatch):
    monkeypatch.setattr(cn, "_url_wheel", lambda pb, timeout: None)
    assert cn.tai_ban_moi(paths, "2026.09.01") is False


def test_pypi_hong_thi_tra_None(monkeypatch):
    def no(url, timeout):
        raise OSError("mat mang")

    monkeypatch.setattr(cn, "_tai_bytes", no)
    assert cn.ban_moi_nhat_tren_pypi() is None


def test_doc_phien_ban_tu_json_cua_pypi(monkeypatch):
    du_lieu = json.dumps({"info": {"version": "2026.09.01"}}).encode()
    monkeypatch.setattr(cn, "_tai_bytes", lambda url, timeout: du_lieu)
    assert cn.ban_moi_nhat_tren_pypi() == "2026.09.01"


def test_kiem_va_cap_nhat_khong_nem_khi_moi_thu_hong(paths, monkeypatch):
    def no(url, timeout):
        raise OSError("mat mang")

    monkeypatch.setattr(cn, "_tai_bytes", no)
    assert cn.kiem_va_cap_nhat(paths) is None


def test_kiem_va_cap_nhat_bo_qua_khi_da_moi_nhat(paths, monkeypatch):
    monkeypatch.setattr(cn, "ban_moi_nhat_tren_pypi", lambda timeout=10: "2000.01.01")
    goi = []
    monkeypatch.setattr(cn, "tai_ban_moi", lambda *a, **k: goi.append(1) or True)
    assert cn.kiem_va_cap_nhat(paths) is None
    assert goi == []
