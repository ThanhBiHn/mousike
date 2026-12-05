import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

from musicplayer.library import Track  # noqa: E402
from musicplayer.ui.covers import BoNhoDemAnhBia  # noqa: E402
from musicplayer.ui.player_bar import PlayerBar  # noqa: E402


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
def bar(qtbot, tmp_path):
    b = PlayerBar(BoNhoDemAnhBia(tmp_path))
    qtbot.addWidget(b)
    return b


def test_dat_bai_thi_hien_ten_va_nghe_si(bar):
    bar.dat_bai(make_track())
    assert "Noi nay co anh" in bar.nhan_ten.text()
    assert "Son Tung M-TP" in bar.nhan_nghe_si.text()


def test_khong_co_bai_thi_khong_no(bar):
    bar.dat_bai(None)
    assert bar.nhan_ten.text() == ""
    assert bar.nhan_nghe_si.text() == ""


def test_bam_phat_thi_phat_tin_hieu(bar, qtbot):
    with qtbot.waitSignal(bar.yeu_cau_phat_dung, timeout=1000):
        bar.nut_phat.click()


def test_bam_bai_sau_va_bai_truoc(bar, qtbot):
    with qtbot.waitSignal(bar.yeu_cau_bai_sau, timeout=1000):
        bar.nut_sau.click()
    with qtbot.waitSignal(bar.yeu_cau_bai_truoc, timeout=1000):
        bar.nut_truoc.click()


def test_cap_nhat_vi_tri_khi_khong_keo(bar):
    bar.dat_thoi_luong(278000)
    bar.dat_vi_tri(69000)
    assert bar.thanh_tua.value() == 69000
    assert "1:09" in bar.nhan_vi_tri.text()


def test_dang_keo_thi_khong_bi_giat_ve(bar):
    """Bay lon nhat cua thanh tua: tin hieu vi tri giat con truot ve cho cu
    trong luc nguoi dung dang keo.

    Dung tin hieu that sliderPressed chu khong dat co truc tiep, de test kiem
    ca soi day noi tin hieu do voi co.
    """
    bar.dat_thoi_luong(278000)
    bar.thanh_tua.setValue(100000)
    bar.thanh_tua.sliderPressed.emit()
    bar.dat_vi_tri(5000)
    assert bar.thanh_tua.value() == 100000


def test_tha_thanh_tua_thi_yeu_cau_tua(bar, qtbot):
    bar.dat_thoi_luong(278000)
    bar.thanh_tua.sliderPressed.emit()
    bar.thanh_tua.setValue(42000)
    with qtbot.waitSignal(bar.yeu_cau_tua, timeout=1000) as bat:
        bar.thanh_tua.sliderReleased.emit()
    assert bat.args[0] == 42000


def test_tha_roi_thi_cap_nhat_lai_binh_thuong(bar):
    bar.dat_thoi_luong(278000)
    bar.thanh_tua.sliderPressed.emit()
    bar.thanh_tua.sliderReleased.emit()
    bar.dat_vi_tri(7000)
    assert bar.thanh_tua.value() == 7000


def test_doi_am_luong_phat_tin_hieu(bar, qtbot):
    with qtbot.waitSignal(bar.yeu_cau_am_luong, timeout=1000) as bat:
        bar.thanh_am_luong.setValue(30)
    assert bat.args[0] == 30


def test_dat_am_luong_khong_vong_lai_tin_hieu(bar):
    """Khoi phuc am luong luc khoi dong khong duoc phat nguoc tin hieu, neu
    khong se thanh vong: dat gia tri -> bao doi -> dat lai."""
    nhan = []
    bar.yeu_cau_am_luong.connect(lambda v: nhan.append(v))
    bar.dat_am_luong(25)
    assert nhan == []
    assert bar.thanh_am_luong.value() == 25


def test_trang_thai_doi_nhan_nut(bar):
    bar.dat_trang_thai("playing")
    dang_phat = bar.nut_phat.text()
    bar.dat_trang_thai("paused")
    assert bar.nut_phat.text() != dang_phat


def test_dat_che_do_cap_nhat_nut(bar):
    bar.dat_che_do(shuffle=True, repeat="all")
    assert bar.nut_ngau_nhien.isChecked() is True
    assert bar.nut_lap.isChecked() is True
    bar.dat_che_do(shuffle=False, repeat="off")
    assert bar.nut_ngau_nhien.isChecked() is False


def test_dat_che_do_khong_vong_lai_tin_hieu(bar):
    nhan = []
    bar.yeu_cau_ngau_nhien.connect(lambda v: nhan.append(v))
    bar.dat_che_do(shuffle=True, repeat="off")
    assert nhan == []


