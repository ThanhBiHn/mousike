import pytest

from musicplayer.__main__ import chon_duong_ytdlp
from musicplayer.paths import resolve_paths


@pytest.fixture
def paths(tmp_path):
    (tmp_path / "data").mkdir()
    return resolve_paths(tmp_path)


def dat_ban_da_tai(paths, phien_ban):
    thu_muc = paths.ytdlp_dir / "yt_dlp"
    thu_muc.mkdir(parents=True, exist_ok=True)
    (thu_muc / "version.py").write_text(
        f'__version__ = "{phien_ban}"\n', encoding="utf-8"
    )


def test_chua_tai_gi_thi_dung_ban_dong_goi(paths):
    assert chon_duong_ytdlp(paths, dung_ban_dong_goi=False) is None


def test_ban_da_tai_moi_hon_thi_dung_no(paths):
    dat_ban_da_tai(paths, "2099.12.31")
    assert chon_duong_ytdlp(paths, dung_ban_dong_goi=False) == paths.ytdlp_dir


def test_ban_da_tai_cu_hon_thi_bo_qua(paths):
    dat_ban_da_tai(paths, "2000.01.01")
    assert chon_duong_ytdlp(paths, dung_ban_dong_goi=False) is None


def test_co_dung_ban_dong_goi_thi_luon_bo_qua(paths):
    """Loi thoat khi mot ban cap nhat lam hong app."""
    dat_ban_da_tai(paths, "2099.12.31")
    assert chon_duong_ytdlp(paths, dung_ban_dong_goi=True) is None


def test_version_py_hong_thi_bo_qua(paths):
    thu_muc = paths.ytdlp_dir / "yt_dlp"
    thu_muc.mkdir(parents=True, exist_ok=True)
    (thu_muc / "version.py").write_text("rac", encoding="utf-8")
    assert chon_duong_ytdlp(paths, dung_ban_dong_goi=False) is None


def test_main_khong_import_yt_dlp_o_cap_module():
    """Diem vao phai chen sys.path TRUOC khi bat ky ai import yt_dlp.

    Import yt_dlp o cap module file nay la tu pha tinh nang cap nhat.
    """
    import ast
    import inspect

    import musicplayer.__main__ as m

    cay = ast.parse(inspect.getsource(m))
    for nut in cay.body:
        if isinstance(nut, ast.Import):
            for a in nut.names:
                assert not a.name.startswith("yt_dlp")
                assert not a.name.startswith("musicplayer.cli")
        elif isinstance(nut, ast.ImportFrom) and nut.module:
            assert not nut.module.startswith("yt_dlp")
            assert not nut.module.startswith("musicplayer.cli")
