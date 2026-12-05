"""Bieu tuong lay tu font he thong cua Windows.

Segoe MDL2 Assets co san tren Windows 10 va 11 nen khong phai kem file nao
vao goi. Segoe Fluent Icons dep hon nhung CHI co tren Windows 11 - da do tren
may nay: khong tim thay - nen dung no la bo roi may Windows 10.

Ban Windows N, KN hay Server co the thieu ca MDL2. Luc do app xau di chu
khong vo: nhan() tra ve mot ky tu thuong thay cho glyph.
"""

from PySide6.QtCore import QCoreApplication
from PySide6.QtGui import QFont, QFontDatabase

FONT_ICON = "Segoe MDL2 Assets"
_CO_FONT_CACHE: bool | None = None

MA = {
    "play": 0xE768,
    "pause": 0xE769,
    "truoc": 0xE892,
    "sau": 0xE893,
    "ngau_nhien": 0xE8B1,
    "lap": 0xE8EE,
    "lap_mot": 0xE8ED,
    "loa": 0xE767,
    "loa_tat": 0xE74F,
    "tim_kiem": 0xE721,
    "cai_dat": 0xE713,
    "tai": 0xE896,
    "nhac": 0xE8D6,
    "gan_day": 0xE81C,
    "them": 0xE710,
    "xoa": 0xE74D,
    "thu_lai": 0xE72C,
}

# Moi ten trong MA phai co dung mot ky tu lui o day. Co test canh dieu do:
# thieu mot cai la nhanh duong lui de lai o trong, va no chi lo ra tren may
# khong co font - tuc la khong bao gio lo ra luc phat trien.
CHU_LUI = {
    "play": "▶",
    "pause": "‖",
    "truoc": "⏮",
    "sau": "⏭",
    "ngau_nhien": "⇄",
    "lap": "↻",
    "lap_mot": "↺",
    "loa": "◂",
    "loa_tat": "∅",
    "tim_kiem": "⌕",
    "cai_dat": "⚙",
    "tai": "↓",
    "nhac": "♫",
    "gan_day": "◴",
    "them": "+",
    "xoa": "✕",
    "thu_lai": "↻",
}


def co_font_icon() -> bool:
    global _CO_FONT_CACHE
    if _CO_FONT_CACHE is not None:
        return _CO_FONT_CACHE
    # PySide6 6.11 co the loi/crash neu goi QFontDatabase.families() khi chua co QApplication.
    if QCoreApplication.instance() is None:
        return False
    ket_qua = FONT_ICON in QFontDatabase.families()
    _CO_FONT_CACHE = ket_qua
    return ket_qua


def nhan(ten: str) -> str:
    """Tra glyph neu font co, tra ky tu thuong neu khong. Ten la thi tra '?'."""
    if ten not in MA:
        return "?"
    if co_font_icon():
        return chr(MA[ten])
    return CHU_LUI[ten]


def font_icon(co: int) -> QFont:
    f = QFont(FONT_ICON)
    f.setPointSize(co)
    return f


# Font du phong phai ve duoc cac ky tu trong CHU_LUI. Segoe UI khong co
# U+23EE hay U+23ED, Segoe UI Symbol thi co.
HO_FONT_LUI = '"Segoe UI Symbol", "Segoe UI"'


def ho_font_qss() -> str:
    """Ho font cho QSS dat len cac widget bieu tuong.

    Phai di qua QSS chu khong phai setFont: luat QWidget { font-family } trong
    QSS DE LEN font dat bang setFont. Da do that - chu van dung la glyph MDL2
    nhung duoc ve bang Segoe UI, ra o vuong rong.
    """
    return f'"{FONT_ICON}"' if co_font_icon() else HO_FONT_LUI
