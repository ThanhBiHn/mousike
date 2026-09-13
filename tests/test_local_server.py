import json
import os
import urllib.error
import urllib.request

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

from musicplayer.local_server import (  # noqa: E402
    HEADER_TOKEN,
    CauNoi,
    LocalServer,
)

TOKEN = "token-thu-nghiem-rat-dai-de-khong-doan-duoc"
ID = "FN7ALfpGxiI"
URL = f"https://www.youtube.com/watch?v={ID}"


@pytest.fixture
def server(qtbot):
    cau_noi = CauNoi()
    # Cong 0 de he dieu hanh tu chon cong ranh, khong dam vao 47823 that.
    s = LocalServer(TOKEN, cau_noi, cong=0)
    assert s.bat_dau() is True
    s._cau_noi = cau_noi
    yield s
    s.dung()


def goi(server, duong, phuong_thuc="GET", body=None, token=TOKEN, origin=None):
    url = f"http://127.0.0.1:{server.cong_that}{duong}"
    du_lieu = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=du_lieu, method=phuong_thuc)
    if token is not None:
        req.add_header(HEADER_TOKEN, token)
    if origin is not None:
        req.add_header("Origin", origin)
    if du_lieu is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def test_ping_tra_200(server):
    ma, than = goi(server, "/ping")
    assert ma == 200
    assert json.loads(than)["ok"] is True


def test_add_hop_le_tra_202(server):
    ma, _ = goi(server, "/add", "POST", {"url": URL})
    assert ma == 202


def test_add_phat_tin_hieu_voi_url(server, qtbot):
    with qtbot.waitSignal(server._cau_noi.yeu_cau_them, timeout=5000) as bat:
        goi(server, "/add", "POST", {"url": URL})
    assert bat.args[0] == URL


def test_thieu_token_tra_403(server):
    ma, _ = goi(server, "/add", "POST", {"url": URL}, token=None)
    assert ma == 403


def test_sai_token_tra_403(server):
    ma, _ = goi(server, "/add", "POST", {"url": URL}, token="sai-be-bet")
    assert ma == 403


def test_origin_youtube_duoc_chap_nhan(server):
    ma, _ = goi(server, "/add", "POST", {"url": URL},
                origin="https://www.youtube.com")
    assert ma == 202


def test_origin_music_youtube_duoc_chap_nhan(server):
    ma, _ = goi(server, "/add", "POST", {"url": URL},
                origin="https://music.youtube.com")
    assert ma == 202


def test_origin_extension_duoc_chap_nhan(server):
    """Thiet ke tong chi cho youtube.com, nhung service worker cua extension
    gui Origin la chrome-extension:// - luat cu se chan dung cai extension no
    duoc viet ra de phuc vu."""
    ma, _ = goi(server, "/add", "POST", {"url": URL},
                origin="chrome-extension://abcdefghijklmnop")
    assert ma == 202


def test_origin_la_bi_tu_choi(server):
    ma, _ = goi(server, "/add", "POST", {"url": URL},
                origin="https://ke-xau.example.com")
    assert ma == 403


def test_json_hong_tra_400(server):
    url = f"http://127.0.0.1:{server.cong_that}/add"
    req = urllib.request.Request(url, data=b"khong-phai-json", method="POST")
    req.add_header(HEADER_TOKEN, TOKEN)
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            ma = r.status
    except urllib.error.HTTPError as e:
        ma = e.code
    assert ma == 400


def test_url_khong_phai_youtube_tra_400(server):
    ma, _ = goi(server, "/add", "POST", {"url": "https://example.com/abc"})
    assert ma == 400


def test_duong_la_tra_404(server):
    ma, _ = goi(server, "/khong-co-duong-nay")
    assert ma == 404


def test_preflight_tra_du_header_PNA(server):
    url = f"http://127.0.0.1:{server.cong_that}/add"
    req = urllib.request.Request(url, method="OPTIONS")
    req.add_header("Origin", "chrome-extension://abcdefghijklmnop")
    req.add_header("Access-Control-Request-Private-Network", "true")
    with urllib.request.urlopen(req, timeout=5) as r:
        assert r.status == 204
        assert r.headers.get("Access-Control-Allow-Private-Network") == "true"
        assert r.headers.get("Access-Control-Allow-Origin")
        assert HEADER_TOKEN.lower() in (
            r.headers.get("Access-Control-Allow-Headers") or ""
        ).lower()


def test_cong_bi_chiem_thi_tra_False_chu_khong_nem(qtbot):
    """Khong duoc lam sap app vi mot cong ban."""
    a = LocalServer(TOKEN, CauNoi(), cong=0)
    assert a.bat_dau() is True
    b = LocalServer(TOKEN, CauNoi(), cong=a.cong_that)
    assert b.bat_dau() is False
    a.dung()
    b.dung()


def test_chi_bind_127_0_0_1(server):
    """Khong duoc mo ra mang LAN."""
    assert server._httpd.server_address[0] == "127.0.0.1"
