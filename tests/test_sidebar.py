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


def test_co_du_nam_muc(thanh):
    assert thanh.khoa_cac_muc() == ["tat_ca", "gan_day", "dang_tai", "tim", "cai_dat"]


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
        MAU["chu"]
    )
    assert thanh._nhan_icon["gan_day"]._mau.name() == MAU["nhan"]
    assert thanh._nhan_chu["tat_ca"].palette().windowText().color().name() == (
        MAU["chu_vua"]
    )


def test_khoa_la_thi_khong_nem(thanh):
    thanh.chon("khong-co-khoa-nay")
    assert thanh.khoa_dang_chon() == "tat_ca"


def test_rong_dung_so_do_va_thu_gon(thanh):
    thanh.show()
    assert thanh.width() == SO_DO["sidebar_rong"]
    assert not thanh.dang_thu_gon()

    thanh.dat_thu_gon(True)
    assert thanh.dang_thu_gon()
    assert thanh.width() == SO_DO["sidebar_thu_gon"]
    assert not thanh._nhan_chu["tat_ca"].isVisible()
    assert not thanh._khung_cuon_pl.isVisible()

    thanh.dat_thu_gon(False)
    assert thanh.width() == SO_DO["sidebar_rong"]
    assert thanh._nhan_chu["tat_ca"].isVisible()
    assert thanh._khung_cuon_pl.isVisible()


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
    assert thanh.khoa_cac_muc()[-1] == "cai_dat"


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


def test_danh_sach_playlist_smart_va_keo_tha(thanh, qtbot):
    import json
    from types import SimpleNamespace
    from PySide6.QtCore import QMimeData, QPointF, Qt
    from PySide6.QtGui import QDropEvent
    from musicplayer.ui.sidebar import MIME_TRACK_IDS

    pls = [
        SimpleNamespace(id=10, name="Nhạc Chill", so_bai=5),
        SimpleNamespace(id=11, name="Luyện Tập", so_bai=2),
    ]
    thanh.dat_danh_sach_playlist(pls, playlist_dang_chon=10, loc_yeu_thich=True)
    assert set(thanh._nut_playlist.keys()) == {10, 11}
    assert thanh._nut_playlist[10].isChecked() is True
    assert thanh._nut_smart["yeu_thich"].isChecked() is True

    with qtbot.waitSignal(thanh.yeu_cau_chon_playlist, timeout=1000) as bat_pl:
        thanh._nut_playlist[11].click()
    assert bat_pl.args == [11]

    with qtbot.waitSignal(thanh.yeu_cau_chon_smart, timeout=1000) as bat_sm:
        thanh._nut_smart["nghe_nhieu"].click()
    assert bat_sm.args == ["nghe_nhieu"]

    with qtbot.waitSignal(thanh.yeu_cau_loc_yeu_thich, timeout=1000):
        thanh._nut_smart["yeu_thich"].click()

    mime = QMimeData()
    mime.setData(MIME_TRACK_IDS, json.dumps([1, 2, 3]).encode("utf-8"))
    ev = QDropEvent(
        QPointF(10.0, 10.0),
        Qt.DropAction.CopyAction,
        mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    with qtbot.waitSignal(thanh.yeu_cau_them_bai_vao_playlist, timeout=1000) as bat_drop:
        thanh._nut_playlist[10].dropEvent(ev)
    assert bat_drop.args == [10, [1, 2, 3]]


def test_vach_chi_bao_truot_theo_muc_dang_chon(thanh, monkeypatch):
    thanh.resize(SO_DO["sidebar_rong"], 480)
    thanh.show()

    y_dau = thanh._vi_tri_vach_y
    assert y_dau is not None
    assert thanh._vach.isVisible()

    # Bat chuyen dong de kiem anim endValue, va kiem vi tri vach thay doi.
    monkeypatch.setattr("musicplayer.ui.sidebar.thoi_luong_ms", lambda ms: ms)
    thanh._nut["gan_day"].click()
    assert thanh._anim_vach.endValue() > y_dau

    thanh.bo_chon_het()
    assert not thanh._vach.isVisible()

