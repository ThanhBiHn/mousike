import json
import os
import urllib.error
import urllib.parse
import urllib.request

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

from musicplayer.local_server import (  # noqa: E402
    HEADER_TOKEN,
    CauNoi,
    LocalServer,
    TapVideoDaCo,
)

TOKEN = "token-thu-nghiem-rat-dai-de-khong-doan-duoc"
ID = "FN7ALfpGxiI"
URL = f"https://www.youtube.com/watch?v={ID}"


@pytest.fixture
def tap():
    return TapVideoDaCo([ID])


@pytest.fixture
def server(qtbot, tap):
    cau_noi = CauNoi()
    s = LocalServer(TOKEN, cau_noi, cong=0, da_co=tap)
    assert s.bat_dau() is True
    s.cau_noi_thu = cau_noi
    yield s
    s.dung()


def goi(server, duong, phuong_thuc="GET", body=None, token=TOKEN):
    url = f"http://127.0.0.1:{server.cong_that}{duong}"
    du_lieu = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=du_lieu, method=phuong_thuc)
    if token is not None:
        req.add_header(HEADER_TOKEN, token)
    if du_lieu is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def _status(server, url, token=TOKEN):
    return goi(server, "/status?" + urllib.parse.urlencode({"url": url}), token=token)


def test_status_bai_da_co_tra_true(server):
    assert _status(server, URL) == (200, {"da_co": True})


def test_status_bai_chua_co_tra_false(server):
    assert _status(server, "https://youtu.be/AAAAAAAAAAA") == (200, {"da_co": False})


def test_status_thieu_token_tra_403(server):
    code, _ = _status(server, URL, token=None)
    assert code == 403


def test_status_link_khong_phai_youtube_tra_400(server):
    code, _ = _status(server, "https://example.com/abc")
    assert code == 400


def test_add_bai_da_co_tra_200_va_khong_xep_lai(server, qtbot):
    phat = []
    server.cau_noi_thu.yeu_cau_them.connect(lambda url: phat.append(url))
    code, than = goi(server, "/add", "POST", {"url": URL})
    assert code == 200 and than == {"ok": True, "da_co": True}
    assert phat == []


def test_add_bai_moi_tra_202_va_xep_hang(server, qtbot):
    phat = []
    server.cau_noi_thu.yeu_cau_them.connect(lambda url: phat.append(url))
    code, than = goi(server, "/add", "POST", {"url": "https://youtu.be/BBBBBBBBBBB"})
    assert code == 202 and than["da_co"] is False
    # Tin hieu di tu luong server sang luong chinh qua hang doi su kien: cho no toi.
    qtbot.waitUntil(lambda: phat == ["https://youtu.be/BBBBBBBBBBB"], timeout=2000)


def test_tap_cap_nhat_duoc_tu_luong_khac(server, tap):
    assert _status(server, "https://youtu.be/CCCCCCCCCCC") == (200, {"da_co": False})
    tap.cap_nhat([ID, "CCCCCCCCCCC"])
    assert _status(server, "https://youtu.be/CCCCCCCCCCC") == (200, {"da_co": True})


def test_khong_truyen_da_co_thi_hanh_vi_cu(qtbot):
    # Khong co nguon "da co": moi bai deu coi la chua co, nhu truoc day.
    s = LocalServer(TOKEN, CauNoi(), cong=0)
    assert s.bat_dau() is True
    try:
        assert _status(s, URL) == (200, {"da_co": False})
    finally:
        s.dung()


def test_tap_tra_dung_id_va_khong_nho_id_cu_sau_khi_cap_nhat():
    tap = TapVideoDaCo()
    tap.cap_nhat(["a" * 11])
    assert tap("a" * 11) is True
    assert tap("b" * 11) is False
    tap.cap_nhat(["b" * 11])
    assert tap("a" * 11) is False
