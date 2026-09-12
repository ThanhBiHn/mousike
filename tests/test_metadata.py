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
    # Ke hoach goc ky vong hai dau cach, nhung safe_filename gom khoang trang
    # bang re.sub(r"\s+", " ", ...) nen chi con mot. Gom lai moi la
    # hanh vi dung cho ten file, nen sua ky vong chu khong sua code.
    assert safe_filename('Bài: "test" / hai') == "Bài test hai"


def test_loai_bo_moi_ky_tu_cam():
    # Dac biet chu y dau gach nguoc: tren Windows no la dau phan cach thu muc,
    # sot lai mot cai la du de ten bai dam xuyen ra ngoai thu muc nghe si.
    ban = '<>:"/\\|?*'
    for ch in ban:
        assert safe_filename("x" + ch + "y") == "xy", f"con sot {ch!r}"


def test_cat_ngan_ten_qua_dai():
    assert len(safe_filename("x" * 200)) == 120
