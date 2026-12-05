import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtGui import QImage  # noqa: E402

from musicplayer.ui.covers import BoNhoDemAnhBia  # noqa: E402


def _ghi_anh(thu_muc, ten: str) -> None:
    anh = QImage(32, 32, QImage.Format.Format_RGB32)
    anh.fill(0xFFAA55)
    assert anh.save(str(thu_muc / ten), "PNG")


def test_bo_nho_dem_anh_bia_gioi_han_lru(qapp, tmp_path):
    for ten in ("a.png", "b.png", "c.png"):
        _ghi_anh(tmp_path, ten)

    cache = BoNhoDemAnhBia(tmp_path, toi_da=2)
    assert cache.lay("a.png", 44) is not None
    assert cache.lay("b.png", 44) is not None
    # Doc lai a.png de b.png tro thanh muc cu nhat
    assert cache.lay("a.png", 44) is not None
    assert cache.lay("c.png", 44) is not None

    assert len(cache._dem) == 2
    assert ("a.png", 44) in cache._dem
    assert ("c.png", 44) in cache._dem
    assert ("b.png", 44) not in cache._dem


def test_lay_bo_goc_dung_kich_thuoc_va_co_goc_trong_suot(qapp, tmp_path):
    _ghi_anh(tmp_path, "bia.png")
    cache = BoNhoDemAnhBia(tmp_path)
    pm = cache.lay_bo_goc("bia.png", 160, 90, ban_kinh=8.0)
    assert pm is not None
    assert pm.width() == 160 and pm.height() == 90
    # Goc tren-trai (0, 0) phai trong suot do da bo goc
    assert pm.toImage().pixelColor(0, 0).alpha() == 0


def test_lay_bat_dong_bo_nap_nen_va_phat_da_nap(qtbot, tmp_path):
    _ghi_anh(tmp_path, "bia.png")
    cache = BoNhoDemAnhBia(tmp_path)
    assert cache.lay_bat_dong_bo("khong-ton-tai.png", 44) is None

    with qtbot.waitSignal(cache.da_nap, timeout=5000):
        assert cache.lay_bat_dong_bo("bia.png", 44) is None

    pm = cache.lay_bat_dong_bo("bia.png", 44)
    assert pm is not None
    assert not pm.isNull()
