"""Dinh vi thu muc khi da dong bang.

Chay tu ma nguon thi "thu muc hien hanh" gan nhu luon la goc du an, nen
Path(".") chay dung. Dong bang roi thi khong: nguoi dung bam dup file exe tu
File Explorer, hay mo bang shortcut co "Start in" khac, va luc do Path(".")
tro ve dau khong ai biet. Ba thu bi mat theo: data/, ffmpeg/, deno.exe.
"""

import ast
import inspect
import sys
from pathlib import Path

import pytest

from musicplayer import paths as p
from musicplayer.youtube_source import build_ydl_opts


def test_chay_tu_nguon_thi_thu_muc_app_la_goc_du_an():
    goc = p.thu_muc_app()
    assert (goc / "src" / "musicplayer" / "paths.py").exists()


def test_dong_bang_thi_thu_muc_app_la_cho_dat_exe(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "MusicPlayer.exe"))
    assert p.thu_muc_app() == tmp_path


def test_chay_tu_nguon_thi_thu_muc_kem_trung_thu_muc_app():
    assert p.thu_muc_kem() == p.thu_muc_app()


def test_dong_bang_thi_thu_muc_kem_la_MEIPASS(monkeypatch, tmp_path):
    """PyInstaller 6 do tai nguyen kem vao _internal, khong nam canh exe."""
    noi_bo = tmp_path / "_internal"
    noi_bo.mkdir()
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "MusicPlayer.exe"))
    monkeypatch.setattr(sys, "_MEIPASS", str(noi_bo), raising=False)
    assert p.thu_muc_kem() == noi_bo
    assert p.thu_muc_app() == tmp_path


def test_duong_ffmpeg_nam_trong_thu_muc_kem(monkeypatch, tmp_path):
    monkeypatch.setattr(p, "thu_muc_kem", lambda: tmp_path)
    assert p.duong_ffmpeg() == tmp_path / "ffmpeg"


def test_khong_co_deno_kem_thi_tra_None(monkeypatch, tmp_path):
    """Khong co ban kem thi de yt-dlp tu tim tren PATH nhu cu."""
    monkeypatch.setattr(p, "thu_muc_kem", lambda: tmp_path)
    assert p.duong_deno() is None


def test_co_deno_kem_thi_tra_duong_dan(monkeypatch, tmp_path):
    (tmp_path / "deno.exe").write_bytes(b"")
    monkeypatch.setattr(p, "thu_muc_kem", lambda: tmp_path)
    assert p.duong_deno() == tmp_path / "deno.exe"


def test_khong_co_deno_thi_muc_deno_khong_co_path(tmp_path):
    opts = build_ydl_opts("tv", tmp_path / "o.%(ext)s", tmp_path)
    assert opts["js_runtimes"]["deno"] == {}


def test_co_deno_thi_chi_thang_duong_dan_cho_yt_dlp(tmp_path):
    """yt-dlp tim runtime tren PATH. Ban kem khong nam tren PATH nen phai chi."""
    deno = tmp_path / "deno.exe"
    opts = build_ydl_opts("tv", tmp_path / "o.%(ext)s", tmp_path, deno_path=deno)
    assert opts["js_runtimes"]["deno"] == {"path": str(deno)}


def test_deno_khong_duoc_kem_thi_khong_them_muc_moi(tmp_path):
    """Chi chen path vao muc deno da co, khong tu bat them runtime."""
    opts = build_ydl_opts(
        "tv", tmp_path / "o.%(ext)s", tmp_path, ["node"], None, tmp_path / "deno.exe"
    )
    assert "deno" not in opts["js_runtimes"]


def _goi_resolve_paths_voi_cham(mo_dun) -> bool:
    """Co cho nao con goi resolve_paths(Path(".")) khong."""
    cay = ast.parse(inspect.getsource(mo_dun))
    for nut in ast.walk(cay):
        if not (isinstance(nut, ast.Call) and getattr(nut.func, "id", "") == "resolve_paths"):
            continue
        for doi_so in nut.args:
            if (
                isinstance(doi_so, ast.Call)
                and getattr(doi_so.func, "id", "") == "Path"
                and doi_so.args
                and isinstance(doi_so.args[0], ast.Constant)
                and doi_so.args[0].value == "."
            ):
                return True
    return False


@pytest.mark.parametrize("ten", ["musicplayer.cli", "musicplayer.__main__"])
def test_khong_con_cho_nao_dua_vao_thu_muc_hien_hanh(ten):
    import importlib

    assert not _goi_resolve_paths_voi_cham(importlib.import_module(ten))
