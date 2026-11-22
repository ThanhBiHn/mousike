import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPointF, Qt  # noqa: E402
from PySide6.QtGui import QMouseEvent  # noqa: E402

from musicplayer.ui.motion import (  # noqa: E402
    THOI_LUONG_BAM_MS,
    THOI_LUONG_CHUYEN_TAB_MS,
    THOI_LUONG_TRANG_THAI_MS,
    CongTacBatTat,
    NutCoPhanHoi,
    ThanhTruotMuot,
    duong_cong_ease_in_out,
    duong_cong_ease_out,
)


def test_thoi_luong_chuyen_dong_duoi_300ms():
    """Moi vi chuyen dong UI phai nhanh va duoi 300ms theo chuan Emil Kowalski."""
    assert 0 < THOI_LUONG_BAM_MS <= 160
    assert 0 < THOI_LUONG_TRANG_THAI_MS <= 200
    assert 0 < THOI_LUONG_CHUYEN_TAB_MS <= 220


def test_duong_cong_ease_out_va_ease_in_out_hop_le():
    out = duong_cong_ease_out()
    assert out.valueForProgress(0.0) == 0.0
    assert out.valueForProgress(1.0) == 1.0
    # ease-out manh: di hon 70% quang duong ngay o nua thoi gian dau.
    assert out.valueForProgress(0.3) > 0.7

    inout = duong_cong_ease_in_out()
    assert inout.valueForProgress(0.0) == 0.0
    assert inout.valueForProgress(1.0) == 1.0
    assert inout.valueForProgress(0.2) < 0.2
    assert inout.valueForProgress(0.8) > 0.8


def test_nut_co_phan_hoi_thu_nho_khi_nhan_va_khong_doi_kich_thuoc(qtbot):
    nut = NutCoPhanHoi("Phat")
    qtbot.addWidget(nut)
    nut.resize(120, 36)
    nut.show()
    kich_thuoc_goc = nut.size()

    qtbot.mousePress(nut, Qt.MouseButton.LeftButton)
    assert nut._anim.endValue() == nut._ti_le_nhan
    assert nut.size() == kich_thuoc_goc

    # Ngat giua chung bang cach tha chuot: quay lai 1.0 tu gia tri dang co.
    qtbot.mouseRelease(nut, Qt.MouseButton.LeftButton)
    assert nut._anim.endValue() == 1.0
    assert nut.size() == kich_thuoc_goc


def test_thanh_truot_muot_bam_bat_ky_diem_nao_de_nhay_vi_tri(qtbot):
    slider = ThanhTruotMuot(Qt.Orientation.Horizontal)
    qtbot.addWidget(slider)
    slider.setRange(0, 1000)
    slider.resize(212, 18)
    slider.show()

    xem_truoc = []
    slider.vi_tri_xem_truoc.connect(xem_truoc.append)

    # Le moi ben 6px -> chieu rong ranh = 200px; bam x = 106 la dung 50% (500).
    vi_tri = QPointF(106.0, 9.0)
    su_kien = QMouseEvent(
        QMouseEvent.Type.MouseButtonPress,
        vi_tri,
        vi_tri,
        Qt.MouseButton.LeftButton,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    slider.mousePressEvent(su_kien)
    assert abs(slider.value() - 500) <= 5
    assert xem_truoc and abs(xem_truoc[-1] - 500) <= 5
    assert slider._dang_keo is True

    tha = QMouseEvent(
        QMouseEvent.Type.MouseButtonRelease,
        vi_tri,
        vi_tri,
        Qt.MouseButton.LeftButton,
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
    )
    slider.mouseReleaseEvent(tha)
    assert slider._dang_keo is False


def test_thanh_truot_muot_lo_va_an_nut_tron_khi_hover(qtbot):
    slider = ThanhTruotMuot(Qt.Orientation.Horizontal)
    qtbot.addWidget(slider)
    slider.setRange(0, 100)
    slider.resize(200, 18)
    slider.show()

    assert slider._muc_lo == 0.0
    slider.enterEvent(None)
    assert slider._di_qua is True
    assert slider._anim.endValue() == 1.0

    slider.leaveEvent(None)
    assert slider._di_qua is False
    assert slider._anim.endValue() == 0.0


def test_cong_tac_bat_tat_truot_muot_khi_hien_va_tuc_thi_khi_an(qtbot):
    ct = CongTacBatTat("Bat tinh nang")
    qtbot.addWidget(ct)

    # Chua hien: doi trang thai cap nhat ngay, khong chay chuyen dong thua.
    ct.setChecked(True)
    assert ct._tien_do == 1.0

    ct.show()
    ct.setChecked(False)
    assert ct._anim.endValue() == 0.0

    ct.setChecked(True)
    assert ct._anim.endValue() == 1.0

