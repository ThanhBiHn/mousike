from pathlib import Path

import pytest

from musicplayer.ui import icons


TEP_FONT = Path(r"C:\Windows\Fonts\segmdl2.ttf")


def test_moi_ma_deu_co_trong_font(qapp):
    """Mot ma khong co trong font se ve ra o vuong rong, khong ai bao loi.

    Doc THANG file font bang QRawFont chu khong hoi QFontDatabase. Ly do: nhieu
    module test dat QT_QPA_PLATFORM=offscreen luc import, ma pytest import moi
    module luc thu thap - nen ca bo test chay offscreen, noi QFontDatabase tra
    ve 0 ho chu. Ban dau test nay hoi QFontDatabase va bi bo qua im lang trong
    ca bo, tuc la phep canh manh nhat cua module nay khong he chay.
    """
    from PySide6.QtGui import QRawFont

    if not TEP_FONT.exists():
        pytest.skip(f"May nay khong co {TEP_FONT}")
    rf = QRawFont(str(TEP_FONT), 16.0)
    assert rf.isValid()
    thieu = [ten for ten, ma in icons.MA.items() if not rf.supportsCharacter(ma)]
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


def test_qss_dat_ho_font_cho_widget_bieu_tuong(qapp):
    """QSS DE LEN setFont. Day la loi that da xay ra.

    Chu dat vao nut van dung la glyph MDL2, nhung luat
    QWidget { font-family: "Segoe UI" } trong QSS de len font dat bang
    setFont, nen glyph vung dung rieng ve ra o vuong rong. Chi nhin anh chup
    moi thay - khong test nao khac bat duoc.
    """
    from musicplayer.ui.style import sinh_qss

    qss = sinh_qss()
    assert "QPushButton#nut_phang, QPushButton#nut_phat, QLabel#nhan_icon" in qss
    assert icons.ho_font_qss() in qss


def test_ho_font_lui_ve_duoc_moi_chu_lui(qapp):
    """Font du phong phai ve duoc moi ky tu trong CHU_LUI.

    Segoe UI khong co U+23EE hay U+23ED. Chon nham font du phong thi duong lui
    doi o vuong nay lay o vuong khac.
    """
    from PySide6.QtGui import QRawFont

    tep = Path(r"C:\Windows\Fonts\seguisym.ttf")
    if not tep.exists():
        pytest.skip(f"May nay khong co {tep}")
    rf = QRawFont(str(tep), 16.0)
    thieu = [
        ten
        for ten, ky_tu in icons.CHU_LUI.items()
        if not rf.supportsCharacter(ord(ky_tu[0]))
    ]
    assert thieu == [], f"Segoe UI Symbol thieu chu lui cho: {thieu}"
