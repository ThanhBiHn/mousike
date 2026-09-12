import pytest

from musicplayer.metadata import normalize_title, safe_filename, strip_accents


def test_bo_dau_tieng_viet():
    assert strip_accents("Nơi này có anh") == "noi nay co anh"
    assert strip_accents("Đường tôi chở em về") == "duong toi cho em ve"


@pytest.mark.parametrize(
    "raw,channel,expected",
    [
        (
            "[MV] Nơi này có anh - Sơn Tùng M-TP | Official Music Video",
            "Sơn Tùng M-TP Official",
            ("Sơn Tùng M-TP", "Nơi này có anh"),
        ),
        (
            "buitruonglinh - Đường tôi chở em về (Official Audio)",
            "buitruonglinh",
            ("buitruonglinh", "Đường tôi chở em về"),
        ),
        (
            "Chạy về khóc với anh",
            "ERIK - Topic",
            ("ERIK", "Chạy về khóc với anh"),
        ),
    ],
)
def test_tach_nghe_si_va_ten_bai(raw, channel, expected):
    assert normalize_title(raw, channel) == expected


def test_ten_file_an_toan():
    assert safe_filename('Bài: "test" / hai') == "Bài test  hai"
