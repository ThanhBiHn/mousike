import base64
import binascii

from PySide6.QtCore import QByteArray


def luu_hinh_hoc(cua_so) -> str:
    """Tra ve hinh hoc cua so dang chuoi base64.

    Dung QWidget.saveGeometry chu khong tu ghi "x,y,w,h": no con giu trang
    thai phong to va xu ly dung truong hop nhieu man hinh.
    """
    return base64.b64encode(bytes(cua_so.saveGeometry())).decode("ascii")


def khoi_phuc_hinh_hoc(cua_so, chuoi: str | None) -> bool:
    """Khoi phuc hinh hoc. Tra False neu chuoi rong hoac hong.

    Chuoi hong khong duoc lam sap app: nguoi dung co the sua tay database,
    hoac chuoi duoc luu tu mot cau hinh man hinh khac.
    """
    if not chuoi:
        return False
    try:
        tho = base64.b64decode(chuoi, validate=True)
    except (binascii.Error, ValueError):
        return False
    return bool(cua_so.restoreGeometry(QByteArray(tho)))