def test_nut_dung_bieu_tuong_khong_dung_ascii(bar):
    """|< va >| la ky tu ASCII gia lam bieu tuong. Rieng ~ la ngau nhien thi
    khong ai doan duoc."""
    from musicplayer.ui import icons

    assert bar.nut_truoc.text() == icons.nhan("truoc")
    assert bar.nut_sau.text() == icons.nhan("sau")
    assert bar.nut_ngau_nhien.text() == icons.nhan("ngau_nhien")
    for nut in (bar.nut_truoc, bar.nut_sau, bar.nut_ngau_nhien):
        assert nut.text() not in ("|<", ">|", "~")


def test_nut_lap_la_bieu_tuong_chu_khong_phai_nhan_chu(bar):
    """'lap: tat' la mot nhan chu - trong nhu thong tin, khong trong nhu thu
    bam duoc. Trang thai the hien bang bieu tuong va trang thai check."""
    from musicplayer.ui import icons

    bar.dat_che_do(False, "off")
    assert bar.nut_lap.text() == icons.nhan("lap")
    assert bar.nut_lap.isChecked() is False

    bar.dat_che_do(False, "all")
    assert bar.nut_lap.text() == icons.nhan("lap")
    assert bar.nut_lap.isChecked() is True

    bar.dat_che_do(False, "one")
    assert bar.nut_lap.text() == icons.nhan("lap_mot")
    assert bar.nut_lap.isChecked() is True

    assert "lặp" not in bar.nut_lap.text()


def test_nut_phat_doi_bieu_tuong_theo_trang_thai(bar):
    from musicplayer.ui import icons

    bar.dat_trang_thai("playing")
    assert bar.nut_phat.text() == icons.nhan("pause")
    bar.dat_trang_thai("paused")
    assert bar.nut_phat.text() == icons.nhan("play")


def test_co_nhan_loa_canh_thanh_am_luong(bar):
    """Khong co bieu tuong loa thi nhin luot de nham thanh am luong voi thanh
    tua thu hai."""
    from musicplayer.ui import icons

    assert bar.nhan_loa.text() == icons.nhan("loa")


def test_dat_che_do_lap_khong_vong_lai_tin_hieu(bar):
    """nut_lap nay co checkable nen setChecked se phat toggled neu khong chan."""
    nhan = []
    bar.yeu_cau_lap.connect(lambda: nhan.append(1))
    bar.dat_che_do(False, "all")
    assert nhan == []


def test_nut_phat_dung_hinh_tron(qtbot, tmp_path):
    """QSS ap max-width len vung NOI DUNG chu khong len widget, nen padding
    cua luat QPushButton chung cong them vao. Da do that: nut ra 62x52 thay vi
    38x38, va bo goc 19px tren hop do thanh hinh chu nhat bo tron."""
    from PySide6.QtWidgets import QVBoxLayout, QWidget

    from musicplayer.ui.style import sinh_qss

    # Dung rieng chu khong doi cha cua fixture: doi cha lam qtbot khong don
    # dep duoc widget nua va teardown nem RuntimeError.
    goc = QWidget()
    qtbot.addWidget(goc)
    thanh = PlayerBar(BoNhoDemAnhBia(tmp_path))
    QVBoxLayout(goc).addWidget(thanh)
    goc.setStyleSheet(sinh_qss())
    goc.show()
    assert thanh.nut_phat.width() == thanh.nut_phat.height() == 38


def test_nut_dieu_khien_co_tab_focus_va_accessible_name(bar, qtbot):
    """Cac nut dieu khien phai dieu huong duoc bang phim Tab va co nhan tiep can."""
    from PySide6.QtCore import Qt

    assert bar.height() == 76
    for nut in (
        bar.nut_ngau_nhien,
        bar.nut_truoc,
        bar.nut_phat,
        bar.nut_sau,
        bar.nut_lap,
        bar.nhan_loa,
        bar.nut_yeu_thich,
        bar.nut_loi,
        bar.nut_hang_doi,
        bar.nut_phong_to,
    ):
        assert nut.focusPolicy() == Qt.FocusPolicy.TabFocus
        assert nut.accessibleName().strip() != ""

    bar.dat_bai(make_track())
    with qtbot.waitSignal(bar.yeu_cau_doi_yeu_thich, timeout=1000) as bat_tim:
        bar.nut_yeu_thich.click()
    assert bat_tim.args == [1, True]


def test_bam_loa_tat_roi_bat_lai_dung_am_luong_cu(bar):
    from musicplayer.ui import icons

    bar.dat_am_luong(65)
    bar.nhan_loa.click()
    assert bar.thanh_am_luong.value() == 0
    assert bar.nhan_loa.text() == icons.nhan("loa_tat")

    bar.nhan_loa.click()
    assert bar.thanh_am_luong.value() == 65
    assert bar.nhan_loa.text() == icons.nhan("loa")
