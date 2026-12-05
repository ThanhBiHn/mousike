"""Ho tro khung cua so Windows (DWM Dark/Light + Frameless Aero Snap)."""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wintypes
import os
import sys

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QCursor

from musicplayer.ui.theme import MAU, la_nen_sang

DWMWA_USE_IMMERSIVE_DARK_MODE_CU = 19
DWMWA_USE_IMMERSIVE_DARK_MODE = 20
DWMWA_WINDOW_CORNER_PREFERENCE = 33
DWMWA_BORDER_COLOR = 34
DWMWA_CAPTION_COLOR = 35
DWMWA_SYSTEMBACKDROP_TYPE = 38
DWMWCP_ROUND = 2
DWMSBT_NONE = 1
DWMSBT_MAINWINDOW = 2
DWMSBT_TRANSIENTWINDOW = 3

_WM_NCCALCSIZE = 0x0083
_WM_NCHITTEST = 0x0084

_GWL_STYLE = -16
_WS_CAPTION = 0x00C00000
_WS_THICKFRAME = 0x00040000
_WS_MINIMIZEBOX = 0x00020000
_WS_MAXIMIZEBOX = 0x00010000

_SM_CXFRAME = 32
_SM_CYFRAME = 33
_SM_CXPADDEDBORDER = 92

_HTCLIENT = 1
_HTCAPTION = 2
_HTLEFT = 10
_HTRIGHT = 11
_HTTOP = 12
_HTTOPLEFT = 13
_HTTOPRIGHT = 14
_HTBOTTOM = 15
_HTBOTTOMLEFT = 16
_HTBOTTOMRIGHT = 17


class _NCCALCSIZE_PARAMS(ctypes.Structure):
    _fields_ = [("rgrc", wintypes.RECT * 3), ("lppos", ctypes.c_void_p)]


def _hex_sang_colorref(ma_hex: str) -> int:
    """Doi '#rrggbb' sang COLORREF (0x00BBGGRR) ma Win32 DWM doi hoi."""
    s = ma_hex.lstrip("#")
    r, g, b = int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)
    return (b << 16) | (g << 8) | r


def la_frameless_kha_dung() -> bool:
    """Chi bat frameless tren Windows that, bo qua khi chay test offscreen/Linux."""
    return (
        sys.platform == "win32"
        and os.environ.get("QT_QPA_PLATFORM", "").lower() != "offscreen"
    )


def cai_dat_khung_frameless(cua_so) -> bool:
    """Bat cua so khong vien kieu ytm-rs khi chay Windows that."""
    if not la_frameless_kha_dung():
        return False
    cua_so.setWindowFlag(Qt.WindowType.FramelessWindowHint, True)
    return True


def bat_aero_snap_win32(cua_so) -> bool:
    """Giu co style Win32 de Aero Snap, Win+mui ten va bo goc Win11 hoat dong."""
    if not la_frameless_kha_dung():
        return False
    try:
        hwnd = int(cua_so.winId())
        if not hwnd:
            return False
        user32 = ctypes.windll.user32
        style = user32.GetWindowLongW(hwnd, _GWL_STYLE)
        style_moi = style | _WS_THICKFRAME | _WS_CAPTION | _WS_MINIMIZEBOX | _WS_MAXIMIZEBOX
        if style_moi != style:
            user32.SetWindowLongW(hwnd, _GWL_STYLE, style_moi)
            # Ep Windows cap nhat khung/co phong to-thu nho ngay lap tuc.
            user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 0x0002 | 0x0001 | 0x0004 | 0x0020)
        dwm = ctypes.windll.dwmapi
        bo_goc = ctypes.c_int(DWMWCP_ROUND)
        dwm.DwmSetWindowAttribute(
            hwnd, DWMWA_WINDOW_CORNER_PREFERENCE, ctypes.byref(bo_goc), ctypes.sizeof(bo_goc)
        )
        return True
    except Exception:
        return False


def _toa_do_co_dau(val: int) -> int:
    return val - 0x10000 if val & 0x8000 else val


