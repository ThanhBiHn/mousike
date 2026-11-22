"""Ap dung thanh tieu de toi cua Windows (DWM) cho cua so Qt.

Windows 10/11 mac dinh ve thanh tieu de mau trang ke ca khi app co nen toi,
tao mot dai sang choi o dinh cua so. Goi DwmSetWindowAttribute qua ctypes de
khong phai them bat ky thu vien ngoai nao; tren he dieu hanh khac hoac che do
offscreen ham im lang bo qua, khong bao gio nem loi.
"""

import ctypes
import sys

from musicplayer.ui.theme import MAU

DWMWA_USE_IMMERSIVE_DARK_MODE_CU = 19
DWMWA_USE_IMMERSIVE_DARK_MODE = 20
DWMWA_BORDER_COLOR = 34
DWMWA_CAPTION_COLOR = 35


def _hex_sang_colorref(ma_hex: str) -> int:
    """Doi '#rrggbb' sang COLORREF (0x00BBGGRR) ma Win32 DWM doi hoi."""
    s = ma_hex.lstrip("#")
    r, g, b = int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)
    return (b << 16) | (g << 8) | r


def ap_dung_thanh_tieu_de_toi(cua_so) -> bool:
    """Bat thanh tieu de toi + mau nen khop theme tren Windows 10/11."""
    if sys.platform != "win32":
        return False
    try:
        hwnd = int(cua_so.winId())
        if not hwnd:
            return False
        dwm = ctypes.windll.dwmapi
        bat = ctypes.c_int(1)
        # Thu thuoc tinh 20 (Win10 20H1+ / Win11), lui ve 19 cho Win10 cu hon.
        kq = dwm.DwmSetWindowAttribute(
            hwnd,
            DWMWA_USE_IMMERSIVE_DARK_MODE,
            ctypes.byref(bat),
            ctypes.sizeof(bat),
        )
        if kq != 0:
            dwm.DwmSetWindowAttribute(
                hwnd,
                DWMWA_USE_IMMERSIVE_DARK_MODE_CU,
                ctypes.byref(bat),
                ctypes.sizeof(bat),
            )

        # Windows 11 cho dat thang mau thanh tieu de va vien cho khop nen_phu.
        mau_nen = ctypes.c_int(_hex_sang_colorref(MAU["nen_phu"]))
        dwm.DwmSetWindowAttribute(
            hwnd,
            DWMWA_CAPTION_COLOR,
            ctypes.byref(mau_nen),
            ctypes.sizeof(mau_nen),
        )
        mau_vien = ctypes.c_int(_hex_sang_colorref(MAU["vien"]))
        dwm.DwmSetWindowAttribute(
            hwnd,
            DWMWA_BORDER_COLOR,
            ctypes.byref(mau_vien),
            ctypes.sizeof(mau_vien),
        )
        return True
    except Exception:
        return False
