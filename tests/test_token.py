import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

from musicplayer.config import DEFAULTS, lay_token, load_config  # noqa: E402
from musicplayer.paths import resolve_paths  # noqa: E402
from musicplayer.ui.tray import TrayIcon  # noqa: E402


@pytest.fixture
def paths(tmp_path):
    (tmp_path / "data").mkdir()
    return resolve_paths(tmp_path)


def test_config_co_ba_khoa_moi():
    assert DEFAULTS["server_token"] == ""
    assert DEFAULTS["local_server_enabled"] is True
    assert DEFAULTS["clipboard_watch_enabled"] is True


def test_sinh_token_lan_dau(paths):
    token = lay_token(paths)
    assert len(token) >= 32
    assert load_config(paths)["server_token"] == token


def test_lan_sau_tra_dung_token_cu(paths):
    lan_dau = lay_token(paths)
    assert lay_token(paths) == lan_dau


def test_token_khac_nhau_giua_hai_may(tmp_path):
    """Token phai ngau nhien, khong duoc la hang so trong ma nguon."""
    a = tmp_path / "a"
    b = tmp_path / "b"
    for d in (a, b):
        (d / "data").mkdir(parents=True)
    assert lay_token(resolve_paths(a)) != lay_token(resolve_paths(b))


def test_khay_co_muc_sao_chep_token(qtbot):
    khay = TrayIcon()
    nhan = [h.text() for h in khay.contextMenu().actions() if h.text()]
    assert any("token" in t.lower() for t in nhan)
    khay.hide()


def test_bam_sao_chep_token_phat_tin_hieu(qtbot):
    khay = TrayIcon()
    with qtbot.waitSignal(khay.yeu_cau_sao_chep_token, timeout=1000):
        khay.hanh_dong_token.trigger()
    khay.hide()


def test_khay_khong_tu_doc_config():
    """TrayIcon chi phat y dinh, tang noi moi quyet dinh lam gi."""
    import ast
    import inspect
    import textwrap

    cay = ast.parse(textwrap.dedent(inspect.getsource(TrayIcon)))
    ten = {n.id for n in ast.walk(cay) if isinstance(n, ast.Name)}
    ten |= {n.attr for n in ast.walk(cay) if isinstance(n, ast.Attribute)}
    for cam in ("load_config", "lay_token", "config"):
        assert cam not in ten, f"TrayIcon dang tu doc config: {cam}"
