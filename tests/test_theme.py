import re

import pytest

from musicplayer.ui.style import sinh_qss
from musicplayer.ui.theme import (
    BANG_NEN,
    BO_MAU_NHAN,
    CO_CHU,
    MAU,
    SO_DO,
    anh_xa_cau_hinh_mau,
    ap_dung_theme,
    che_do_windows,
)


def test_co_du_cac_mau_can_thiet():
    can = {
        "nen",
        "nen_phu",
        "nen_noi",
        "nen_chon",
        "vien",
        "chu",
        "chu_vua",
        "chu_mo",
        "nhan",
        "nhan_sang",
        "nhan_toi",
        "tren_nhan",
        "loi",
    }
    assert can <= set(MAU)


def test_moi_mau_la_ma_hex_hop_le():
    for ten, gia_tri in MAU.items():
        assert re.fullmatch(r"#[0-9a-fA-F]{6}", gia_tri), f"{ten} khong hop le"


def test_co_du_cac_so_do():
    can = {"sidebar_rong", "dong_cao", "bia_nho", "bia_lon", "bo_goc"}
    assert can <= set(SO_DO)


def test_so_do_khop_spec_4a():
    assert SO_DO["titlebar_cao"] == 52
    assert SO_DO["sidebar_rong"] == 224
    assert SO_DO["sidebar_thu_gon"] == 64
    assert SO_DO["dong_cao"] == 56
    assert SO_DO["bia_nho"] == 42
    assert SO_DO["bia_lon"] == 48
    assert SO_DO["thanh_duoi_cao"] == 76


def test_qss_chua_dung_ma_mau_cua_theme():
    """Day la soi day noi theme.py voi QSS.

    Dut day thi doi mau o theme.py se khong con anh huong gi toi widget, va
    khong co test nao khac bat duoc chuyen do.
    """
    qss = sinh_qss()
    for ten, gia_tri in MAU.items():
        assert gia_tri in qss, f"QSS thieu mau {ten} ({gia_tri})"


def test_qss_khong_con_cho_trong_chua_thay():
    """QSS that su co dau ngoac nhon cua CSS, nhung khong duoc con {ten_bien}."""
    con_sot = re.findall(r"\{[a-z_]+\}", sinh_qss())
    assert con_sot == [], f"con cho trong chua thay: {con_sot}"


def test_qss_khong_hardcode_mau_la():
    """Moi ma mau trong QSS phai den tu theme.py, khong duoc go thang."""
    hop_le = {v.lower() for v in MAU.values()}
    trong_qss = {m.lower() for m in re.findall(r"#[0-9a-fA-F]{6}", sinh_qss())}
    assert trong_qss <= hop_le, f"mau la trong QSS: {trong_qss - hop_le}"


def _kenh(v):
    v = v / 255.0
    return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4


def _do_sang(hx):
    hx = hx.lstrip("#")
    r, g, b = (int(hx[i : i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * _kenh(r) + 0.7152 * _kenh(g) + 0.0722 * _kenh(b)


def ti_so_tuong_phan(a: str, b: str) -> float:
    la, lb = _do_sang(a), _do_sang(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


CAP_TUONG_PHAN = [
    ("chu", "nen", 4.5),
    ("chu", "nen_chon", 4.5),
    ("chu_vua", "nen", 4.5),
    ("chu_vua", "nen_chon", 4.5),
    ("chu_mo", "nen", 3.0),
    ("chu_mo", "nen_phu", 3.0),
    ("nhan", "nen", 4.5),
    ("nhan", "nen_chon", 4.5),
    ("tren_nhan", "nhan", 4.5),
    ("loi", "nen", 4.5),
]


@pytest.mark.parametrize("truoc,sau,can", CAP_TUONG_PHAN)
def test_tuong_phan_dat_chuan(truoc, sau, can):
    """Bang mau trong spec la mot phep do, khong phai mot loi hua.

    Doi mau ma tut chuan thi test nay do - do la ca diem cua no.
    """
    thuc = ti_so_tuong_phan(MAU[truoc], MAU[sau])
    assert thuc >= can, f"{truoc} tren {sau}: {thuc:.2f}:1, can {can}:1"


def test_co_du_thang_chu():
    assert set(CO_CHU) == {"lon", "vua", "thuong", "nho", "rat_nho"}
    # Thang phai giam dan, khong duoc co hai muc bang nhau - hai muc bang nhau
    # la khong co phan cap, dung thu dang muon sua.
    gia_tri = [CO_CHU[k] for k in ("lon", "vua", "thuong", "nho", "rat_nho")]
    assert gia_tri == sorted(gia_tri, reverse=True)
    assert len(set(gia_tri)) == len(gia_tri)


@pytest.mark.parametrize("che_do", list(BANG_NEN.keys()))
@pytest.mark.parametrize("mau_nhan", list(BO_MAU_NHAN.keys()))
def test_10_to_hop_toi_sang_dat_wcag_va_qss_sach(che_do, mau_nhan):
    """Ca 5 mau nhan x 2 che do Toi/Sang phai dat WCAG AA va sinh QSS khong loi."""
    ap_dung_theme(che_do_mau=che_do, mau_nhan=mau_nhan)
    for truoc, sau, can in CAP_TUONG_PHAN:
        thuc = ti_so_tuong_phan(MAU[truoc], MAU[sau])
        assert thuc >= can, (
            f"{che_do}/{mau_nhan} {truoc} tren {sau}: {thuc:.2f}:1 < {can}:1"
        )
    qss = sinh_qss()
    assert re.findall(r"\{[a-z_]+\}", qss) == []
    hop_le = {v.lower() for v in MAU.values()}
    trong_qss = {m.lower() for m in re.findall(r"#[0-9a-fA-F]{6}", qss)}
    assert trong_qss <= hop_le


def test_che_do_windows_va_anh_xa_cau_hinh_cu(monkeypatch):
    assert che_do_windows() in ("toi", "sang")
    monkeypatch.setattr("sys.platform", "linux")
    assert che_do_windows() == "toi"

    assert anh_xa_cau_hinh_mau({"theme": "obsidian"}) == ("he_thong", "cobalt")
    assert anh_xa_cau_hinh_mau({"theme": "rose"}) == ("he_thong", "coral")
    assert anh_xa_cau_hinh_mau({"che_do_mau": "sang", "mau_nhan": "emerald"}) == (
        "sang",
        "emerald",
    )
