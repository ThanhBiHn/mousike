"""Doc phim khong chan, danh cho Windows.

Tach rieng ra mot module vi hai ly do: ke hoach 2b dung giao dien Qt nen
khong can mang theo, va neu sau nay can da nen tang thi chi sua mot cho.
"""

try:
    import msvcrt

    _kbhit = msvcrt.kbhit
    _getwch = msvcrt.getwch
    CO_TREN_WINDOWS = True
except ImportError:  # pragma: no cover
    _kbhit = None
    _getwch = None
    CO_TREN_WINDOWS = False

# Phim chuc nang va phim mui ten gui hai byte; byte dau la mot trong hai gia
# tri nay, byte sau moi la ma phim. Doc bo ca hai de khong lam lech luong:
# neu chi doc byte dau thi byte sau se bi hieu nham thanh mot phim khac.
_TIEN_TO_PHIM_DAC_BIET = ("\x00", "\xe0")


def doc_phim() -> str | None:
    """Tra ve mot ky tu thuong neu co phim dang cho, None neu khong.

    Khong bao gio chan. Goi tu QTimer trong vong lap su kien Qt: goi input()
    hay cach doc phim chan se lam QMediaPlayer dung hinh vi no can vong lap
    su kien de chay.
    """
    if not CO_TREN_WINDOWS:
        return None
    if not _kbhit():
        return None
    ky_tu = _getwch()
    if ky_tu in _TIEN_TO_PHIM_DAC_BIET:
        _getwch()  # nuot not byte thu hai
        return None
    return ky_tu.lower()
