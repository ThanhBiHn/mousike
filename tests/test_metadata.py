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


@pytest.mark.parametrize(
    "raw,channel,expected",
    [
        # Ba truong hop THAT lay tu thu vien, kem ten kenh that lay tu yt-dlp.
        # Kenh co them chu ma tieu de bo di, nen phep so khop chinh xac truot
        # va ca ba bi dao nghe si voi ten bai.
        (
            "Đao Của Anh Vừa - MCK",
            "MCK // Nger",
            ("MCK", "Đao Của Anh Vừa"),
        ),
        (
            "Một Cái Ôm - MCK",
            "MCK // Nger",
            ("MCK", "Một Cái Ôm"),
        ),
        # Ca "Huh - MCK (ft. ...)" nam o test_phan_ft_thuoc_ve_ten_bai duoi,
        # vi phan ft con phai chuyen sang ve ten bai nua.
        # Kenh co tien to thay vi hau to.
        (
            "Chạy Ngay Đi - Sơn Tùng M-TP",
            "Official Sơn Tùng M-TP",
            ("Sơn Tùng M-TP", "Chạy Ngay Đi"),
        ),
    ],
)
def test_ten_kenh_chi_chua_mot_phan_van_nhan_ra_nghe_si(raw, channel, expected):
    """Ten kenh hiem khi trung KHIT ten nghe si trong tieu de.

    "MCK // Nger" chua "MCK" nhung khong bang no. Phep so khop chinh xac truot,
    va ham roi ve gia dinh "Nghe si - Ten bai" - sai voi nhac Viet von hay dat
    nguoc thanh "Ten bai - Nghe si".
    """
    assert normalize_title(raw, channel) == expected


@pytest.mark.parametrize(
    "raw,channel",
    [
        # Mot tu ngan khong duoc khop nham vao giua mot tu khac cua ten kenh.
        ("Ta - Tôi", "Nhạc Trẻ Tuyển Chọn"),
        ("An - Yên", "Thanh Xuân Vườn Trường"),
    ],
)
def test_khong_khop_nham_vao_giua_mot_tu_khac(raw, channel):
    """So bang TAP HOP TU chu khong bang chuoi con.

    "ta" nam trong "tuyen" neu so chuoi con tho, va ham se tuong ten kenh la
    nghe si roi dao nguoc mot cach vo co.
    """
    nghe_si, ten_bai = normalize_title(raw, channel)
    assert (nghe_si, ten_bai) == tuple(raw.split(" - "))


@pytest.mark.parametrize(
    "raw,channel,expected",
    [
        (
            "Huh - MCK (ft. RPT ORIJINN & THANHDRAW)",
            "MCK // Nger",
            ("MCK", "Huh (ft. RPT ORIJINN & THANHDRAW)"),
        ),
        (
            "Bài này - Ai Đó (feat. Người Khác)",
            "Ai Đó",
            ("Ai Đó", "Bài này (feat. Người Khác)"),
        ),
        (
            "Ai Đó (with Người Khác) - Bài này",
            "Ai Đó Official",
            ("Ai Đó", "Bài này (with Người Khác)"),
        ),
    ],
)
def test_phan_ft_thuoc_ve_ten_bai_khong_thuoc_nghe_si(raw, channel, expected):
    """Nghe si la 'MCK', khong phai 'MCK (ft. RPT ORIJINN & THANHDRAW)'.

    De nguyen thi thu muc nhac tach MCK thanh hai cho khac nhau, va loc theo
    nghe si khong gom duoc cac bai cua cung mot nguoi.
    """
    assert normalize_title(raw, channel) == expected


def test_ft_o_ten_bai_thi_de_nguyen():
    """Chi chuyen khi phan ft nam o ve NGHE SI. O ve ten bai thi no dung cho."""
    assert normalize_title("MCK - Huh (ft. Ai Đó)", "MCK // Nger") == (
        "MCK",
        "Huh (ft. Ai Đó)",
    )
