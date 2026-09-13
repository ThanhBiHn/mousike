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

    cam = ("yt_dlp", "musicplayer.cli")

    def kiem(ten: str) -> None:
        assert not ten.startswith(cam), f"import o cap module: {ten}"

    cay = ast.parse(inspect.getsource(m))
    for nut in cay.body:
        if isinstance(nut, ast.Import):
            for a in nut.names:
                kiem(a.name)
        elif isinstance(nut, ast.ImportFrom) and nut.module:
            kiem(nut.module)
            # "from musicplayer import cli" co module la "musicplayer" - ghep
            # ten lai moi thay. Thieu buoc nay la canh gac co lo thung.
            for a in nut.names:
                kiem(f"{nut.module}.{a.name}")


def test_khong_co_doi_so_thi_mo_giao_dien(monkeypatch):
    """Bam dup file exe la cach nguoi dung se mo app.

    Khong co doi so thi argparse (required=True) in usage ra stderr roi thoat
    ma 2. Ban dong bang dung console=False khong co stderr, nen no chet im
    lang - khong cua so, khong loi, khong gi ca.
    """
    import musicplayer.cli as c
    import musicplayer.__main__ as m

    da_nhan = []
    monkeypatch.setattr(c, "main", lambda argv: da_nhan.append(argv) or 0)
    assert m.main([]) == 0
    assert da_nhan == [["gui"]]


def test_co_doi_so_thi_giu_nguyen(monkeypatch):
    import musicplayer.cli as c
    import musicplayer.__main__ as m

    da_nhan = []
    monkeypatch.setattr(c, "main", lambda argv: da_nhan.append(argv) or 0)
    m.main(["list"])
    assert da_nhan == [["list"]]


def test_co_dung_ban_dong_goi_van_mo_giao_dien(monkeypatch):
    """Go co ra roi thi doi so con lai rong - van phai thanh gui."""
    import musicplayer.cli as c
    import musicplayer.__main__ as m

    da_nhan = []
    monkeypatch.setattr(c, "main", lambda argv: da_nhan.append(argv) or 0)
    m.main(["--use-bundled-ytdlp"])
    assert da_nhan == [["gui"]]


def test_luong_ra_None_thi_duoc_thay_the(monkeypatch):
    """console=False thi sys.stdout la None. print() luc do nem AttributeError.

    Nhat ky that di qua cai_dat_log vao data/logs/app.log, nen o day chi can
    khong cho mot cau print lac lam sap app.
    """
    import sys

    import musicplayer.__main__ as m

    monkeypatch.setattr(sys, "stdout", None)
    monkeypatch.setattr(sys, "stderr", None)
    m._bao_ve_luong_ra()
    assert sys.stdout is not None and sys.stderr is not None
    print("khong duoc nem", file=sys.stderr)
