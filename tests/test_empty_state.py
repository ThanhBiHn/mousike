import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from musicplayer.ui.empty_state import TrangThaiRong  # noqa: E402


def test_hien_tieu_de_va_phu(qtbot):
    w = TrangThaiRong("Chưa có bài nào", "Thêm bài đầu tiên")
    qtbot.addWidget(w)
    assert w.nhan_tieu_de.text() == "Chưa có bài nào"
    assert w.nhan_phu.text() == "Thêm bài đầu tiên"


def test_khong_co_nhan_nut_thi_an_nut(qtbot):
    w = TrangThaiRong("Trống")
    qtbot.addWidget(w)
    w.show()
    assert not w.nut.isVisible()


def test_co_nhan_nut_thi_bam_duoc(qtbot):
    w = TrangThaiRong("Chưa có bài nào", nhan_nut="Thêm nhạc")
    qtbot.addWidget(w)
    w.show()
    assert w.nut.isVisible()
    with qtbot.waitSignal(w.da_bam, timeout=1000):
        w.nut.click()


def test_doi_chu_duoc_sau_khi_tao(qtbot):
    """Dong bao loc khong khop phai nhac lai chu nguoi dung vua go."""
    w = TrangThaiRong("Trống")
    qtbot.addWidget(w)
    w.dat_chu("Không có bài nào khớp “abc”", "Thử chữ khác")
    assert "abc" in w.nhan_tieu_de.text()
    assert w.nhan_phu.text() == "Thử chữ khác"


def test_doi_chu_khong_phu_thi_an_dong_phu(qtbot):
    w = TrangThaiRong("Trống", "co dong phu")
    qtbot.addWidget(w)
    w.show()
    w.dat_chu("Chỉ còn tiêu đề")
    assert not w.nhan_phu.isVisible()


def test_co_logo_thi_ve_ra_hinh(qtbot):
    w = TrangThaiRong("Chưa có bài nào", co_logo=True)
    qtbot.addWidget(w)
    assert w.nhan_logo.pixmap() is not None
    assert not w.nhan_logo.pixmap().isNull()


def test_khong_co_logo_thi_an_logo(qtbot):
    w = TrangThaiRong("Trống")
    qtbot.addWidget(w)
    w.show()
    assert not w.nhan_logo.isVisible()


def test_hien_nut_doi_duoc_sau_khi_tao(qtbot):
    """Cung mot widget dung cho ca hai canh: thu vien trong thi co nut Them
    nhac, con loc khong khop thi khong - bam Them nhac luc do la vo nghia."""
    w = TrangThaiRong("Chưa có bài nào", nhan_nut="Thêm nhạc")
    qtbot.addWidget(w)
    w.show()
    w.hien_nut(False)
    assert not w.nut.isVisible()
    w.hien_nut(True)
    assert w.nut.isVisible()
