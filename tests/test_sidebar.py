import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

from musicplayer.ui.sidebar import Sidebar  # noqa: E402
from musicplayer.ui.theme import MAU, SO_DO  # noqa: E402


@pytest.fixture
def thanh(qtbot):
    s = Sidebar()
    qtbot.addWidget(s)
    return s


def test_co_du_bon_muc(thanh):
    assert thanh.khoa_cac_muc() == ["tat_ca", "gan_day", "dang_tai", "cai_dat"]


def test_mac_dinh_chon_muc_dau(thanh):
    assert thanh.khoa_dang_chon() == "tat_ca"


def test_bam_thi_phat_tin_hieu(thanh, qtbot):
    with qtbot.waitSignal(thanh.da_chon, timeout=1000) as bat:
        thanh._nut["gan_day"].click()
    assert bat.args == ["gan_day"]


def test_chon_bang_code_khong_phat_tin_hieu(thanh):
    """Cua so chinh goi chon() de dong bo giao dien sau khi tu doi trang.

    Khong chan tin hieu thi no thanh mot lan bam gia, va doi_muc goi vong lai
    chinh no.
    """
    nhan = []
    thanh.da_chon.connect(nhan.append)
    thanh.chon("dang_tai")
    assert nhan == []
    assert thanh.khoa_dang_chon() == "dang_tai"


def test_chi_mot_muc_duoc_chon_mot_luc(thanh):
    thanh.chon("gan_day")
    da_chon = [k for k, n in thanh._nut.items() if n.isChecked()]
    assert da_chon == ["gan_day"]


def test_muc_dang_chon_doi_mau_sang_mau_nhan(thanh):
    thanh.chon("gan_day")
    assert thanh._nhan_chu["gan_day"].palette().windowText().color().name() == (
        MAU["nhan"]
    )
    assert thanh._nhan_chu["tat_ca"].palette().windowText().color().name() == (
        MAU["chu_vua"]
    )


def test_khoa_la_thi_khong_nem(thanh):
    thanh.chon("khong-co-khoa-nay")
    assert thanh.khoa_dang_chon() == "tat_ca"


def test_rong_dung_so_do(thanh):
    assert thanh.width() == SO_DO["sidebar_rong"]


def test_co_dau_mousike_va_ten_app(thanh):
    assert thanh.nhan_ten_app.text() == "Mousike"
    assert not thanh.nhan_logo.pixmap().isNull()


def test_muc_dang_chon_khong_co_o_toi_quanh_chu(qtbot):
    """QWidget { background-color } trong QSS ap ca len QLabel con.

    Nhan trong nut se to nen `nen` de len nen `nen_chon` cua nut va hien ra
    thanh mot o toi hinh chu nhat quanh chu. Chi nhin anh chup moi thay.
    """
    from PySide6.QtGui import QColor
    from PySide6.QtWidgets import QVBoxLayout, QWidget

    from musicplayer.ui.style import sinh_qss

    goc = QWidget()
    qtbot.addWidget(goc)
    thanh = Sidebar()
    QVBoxLayout(goc).addWidget(thanh)
    goc.setStyleSheet(sinh_qss())
    goc.resize(SO_DO["sidebar_rong"], 300)
    goc.show()

    nut = thanh._nut["tat_ca"]
    anh = nut.grab().toImage()
    nen = QColor(MAU["nen"])
    lac = [
        (x, y)
        for x in range(0, anh.width(), 2)
        for y in range(0, anh.height(), 2)
        if anh.pixelColor(x, y) == nen
    ]
    assert lac == [], f"co {len(lac)} diem mau nen lot vao muc dang chon"


def test_co_muc_cai_dat_o_cuoi(thanh):
    assert thanh.khoa_cac_muc() == ["tat_ca", "gan_day", "dang_tai", "cai_dat"]


def test_badge_tai_hien_so_va_an_khi_khong_con(thanh):
    thanh.show()
    assert not thanh.nhan_badge_tai.isVisible()

    thanh.dat_badge_tai(3, 0)
    assert thanh.nhan_badge_tai.isVisible()
    assert thanh.nhan_badge_tai.text() == "3"
    assert thanh.nhan_badge_tai.objectName() == "badge_tai"

    thanh.dat_badge_tai(0, 2)
    assert thanh.nhan_badge_tai.isVisible()
    assert thanh.nhan_badge_tai.text() == "!2"
    assert thanh.nhan_badge_tai.objectName() == "badge_tai_loi"

    thanh.dat_badge_tai(0, 0)
    assert not thanh.nhan_badge_tai.isVisible()


def test_goc_nho_dang_phat_an_khi_chua_co_bai_va_hien_khi_co(thanh):
    from musicplayer.library import Track

    thanh.show()
    assert not thanh.the_dang_phat.isVisible()

    bai = Track(
        id=1,
        video_id="abc12345678",
        title="Noi nay co anh",
        artist="Son Tung M-TP",
        duration_sec=240,
        file_path="a/b.m4a",
        cover_path=None,
        source="search",
        added_at="2026-09-13T00:00:00+00:00",
    )
    thanh.dat_bai_dang_phat(bai)
    assert thanh.the_dang_phat.isVisible()
    assert "Noi nay" in thanh.ten_the.text()

    thanh.dat_bai_dang_phat(None)
    assert not thanh.the_dang_phat.isVisible()


def test_the_dang_phat_doi_nhan_theo_trang_thai(thanh):
    thanh.dat_trang_thai_phat(True)
    assert "ĐANG PHÁT" in thanh.nhan_tieu_de_the.text()

    thanh.dat_trang_thai_phat(False)
    assert "TẠM DỪNG" in thanh.nhan_tieu_de_the.text()


def test_vach_chi_bao_truot_theo_muc_dang_chon(thanh):
    thanh.resize(SO_DO["sidebar_rong"], 480)
    thanh.show()

    y_dau = thanh._vi_tri_vach_y
    assert y_dau is not None
    assert thanh._vach.isVisible()

    thanh._nut["gan_day"].click()
    assert thanh._anim_vach.endValue() > y_dau

    thanh.bo_chon_het()
    assert not thanh._vach.isVisible()

