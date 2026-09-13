import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QRect  # noqa: E402
from PySide6.QtGui import QColor, QPainter, QPixmap  # noqa: E402

from musicplayer.ui import row  # noqa: E402
from musicplayer.ui.theme import MAU, SO_DO  # noqa: E402


def _ve(du_lieu, di_qua=False, dang_chon=False, rong=600):
    """Ve mot dong ra pixmap roi tra ve anh de soi tung diem."""
    pm = QPixmap(rong, SO_DO["dong_cao"])
    pm.fill(QColor(MAU["nen"]))
    p = QPainter(pm)
    row.ve_dong(p, QRect(0, 0, rong, SO_DO["dong_cao"]), du_lieu, di_qua, dang_chon)
    p.end()
    return pm.toImage()


def _co_mau(anh, hex_mau, sai_so=12):
    muc = QColor(hex_mau)
    for x in range(0, anh.width(), 2):
        for y in range(0, anh.height(), 2):
            p = anh.pixelColor(x, y)
            if (
                abs(p.red() - muc.red()) <= sai_so
                and abs(p.green() - muc.green()) <= sai_so
                and abs(p.blue() - muc.blue()) <= sai_so
            ):
                return True
    return False


def _bia_gia():
    """Bia mau la, khong trung mau nao trong theme.

    Khong co bia thi _ve_bia to o giu cho bang nen_chon - va luc do test "dong
    thuong khong to nen" se thay nen_chon roi bao do, du dong hoan toan binh
    thuong.
    """
    pm = QPixmap(SO_DO["bia_nho"], SO_DO["bia_nho"])
    pm.fill(QColor("#0000ff"))
    return pm


def test_dong_thuong_khong_to_nen(qapp):
    anh = _ve(row.DuLieuDong(ten="Bai hat", phu="Nghe si", bia=_bia_gia()))
    assert not _co_mau(anh, MAU["nen_chon"])
    assert not _co_mau(anh, MAU["nen_noi"])


def test_di_chuot_to_nen_noi(qapp):
    anh = _ve(row.DuLieuDong(ten="Bai hat", phu="Nghe si"), di_qua=True)
    assert _co_mau(anh, MAU["nen_noi"])


def test_dang_chon_to_nen_chon(qapp):
    anh = _ve(row.DuLieuDong(ten="Bai hat", phu="Nghe si"), dang_chon=True)
    assert _co_mau(anh, MAU["nen_chon"])


def test_bai_dang_phat_dung_mau_nhan(qapp):
    anh = _ve(row.DuLieuDong(ten="Bai hat", phu="Nghe si", bia=_bia_gia(), dang_phat=True))
    assert _co_mau(anh, MAU["nhan"], sai_so=40)


def test_bai_thuong_khong_dung_mau_nhan(qapp):
    anh = _ve(row.DuLieuDong(ten="Bai hat", phu="Nghe si", bia=_bia_gia()))
    assert not _co_mau(anh, MAU["nhan"], sai_so=20)


def test_co_phan_tram_thi_ve_thanh_tien_trinh(qapp):
    khong = _ve(row.DuLieuDong(ten="Bai", phu="x", phan_tram=None))
    co = _ve(row.DuLieuDong(ten="Bai", phu="x", phan_tram=50))
    assert not _co_mau(khong, MAU["nhan"], sai_so=20)
    assert _co_mau(co, MAU["nhan"], sai_so=20)


def test_phan_tram_bang_khong_khong_ve_phan_da_xong(qapp):
    """Thanh tien trinh 0% ma van co mot vach mau nhan la noi doi."""
    anh = _ve(row.DuLieuDong(ten="Bai", phu="x", phan_tram=0))
    assert not _co_mau(anh, MAU["nhan"], sai_so=20)


def test_khong_nem_khi_dong_qua_hep(qapp):
    """Cua so thu hep het co thi vung chu co the am. Khong duoc nem."""
    _ve(row.DuLieuDong(ten="Ten rat dai " * 10, phu="Nghe si"), rong=60)


def test_khong_co_bia_thi_ve_o_giu_cho(qapp):
    anh = _ve(row.DuLieuDong(ten="Mousike", phu="x", bia=None, chu_dau="M"))
    assert _co_mau(anh, MAU["nen_chon"])


def test_chu_phai_dung_mau_duoc_chi_dinh(qapp):
    """Hang doi tai dung mau loi cho muc that bai."""
    anh = _ve(
        row.DuLieuDong(ten="Bai", phu="x", chu_phai="lỗi", mau_chu_phai="loi")
    )
    assert _co_mau(anh, MAU["loi"], sai_so=40)


def test_dong_phu_doi_mau_duoc(qapp):
    """Muc hang doi that bai phai doc ra loi ngay o dong phu - cot phai cua no
    dang trong nen mau_chu_phai khong giup gi."""
    anh = _ve(
        row.DuLieuDong(
            ten="Bai", phu="thất bại: po_token", bia=_bia_gia(), mau_phu="loi"
        )
    )
    assert _co_mau(anh, MAU["loi"], sai_so=40)


def test_dong_phu_mac_dinh_khong_phai_mau_loi(qapp):
    anh = _ve(row.DuLieuDong(ten="Bai", phu="đang chờ", bia=_bia_gia()))
    assert not _co_mau(anh, MAU["loi"], sai_so=25)
