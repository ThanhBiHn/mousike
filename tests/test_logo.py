from PySide6.QtGui import QColor, QPixmap

from musicplayer.ui import logo
from musicplayer.ui.theme import MAU


def test_ve_ra_hinh_o_96px(qapp):
    pm = logo.pixmap_logo(96)
    assert not pm.isNull()
    assert pm.size().width() == 96


def test_van_ra_hinh_o_16px(qapp):
    """16px la co icon khay he thong - do moi la phep thu that.

    Hai phuong an logo khac da bi loai vi o co nay cac net dinh vao nhau
    thanh mot khoi nhoe.
    """
    pm = logo.pixmap_logo(16)
    assert not pm.isNull()
    anh = pm.toImage()
    giua = QColor(anh.pixelColor(8, 8))
    assert giua.alpha() > 0


def test_dung_mau_nhan_cua_theme(qapp):
    """Doi mau nhan o theme.py thi logo phai doi theo, khong go cung."""
    anh = logo.pixmap_logo(64).toImage()
    nhan = QColor(MAU["nhan"])
    nhan_sang = QColor(MAU["nhan_sang"])
    thay = False
    for x in range(0, 64, 3):
        for y in range(0, 64, 3):
            p = anh.pixelColor(x, y)
            if p.alpha() == 0:
                continue
            gan_nhan = (
                abs(p.red() - nhan.red()) < 40 and abs(p.green() - nhan.green()) < 40
            )
            gan_sang = (
                abs(p.red() - nhan_sang.red()) < 40
                and abs(p.green() - nhan_sang.green()) < 40
            )
            if gan_nhan or gan_sang:
                thay = True
    assert thay, "khong thay mau nhan nao trong logo"


def test_icon_app_ve_duoc_moi_co(qapp):
    ic = logo.icon_app()
    assert not ic.isNull()
    for co in (16, 32, 256):
        pm = ic.pixmap(co, co)
        assert not pm.isNull()
        assert pm.width() == co


def test_luu_ico_doc_lai_duoc(qapp, tmp_path):
    ra = logo.luu_ico(tmp_path / "mousike.ico")
    assert ra.exists()
    assert ra.stat().st_size > 0
    assert not QPixmap(str(ra)).isNull()