def xu_ly_native_event_frameless(
    cua_so, event_type, message, thanh_tren, bien: int = 6
) -> tuple[bool, int]:
    """Xu ly WM_NCCALCSIZE va WM_NCHITTEST cho cua so frameless tren Windows."""
    if not la_frameless_kha_dung():
        return False, 0
    try:
        if bytes(event_type) != b"windows_generic_MSG":
            return False, 0
        msg = wintypes.MSG.from_address(int(message))
    except Exception:
        return False, 0

    if msg.message == _WM_NCCALCSIZE and msg.wParam:
        try:
            user32 = ctypes.windll.user32
            if user32.IsZoomed(msg.hWnd):
                params = _NCCALCSIZE_PARAMS.from_address(msg.lParam)
                pad = user32.GetSystemMetrics(_SM_CXFRAME) + user32.GetSystemMetrics(
                    _SM_CXPADDEDBORDER
                )
                pady = user32.GetSystemMetrics(_SM_CYFRAME) + user32.GetSystemMetrics(
                    _SM_CXPADDEDBORDER
                )
                params.rgrc[0].left += pad
                params.rgrc[0].right -= pad
                params.rgrc[0].top += pady
                params.rgrc[0].bottom -= pady
            return True, 0
        except Exception:
            return False, 0

    if msg.message == _WM_NCHITTEST:
        try:
            user32 = ctypes.windll.user32
            x = _toa_do_co_dau(msg.lParam & 0xFFFF)
            y = _toa_do_co_dau((msg.lParam >> 16) & 0xFFFF)
            rect = wintypes.RECT()
            if not user32.GetWindowRect(msg.hWnd, ctypes.byref(rect)):
                return False, 0

            if not user32.IsZoomed(msg.hWnd):
                dpr = max(1.0, float(cua_so.devicePixelRatioF()))
                b = max(4, int(round(bien * dpr)))
                trai = x < rect.left + b
                phai = x >= rect.right - b
                tren = y < rect.top + b
                duoi = y >= rect.bottom - b
                if tren and trai:
                    return True, _HTTOPLEFT
                if tren and phai:
                    return True, _HTTOPRIGHT
                if duoi and trai:
                    return True, _HTBOTTOMLEFT
                if duoi and phai:
                    return True, _HTBOTTOMRIGHT
                if trai:
                    return True, _HTLEFT
                if phai:
                    return True, _HTRIGHT
                if tren:
                    return True, _HTTOP
                if duoi:
                    return True, _HTBOTTOM

            if thanh_tren is not None and thanh_tren.isVisible():
                pos_cua_so = cua_so.mapFromGlobal(QCursor.pos())
                pos_bar = thanh_tren.mapFrom(cua_so, pos_cua_so)
                if isinstance(pos_bar, QPoint) and thanh_tren.la_vung_keo(pos_bar):
                    return True, _HTCAPTION
            return True, _HTCLIENT
        except Exception:
            return False, 0

    return False, 0


def ap_dung_thanh_tieu_de_toi(cua_so, nen_sang: bool | None = None) -> bool:
    """Cap nhat DWM Dark/Light, mau thanh tieu de va vien theo theme hien tai."""
    if sys.platform != "win32":
        return False
    try:
        hwnd = int(cua_so.winId())
        if not hwnd:
            return False
        if nen_sang is None:
            nen_sang = la_nen_sang()
        dwm = ctypes.windll.dwmapi
        bat = ctypes.c_int(0 if nen_sang else 1)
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


def ap_dung_nen_kinh_win11(cua_so, bat: bool) -> bool:
    """Bat/tat hieu ung kinh xuyen nen Windows 11 (Acrylic/Mica) neu he dieu hanh ho tro."""
    if not la_frameless_kha_dung():
        return False
    try:
        if sys.getwindowsversion().build < 22621:
            return False
        hwnd = int(cua_so.winId())
        if not hwnd:
            return False
        dwm = ctypes.windll.dwmapi
        loai = ctypes.c_int(DWMSBT_TRANSIENTWINDOW if bat else DWMSBT_NONE)
        kq = dwm.DwmSetWindowAttribute(
            hwnd,
            DWMWA_SYSTEMBACKDROP_TYPE,
            ctypes.byref(loai),
            ctypes.sizeof(loai),
        )
        return kq == 0
    except Exception:
        return False
