import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PySide6.QtWidgets import QSystemTrayIcon  # noqa: E402

from musicplayer.library import Track  # noqa: E402
from musicplayer.ui.logo import icon_app  # noqa: E402
from musicplayer.ui.tray import TrayIcon  # noqa: E402


def make_track(title="Noi nay co anh", artist="Son Tung M-TP"):
    return Track(
        id=1,
        video_id="abc",
        title=title,
        artist=artist,
        duration_sec=278,
        file_path="a/b.m4a",
        cover_path=None,
        source="search",
        added_at="2026-09-13T00:00:00+00:00",
    )


@pytest.fixture
def khay(qtbot):
    t = TrayIcon()
    yield t
    t.hide()


def test_icon_ve_ra_khong_rong(qapp):
    # Can qapp: QPixmap doi phai co QApplication ton tai truoc, khong thi Qt
    # sap cung chu khong nem ngoai le.
    assert icon_app().isNull() is False


def test_icon_co_kich_thuoc_dung(qapp):
    assert icon_app().pixmap(32, 32).width() == 32


def test_khay_co_icon(khay):
    assert khay.icon().isNull() is False


def test_tooltip_mac_dinh_khi_chua_phat_gi(khay):
    assert khay.toolTip() == "Mousike"


def test_tooltip_doi_theo_bai(khay):
    khay.cap_nhat_bai(make_track())
    assert "Noi nay co anh" in khay.toolTip()
    assert "Son Tung M-TP" in khay.toolTip()


def test_tooltip_ve_mac_dinh_khi_khong_con_bai(khay):
    khay.cap_nhat_bai(make_track())
    khay.cap_nhat_bai(None)
    assert khay.toolTip() == "Mousike"


def test_nhan_nut_phat_doi_theo_trang_thai(khay):
    khay.cap_nhat_trang_thai("playing")
    dang_phat = khay.hanh_dong_phat.text()
    khay.cap_nhat_trang_thai("paused")
    assert khay.hanh_dong_phat.text() != dang_phat


def test_menu_co_du_sau_muc(khay):
    nhan = [h.text() for h in khay.contextMenu().actions() if h.text()]
    assert len(nhan) == 6


def test_bam_phat_trong_menu_phat_tin_hieu(khay, qtbot):
    with qtbot.waitSignal(khay.yeu_cau_phat_dung, timeout=1000):
        khay.hanh_dong_phat.trigger()


def test_bam_bai_sau_va_bai_truoc(khay, qtbot):
    with qtbot.waitSignal(khay.yeu_cau_bai_sau, timeout=1000):
        khay.hanh_dong_sau.trigger()
    with qtbot.waitSignal(khay.yeu_cau_bai_truoc, timeout=1000):
        khay.hanh_dong_truoc.trigger()


def test_bam_hien_cua_so_va_thoat(khay, qtbot):
    with qtbot.waitSignal(khay.yeu_cau_hien_cua_so, timeout=1000):
        khay.hanh_dong_hien.trigger()
    with qtbot.waitSignal(khay.yeu_cau_thoat, timeout=1000):
        khay.hanh_dong_thoat.trigger()


def test_bam_chuot_trai_vao_icon_thi_hien_cua_so(khay, qtbot):
    with qtbot.waitSignal(khay.yeu_cau_hien_cua_so, timeout=1000):
        khay.activated.emit(QSystemTrayIcon.ActivationReason.Trigger)


def test_bam_chuot_phai_khong_hien_cua_so(khay):
    """Chuot phai la de mo menu, khong duoc keo ca cua so len."""
    nhan = []
    khay.yeu_cau_hien_cua_so.connect(lambda: nhan.append(1))
    khay.activated.emit(QSystemTrayIcon.ActivationReason.Context)
    assert nhan == []


def test_khay_khong_cam_playback():
    """TrayIcon chi phat tin hieu, dung khuon PlayerBar cua 2b-1.

    Cho no cam thang Playback se thanh hai kieu noi day khac nhau trong cung
    mot du an, va kho test hon vi phai dung Playback that moi thu duoc menu.
    """
    import ast
    import inspect
    import textwrap

    cay = ast.parse(textwrap.dedent(inspect.getsource(TrayIcon)))
    ten = {n.id for n in ast.walk(cay) if isinstance(n, ast.Name)}
    ten |= {n.attr for n in ast.walk(cay) if isinstance(n, ast.Attribute)}
    for cam in ("Playback", "playback", "Library", "library"):
        assert cam not in ten, f"TrayIcon dang cam {cam}"
