import pytest

from musicplayer.url_parse import video_id_tu_url

ID = "FN7ALfpGxiI"


@pytest.mark.parametrize(
    "url",
    [
        f"https://www.youtube.com/watch?v={ID}",
        f"http://www.youtube.com/watch?v={ID}",
        f"https://youtube.com/watch?v={ID}",
        f"https://m.youtube.com/watch?v={ID}",
        f"https://music.youtube.com/watch?v={ID}",
        f"https://youtu.be/{ID}",
        f"https://www.youtube.com/watch?v={ID}&list=PLabc&index=2",
        f"https://www.youtube.com/watch?v={ID}&t=42s",
        f"https://youtu.be/{ID}?t=42",
        f"https://www.youtube.com/shorts/{ID}",
        f"  https://www.youtube.com/watch?v={ID}  ",
    ],
)
def test_boc_duoc_video_id(url):
    assert video_id_tu_url(url) == ID


@pytest.mark.parametrize(
    "text",
    [
        "",
        "   ",
        "khong phai link",
        "https://example.com/watch?v=FN7ALfpGxiI",
        "https://www.youtube.com/",
        "https://www.youtube.com/watch?v=qua-ngan",
        "https://vimeo.com/123456",
    ],
)
def test_khong_phai_link_youtube(text):
    assert video_id_tu_url(text) is None


def test_boc_duoc_link_nam_trong_doan_van():
    chu = f"nghe thu bai nay https://youtu.be/{ID} hay lam"
    assert video_id_tu_url(chu) == ID


def test_url_parse_khong_dinh_Qt():
    import ast
    import inspect

    import musicplayer.url_parse as m

    cay = ast.parse(inspect.getsource(m))
    nhap = set()
    for n in ast.walk(cay):
        if isinstance(n, ast.Import):
            nhap |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module:
            nhap.add(n.module.split(".")[0])
    assert "PySide6" not in nhap
