import pytest

from musicplayer.ui import icons


def test_moi_ma_deu_co_trong_font(qapp):
    """Mot ma khong co trong font se ve ra o vuong rong, khong ai bao loi."""
    from PySide6.QtGui import QFontMetrics

    if not icons.co_font_icon():
        pytest.skip("May nay khong co font Segoe MDL2 Assets")
    fm = QFontMetrics(icons.font_icon(14))
    thieu = [ten for ten, ma in icons.MA.items() if not fm.inFont(chr(ma))]
    assert thieu == [], f"font thieu glyph cho: {thieu}"


def test_moi_ten_deu_co_chu_lui():
    """Thieu mot chu lui thi duong lui de lai o trong, va no chi lo ra tren
    may khong co font - tuc la khong bao gio lo ra luc phat trien."""
    assert set(icons.MA) == set(icons.CHU_LUI)


def test_co_font_thi_tra_glyph(qapp, monkeypatch):
    monkeypatch.setattr(icons, "co_font_icon", lambda: True)
    assert icons.nhan("play") == chr(icons.MA["play"])


def test_thieu_font_thi_tra_chu_lui(qapp, monkeypatch):
    """Nhanh nay khong bao gio chay tren may co font, nen phai ep no chay.

    Mot duong lui chua bao gio chay thu la mot duong lui khong ton tai.
    """
    monkeypatch.setattr(icons, "co_font_icon", lambda: False)
    assert icons.nhan("play") == icons.CHU_LUI["play"]
    for ten in icons.MA:
        assert icons.nhan(ten) == icons.CHU_LUI[ten]


def test_ten_la_thi_khong_nem(qapp):
    assert icons.nhan("khong-co-ten-nay") == "?"


def test_font_icon_dat_dung_co(qapp):
    f = icons.font_icon(18)
    assert f.pointSize() == 18
