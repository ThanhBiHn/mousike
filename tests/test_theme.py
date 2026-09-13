import re

from musicplayer.ui.style import sinh_qss
from musicplayer.ui.theme import MAU, SO_DO


def test_co_du_cac_mau_can_thiet():
    can = {"nen", "nen_phu", "nen_chon", "chu", "chu_mo", "nhan", "vien"}
    assert can <= set(MAU)


def test_moi_mau_la_ma_hex_hop_le():
    for ten, gia_tri in MAU.items():
        assert re.fullmatch(r"#[0-9a-fA-F]{6}", gia_tri), f"{ten} khong hop le"


def test_co_du_cac_so_do():
    can = {"sidebar_rong", "dong_cao", "bia_nho", "bia_lon", "bo_goc"}
    assert can <= set(SO_DO)


def test_so_do_khop_thiet_ke_tong():
    assert SO_DO["sidebar_rong"] == 170
    assert SO_DO["dong_cao"] == 44
    assert SO_DO["bia_nho"] == 34
    assert SO_DO["bia_lon"] == 44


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
