import ctypes
import ctypes.wintypes

from PySide6.QtCore import QAbstractNativeEventFilter, QObject, Signal

# Ma phim media cua Windows
MA_PHIM = {
    "phat_dung": 0xB3,  # VK_MEDIA_PLAY_PAUSE
    "bai_sau": 0xB0,  # VK_MEDIA_NEXT_TRACK
    "bai_truoc": 0xB1,  # VK_MEDIA_PREV_TRACK
}

# Moi phim mot id rieng de nhan ra khi WM_HOTKEY toi
ID_PHIM = {
    "phat_dung": 0xB001,
    "bai_sau": 0xB002,
    "bai_truoc": 0xB003,
}

MOD_NOREPEAT = 0x4000
WM_HOTKEY = 0x0312


def hanh_dong_cho_id(hotkey_id: int) -> str | None:
    """Tang thuan: doi id da dang ky thanh ten hanh dong.

    Tach rieng ra khoi lop vo vi nativeEventFilter nhan con tro toi cau truc
    MSG cua Windows - thu gan nhu khong dung gia duoc trong test.
    """
    for ten, ma_id in ID_PHIM.items():
        if ma_id == hotkey_id:
            return ten
    return None


def _dang_ky_that(ma_id: int, ma_phim: int) -> bool:
    return bool(ctypes.windll.user32.RegisterHotKey(None, ma_id, MOD_NOREPEAT, ma_phim))


def _go_dang_ky_that(ma_id: int) -> bool:
    return bool(ctypes.windll.user32.UnregisterHotKey(None, ma_id))


class MediaHotkeys(QObject, QAbstractNativeEventFilter):
    """Bat phim media toan cuc.

    THU TU KE THUA QUAN TRONG: QObject phai dung TRUOC
    QAbstractNativeEventFilter. Viet nguoc lai se nem
    "RuntimeError: Signal source has been deleted" ngay khi phat tin hieu
    dau tien. Da kiem chung ca hai thu tu.

    Tiem dang_ky va go_dang_ky de test duoc nhanh that bai ma khong phai goi
    that vao Windows.
    """

    phat_dung = Signal()
    bai_sau = Signal()
    bai_truoc = Signal()

    def __init__(self, dang_ky=None, go_dang_ky=None, parent=None):
        super().__init__(parent)
        self._dang_ky = dang_ky or _dang_ky_that
        self._go_dang_ky = go_dang_ky or _go_dang_ky_that
        self._da_dang_ky: list[str] = []

    def bat_dau(self) -> list[str]:
        """Dang ky cac phim. Tra ve danh sach phim dang ky duoc.

        Mot app khac co the da chiem phim tu truoc. Bo qua phim do va chay
        tiep, khong duoc lam sap app.
        """
        self._da_dang_ky = []
        for ten, ma_phim in MA_PHIM.items():
            if self._dang_ky(ID_PHIM[ten], ma_phim):
                self._da_dang_ky.append(ten)
        return list(self._da_dang_ky)

    def dung(self) -> None:
        # Chi go nhung phim dang ky duoc: go mot phim chua bao gio dang ky
        # duoc la goi thua vao Windows.
        for ten in self._da_dang_ky:
            self._go_dang_ky(ID_PHIM[ten])
        self._da_dang_ky = []

    def kich_hoat(self, ten: str) -> None:
        tin_hieu = {
            "phat_dung": self.phat_dung,
            "bai_sau": self.bai_sau,
            "bai_truoc": self.bai_truoc,
        }.get(ten)
        if tin_hieu is not None:
            tin_hieu.emit()

    def nativeEventFilter(self, loai, tin_nhan) -> tuple[bool, int]:
        # Lop vo mong: chi doc id roi giao cho tang thuan. Khong the test tu
        # dong duoc vi can mot phim that duoc bam that.
        try:
            msg = ctypes.wintypes.MSG.from_address(int(tin_nhan))
        except Exception:
            return False, 0
        if msg.message == WM_HOTKEY:
            ten = hanh_dong_cho_id(int(msg.wParam))
            if ten is not None:
                self.kich_hoat(ten)
        return False, 0
