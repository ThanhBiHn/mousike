import pytest

from musicplayer import youtube_source
from musicplayer.url_parse import playlist_id_tu_url, url_danh_sach_tu_text, video_id_tu_url
from musicplayer.youtube_source import YouTubeSource, build_flat_opts

PL = "PLabcDEF_123-xyz"


@pytest.mark.parametrize(
    "url",
    [
        f"https://www.youtube.com/playlist?list={PL}",
        f"https://youtube.com/playlist?list={PL}",
        f"https://music.youtube.com/playlist?list={PL}",
        f"  https://www.youtube.com/playlist?list={PL}&si=abc  ",
        f"https://www.youtube.com/playlist?si=abc&list={PL}",
    ],
)
def test_boc_duoc_playlist_id(url):
    assert playlist_id_tu_url(url) == PL


@pytest.mark.parametrize(
    "text",
    [
        "",
        "khong phai link",
        f"https://www.youtube.com/watch?v=FN7ALfpGxiI&list={PL}",
        "https://www.youtube.com/@ten_kenh/videos",
        f"https://example.com/playlist?list={PL}",
    ],
)
def test_khong_nhan_nham_playlist(text):
    assert playlist_id_tu_url(text) is None


def test_link_watch_co_list_van_la_mot_bai_khi_boc_video_id():
    # Duong video_id (clipboard, extension) van coi day la mot bai.
    text = f"https://www.youtube.com/watch?v=FN7ALfpGxiI&list={PL}"
    assert video_id_tu_url(text) == "FN7ALfpGxiI"
    assert playlist_id_tu_url(text) is None


@pytest.mark.parametrize(
    "text, ket_qua",
    [
        # Mix tu dong: phai giu dang watch, /playlist se bi YouTube tu choi.
        (
            "https://www.youtube.com/watch?v=q8zsrBrbPLE&list=RDq8zsrBrbPLE&start_radio=1",
            "https://www.youtube.com/watch?v=q8zsrBrbPLE&list=RDq8zsrBrbPLE",
        ),
        # Thu tu tham so khac thi van nhan dung.
        (
            "https://www.youtube.com/watch?list=PLabc&v=FN7ALfpGxiI",
            "https://www.youtube.com/watch?v=FN7ALfpGxiI&list=PLabc",
        ),
        (
            f"https://www.youtube.com/playlist?list={PL}",
            f"https://www.youtube.com/playlist?list={PL}",
        ),
    ],
)
def test_url_danh_sach(text, ket_qua):
    assert url_danh_sach_tu_text(text) == ket_qua


@pytest.mark.parametrize(
    "text",
    [
        "https://www.youtube.com/watch?v=FN7ALfpGxiI",  # chi la mot bai
        "https://youtu.be/FN7ALfpGxiI?list=PLabc",  # khong phai watch
        "tim bai hat",
        "",
    ],
)
def test_url_danh_sach_khong_nhan_nham(text):
    assert url_danh_sach_tu_text(text) is None


def test_opts_mac_dinh_khong_dung_cookie():
    opts = build_flat_opts()
    assert opts["extract_flat"] == "in_playlist"
    assert opts["skip_download"] is True
    assert "cookiesfrombrowser" not in opts


def test_opts_gioi_han_200_bai():
    assert build_flat_opts()["playlistend"] == 200 == youtube_source.MAX_DANH_SACH


def test_opts_bat_cookie_chrome():
    assert build_flat_opts(cookies_from_browser=True)["cookiesfrombrowser"] == ("chrome",)


class _FakeYDL:
    lan_goi = []
    info = {}

    def __init__(self, opts):
        _FakeYDL.lan_goi.append(opts)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def extract_info(self, url, download):
        _FakeYDL.lan_goi.append((url, download))
        return _FakeYDL.info


@pytest.fixture
def fake_ydl(monkeypatch):
    _FakeYDL.lan_goi = []
    _FakeYDL.info = {}
    monkeypatch.setattr(youtube_source.yt_dlp, "YoutubeDL", _FakeYDL)
    return _FakeYDL


def _nguon():
    # Bo qua __init__ de khong dung build() cua Google API.
    return YouTubeSource.__new__(YouTubeSource)


def test_liet_ke_playlist_khong_tai(fake_ydl):
    fake_ydl.info = {
        "entries": [
            {"id": "aaaaaaaaaaa", "title": "Bai 1", "channel": "Ca si A", "duration": 200, "view_count": 5},
            {"id": "bbbbbbbbbbb", "title": "Bai 2", "uploader": "Ca si B"},
        ]
    }
    url = f"https://www.youtube.com/playlist?list={PL}"
    ket_qua = _nguon().list_playlist(url)
    assert [r.video_id for r in ket_qua] == ["aaaaaaaaaaa", "bbbbbbbbbbb"]
    assert ket_qua[0].channel == "Ca si A" and ket_qua[0].duration_sec == 200
    assert ket_qua[1].channel == "Ca si B" and ket_qua[1].duration_sec == 0
    # Lan goi cuoi cung la liet ke, khong tai.
    assert fake_ydl.lan_goi[-1] == (url, False)


def test_mix_di_qua_link_watch(fake_ydl):
    fake_ydl.info = {"entries": [{"id": "q8zsrBrbPLE", "title": "Mix 1"}]}
    url = "https://www.youtube.com/watch?v=q8zsrBrbPLE&list=RDq8zsrBrbPLE"
    assert [r.video_id for r in _nguon().list_playlist(url)] == ["q8zsrBrbPLE"]
    assert fake_ydl.lan_goi[-1] == (url, False)


def test_bo_qua_video_bi_xoa(fake_ydl):
    fake_ydl.info = {"entries": [None, {"title": "khong co id"}, {"id": "ccccccccccc", "title": "Con"}]}
    url = f"https://www.youtube.com/playlist?list={PL}"
    assert [r.video_id for r in _nguon().list_playlist(url)] == ["ccccccccccc"]


def test_playlist_rong(fake_ydl):
    fake_ydl.info = {}
    assert _nguon().list_playlist(f"https://www.youtube.com/playlist?list={PL}") == []


def test_public_playlist_does_not_open_chrome_even_when_opted_in(fake_ydl):
    fake_ydl.info = {"entries": [{"id": "aaaaaaaaaaa"}]}
    url = f"https://www.youtube.com/playlist?list={PL}"
    assert _nguon().list_playlist(url, cookies_from_browser=True)
    assert "cookiesfrombrowser" not in fake_ydl.lan_goi[0]


def test_private_playlist_uses_chrome_only_after_auth_error(fake_ydl, monkeypatch):
    def extract_info(self, url, download):
        if len(fake_ydl.lan_goi) == 1:
            raise youtube_source.yt_dlp.utils.DownloadError("This playlist is private")
        return {"entries": [{"id": "aaaaaaaaaaa"}]}

    monkeypatch.setattr(fake_ydl, "extract_info", extract_info)
    url = f"https://www.youtube.com/playlist?list={PL}"
    assert _nguon().list_playlist(url, cookies_from_browser=True)
    assert fake_ydl.lan_goi[1]["cookiesfrombrowser"] == ("chrome",)
