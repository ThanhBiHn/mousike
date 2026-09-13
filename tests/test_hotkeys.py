import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

from musicplayer.ui.hotkeys import (  # noqa: E402
    ID_PHIM,
    MA_PHIM,
    MediaHotkeys,
    hanh_dong_cho_id,
)


def test_co_du_ba_phim():
    assert set(MA_PHIM) == {"phat_dung", "bai_sau", "bai_truoc"}


def test_ma_phim_dung_gia_tri_windows():
    assert MA_PHIM["phat_dung"] == 0xB3  # VK_MEDIA_PLAY_PAUSE
    assert MA_PHIM["bai_sau"] == 0xB0  # VK_MEDIA_NEXT_TRACK
    assert MA_PHIM["bai_truoc"] == 0xB1  # VK_MEDIA_PREV_TRACK


def test_moi_phim_mot_id_rieng():
    assert len(set(ID_PHIM.values())) == 3


def test_id_da_dang_ky_tra_dung_hanh_dong():
    for ten, ma_id in ID_PHIM.items():
        assert hanh_dong_cho_id(ma_id) == ten


def test_id_la_tra_none():
    assert hanh_dong_cho_id(9999) is None
    assert hanh_dong_cho_id(-1) is None


@pytest.fixture
def phim(qtbot):
    """Dang ky gia: khong goi that vao Windows."""
    da_dang_ky = []

    def dang_ky(ma_id, ma_phim):
        da_dang_ky.append((ma_id, ma_phim))
        return True

    h = MediaHotkeys(dang_ky=dang_ky, go_dang_ky=lambda ma_id: True)
    h._da_dang_ky_gia = da_dang_ky
    yield h
    h.dung()


def test_dang_ky_duoc_ca_ba_phim(phim):
    assert sorted(phim.bat_dau()) == ["bai_sau", "bai_truoc", "phat_dung"]
    assert len(phim._da_dang_ky_gia) == 3


def test_mot_phim_that_bai_thi_van_dang_ky_cac_phim_con_lai(qtbot):
    """App khac co the da chiem phim tu truoc. Khong duoc lam sap app."""

    def dang_ky(ma_id, ma_phim):
        return ma_phim != MA_PHIM["bai_sau"]

    h = MediaHotkeys(dang_ky=dang_ky, go_dang_ky=lambda ma_id: True)
    duoc = h.bat_dau()
    assert "bai_sau" not in duoc
    assert "phat_dung" in duoc
    assert "bai_truoc" in duoc
    h.dung()


def test_ca_ba_that_bai_cung_khong_sap(qtbot):
    h = MediaHotkeys(dang_ky=lambda a, b: False, go_dang_ky=lambda a: True)
    assert h.bat_dau() == []
    h.dung()


def test_kich_hoat_phat_tin_hieu_dung(phim, qtbot):
    with qtbot.waitSignal(phim.phat_dung, timeout=1000):
        phim.kich_hoat("phat_dung")
    with qtbot.waitSignal(phim.bai_sau, timeout=1000):
        phim.kich_hoat("bai_sau")
    with qtbot.waitSignal(phim.bai_truoc, timeout=1000):
        phim.kich_hoat("bai_truoc")


def test_kich_hoat_ten_la_thi_khong_no(phim):
    phim.kich_hoat("khong-co-thuc")


def test_dung_thi_go_het_dang_ky(qtbot):
    da_go = []
    h = MediaHotkeys(
        dang_ky=lambda a, b: True,
        go_dang_ky=lambda ma_id: da_go.append(ma_id) or True,
    )
    h.bat_dau()
    h.dung()
    assert len(da_go) == 3


def test_dung_hai_lan_khong_no(qtbot):
    h = MediaHotkeys(dang_ky=lambda a, b: True, go_dang_ky=lambda a: True)
    h.bat_dau()
    h.dung()
    h.dung()


def test_chi_go_nhung_phim_dang_ky_duoc(qtbot):
    """Go dang ky mot phim chua bao gio dang ky duoc la goi thua vao Windows."""
    da_go = []
    h = MediaHotkeys(
        dang_ky=lambda ma_id, ma_phim: ma_phim == MA_PHIM["phat_dung"],
        go_dang_ky=lambda ma_id: da_go.append(ma_id) or True,
    )
    h.bat_dau()
    h.dung()
    assert da_go == [ID_PHIM["phat_dung"]]


def test_thu_tu_ke_thua_cho_phep_phat_tin_hieu(qtbot):
    """QObject phai dung TRUOC QAbstractNativeEventFilter.

    Viet nguoc lai se nem RuntimeError: Signal source has been deleted ngay
    khi phat tin hieu dau tien. Da kiem chung ca hai thu tu.
    """
    from PySide6.QtCore import QAbstractNativeEventFilter, QObject

    mro = MediaHotkeys.__mro__
    assert mro.index(QObject) < mro.index(QAbstractNativeEventFilter)

    h = MediaHotkeys(dang_ky=lambda a, b: True, go_dang_ky=lambda a: True)
    nhan = []
    h.phat_dung.connect(lambda: nhan.append(1))
    h.phat_dung.emit()
    assert nhan == [1]
    h.dung()
