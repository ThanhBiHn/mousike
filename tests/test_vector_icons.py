import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QPainter, QPixmap  # noqa: E402

from musicplayer.ui.vector_icons import ve_icon_vector  # noqa: E402

CAC_ICON = (
    "play",
    "pause",
    "truoc",
    "sau",
    "ngau_nhien",
    "lap",
    "lap_mot",
    "loa",
    "loa_vua",
    "loa_tat",
    "hen_gio",
    "mo_rong",
    "dong",
    "luoi",
    "danh_sach",
    "hamburger",
    "lui",
    "toi",
    "them",
    "thong_ke",
    "len_man_hinh",
    "xuong_man_hinh",
    "ba_cham",
    "playlist",
    "thu_nho_cua_so",
    "phong_to_cua_so",
    "khoi_phuc_cua_so",
    "nhac",
    "gan_day",
    "tai",
    "cai_dat",
    "tim_kiem",
)


def test_moi_icon_vector_deu_ve_duoc_ra_diem_anh(qapp):
    """Moi ten icon dieu khien phai ve ra hinh co alpha > 0, khong rong."""
    for ten in CAC_ICON:
        pm = QPixmap(32, 32)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        ve_icon_vector(p, ten, QRectF(0, 0, 32, 32), QColor("#f4f4f6"), co=16.0)
        p.end()

        img = pm.toImage()
        co_diem = any(
            img.pixelColor(x, y).alpha() > 0
            for x in range(32)
            for y in range(32)
        )
        assert co_diem, f"icon vector '{ten}' khong ve ra diem anh nao"
