import os
import random

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QColor, QImage, QPixmap  # noqa: E402

from musicplayer.config import load_config  # noqa: E402
from musicplayer.library import Library, NewTrack  # noqa: E402
from musicplayer.paths import resolve_paths  # noqa: E402
from musicplayer.playback import Playback  # noqa: E402
from musicplayer.queue import Queue  # noqa: E402
from musicplayer.ui import motion  # noqa: E402
from musicplayer.ui.ambient_canvas import NenDongToanCuaSo  # noqa: E402
from musicplayer.ui.covers import BoNhoDemAnhBia, bang_mau_anh_bia  # noqa: E402
from musicplayer.ui.main_window import MainWindow  # noqa: E402
from tests.fakes import PlayerGia  # noqa: E402


def _bia_mau() -> QPixmap:
    img = QImage(48, 48, QImage.Format.Format_ARGB32)
    for y in range(48):
        for x in range(48):
            if x < 24 and y < 24:
                c = QColor("#e11d48")
            elif x >= 24 and y < 24:
                c = QColor("#2563eb")
            elif x < 24 and y >= 24:
                c = QColor("#f59e0b")
            else:
                c = QColor("#7c3aed")
            img.setPixelColor(x, y, c)
    return QPixmap.fromImage(img)


def _tao_cua_so(qtbot, tmp_path, so_bai: int = 2):
    (tmp_path / "data").mkdir(exist_ok=True)
    paths = resolve_paths(tmp_path)
    paths.covers_dir.mkdir(parents=True, exist_ok=True)
    lib = Library(paths)
    _bia_mau().save(str(paths.covers_dir / "c0.png"), "PNG")
    for i in range(so_bai):
        lib.add(
            NewTrack(
                video_id=f"vid_{i:06d}",
                title=f"Bai hat {i}",
                artist=f"Ca si {i}",
                duration_sec=180,
                file_path=f"{i}.m4a",
                cover_path="c0.png",
                source="search",
            )
        )
    pb = Playback(lib, PlayerGia(), Queue(lib.all_tracks(), rng=random.Random(1)))
    win = MainWindow(lib, pb)
    win.dat_config(load_config(paths), paths)
    qtbot.addWidget(win)
    return win, paths, lib


def test_bang_mau_anh_bia_bon_goc_va_fallback(qtbot):
    bo = bang_mau_anh_bia(_bia_mau())
    assert len(bo) == 4
    assert all(isinstance(c, QColor) and c.isValid() for c in bo)
    assert len({c.name() for c in bo}) >= 3

    bo_fallback = bang_mau_anh_bia(None, QColor("#3b82f6"))
    assert len(bo_fallback) == 4
    assert all(c.isValid() for c in bo_fallback)


def test_bang_mau_tach_biet_hai_bia_gan_giong(qtbot):
    """Hai bia MV cung nen toi 85% nhung khac diem sang 15% phai cho dai mau chu dao khac biet ro."""
    def _tao_bia_mv(mau_diem: str) -> QPixmap:
        img = QImage(64, 64, QImage.Format.Format_ARGB32)
        img.fill(QColor("#181c28"))
        for y in range(20, 44):
            for x in range(22, 42):
                img.setPixelColor(x, y, QColor(mau_diem))
        return QPixmap.fromImage(img)

    bo_vang = bang_mau_anh_bia(_tao_bia_mv("#f59e0b"))
    bo_xanh = bang_mau_anh_bia(_tao_bia_mv("#10b981"))

    h1 = bo_vang[0].getHsvF()[0]
    h2 = bo_xanh[0].getHsvF()[0]
    cach = min(abs(h1 - h2), 1.0 - abs(h1 - h2))
    assert cach >= 0.15
    # Moi bai phai co it nhat 3 dai mau tach biet tren vong sac
    hs_vang = [c.getHsvF()[0] for c in bo_vang]
    assert max(min(abs(a - b), 1.0 - abs(a - b)) for a in hs_vang for b in hs_vang) >= 0.12


def test_canvas_nen_dong_timer_tu_ngu(qtbot, monkeypatch):
    # Ke ca khi OS bao giam_chuyen_dong=True, nen dong van hoat dong khi user chon mesh_dong
    monkeypatch.setattr(motion, "giam_chuyen_dong", lambda: True)
    canvas = NenDongToanCuaSo()
    qtbot.addWidget(canvas)
    canvas.resize(640, 400)
    canvas.show()

    canvas.dat_anh_bia(_bia_mau(), khoa="c0")
    # Khi dang hien o che do mesh_dong, nen tho nhe ngay ca luc tam dung
    assert canvas.dang_chay_timer()
    pha_dau = canvas._pha
    canvas._nhip_chuyen_dong()
    buoc_tam_dung = canvas._pha - pha_dau

    canvas.dat_dang_phat(True)
    assert canvas.dang_chay_timer()
    pha_phat = canvas._pha
    canvas._nhip_chuyen_dong()
    buoc_dang_phat = canvas._pha - pha_phat
    assert buoc_dang_phat > buoc_tam_dung > 0.0

    # Doi sang che do tinh hoac an cua so -> 0% CPU ngay lap tuc
    canvas.dat_kieu_nen("tinh")
    assert not canvas.dang_chay_timer()

    canvas.dat_kieu_nen("mesh_dong")
    assert canvas.dang_chay_timer()
    canvas.hide()
    assert not canvas.dang_chay_timer()


def test_canvas_khung_hinh_chuyen_dong_that(qtbot):
    canvas = NenDongToanCuaSo()
    qtbot.addWidget(canvas)
    canvas.resize(320, 180)
    canvas.dat_che_do_dang_phat(True)
    canvas.dat_anh_bia(_bia_mau(), khoa="c0")
    canvas.dat_dang_phat(True)
    canvas.show()

    pm1 = QPixmap(320, 180)
    canvas.render(pm1)
    img1 = pm1.toImage()

    for _ in range(25):
        canvas._nhip_chuyen_dong()

    pm2 = QPixmap(320, 180)
    canvas.render(pm2)
    img2 = pm2.toImage()

    khac = 0
    for y in range(0, 180, 4):
        for x in range(0, 320, 4):
            c1 = img1.pixelColor(x, y)
            c2 = img2.pixelColor(x, y)
            if (
                abs(c1.red() - c2.red())
                + abs(c1.green() - c2.green())
                + abs(c1.blue() - c2.blue())
                >= 8
            ):
                khac += 1
    assert khac > 400


def test_cat_vuong_anh_16_9_va_cat_vien_den_youtube(qtbot, tmp_path):
    cache = BoNhoDemAnhBia(tmp_path)

    # 1. Anh YouTube 16:9 (640x360) -> cat vuong trung tam 256x256, khong meo ti le
    img_16_9 = QImage(640, 360, QImage.Format.Format_ARGB32)
    img_16_9.fill(QColor("#1d4ed8"))
    img_16_9.save(str(tmp_path / "yt_16_9.png"), "PNG")
    pm_16_9 = cache.lay("yt_16_9.png", 256)
    assert pm_16_9 is not None
    assert pm_16_9.width() == 256
    assert pm_16_9.height() == 256

    # 2. Anh YouTube hqdefault 4:3 (480x360) co 2 dai vien den 48px tren/duoi
    img_4_3 = QImage(480, 360, QImage.Format.Format_ARGB32)
    img_4_3.fill(QColor("#000000"))
    for y in range(48, 312):
        for x in range(480):
            img_4_3.setPixelColor(x, y, QColor("#e11d48"))
    img_4_3.save(str(tmp_path / "yt_4_3.png"), "PNG")

    pm_4_3 = cache.lay("yt_4_3.png", 256)
    assert pm_4_3 is not None
    assert pm_4_3.width() == 256
    assert pm_4_3.height() == 256
    out = pm_4_3.toImage()
    # Vien den tren & duoi da bi cat bo -> mep tren va mep duoi phai la mau do #e11d48
    assert out.pixelColor(128, 4).red() > 180
    assert out.pixelColor(128, 251).red() > 180

    pm_bo = cache.lay_bo_goc("yt_4_3.png", 48, 48, 6.0)
    assert pm_bo is not None
    assert pm_bo.width() == 48
    assert pm_bo.height() == 48
    assert pm_bo.toImage().pixelColor(24, 3).red() > 180


def test_phuong_an_3_mo_thang_dang_phat_khi_co_nhac(qtbot, tmp_path):
    win, paths, _ = _tao_cua_so(qtbot, tmp_path, so_bai=3)
    win.show()

    # Co nhac -> mo thang man hinh Dang phat + tab mac dinh Sap phat
    assert win.dang_o_man_hinh_dang_phat() is True
    assert win.thanh_tren.nut_tab_dang_phat.isChecked() is True
    assert win.thanh_tren.nut_tab_thu_vien.isChecked() is False
    assert not win.thanh_tren.o_tim.isVisible()
    assert not win.thanh_tren.nut_them.isVisible()
    assert win.man_hinh_dang_phat.tab_hien_tai() == "sap_phat"
    assert win.minimumWidth() <= 683
    assert win.minimumHeight() <= 480

    # Bam chuyen sang Thu vien -> thanh tim kiem va nut Them nhac hien lai
    win.thanh_tren.nut_tab_thu_vien.click()
    assert win.dang_o_man_hinh_dang_phat() is False
    assert win.thanh_tren.o_tim.isVisible()
    assert win.thanh_tren.nut_them.isVisible()
    assert win.minimumWidth() <= 683
    assert win.minimumHeight() <= 480

    # Doi tab sang Loi va luu vao config
    win.thanh_tren.nut_tab_dang_phat.click()
    win.thanh_tren.nut_np_loi.click()
    assert win.man_hinh_dang_phat.tab_hien_tai() == "loi"
    assert load_config(paths)["tab_dang_phat"] == "loi"


def test_thu_vien_rong_van_mo_man_thu_vien(qtbot, tmp_path):
    win, _, _ = _tao_cua_so(qtbot, tmp_path, so_bai=0)
    win.show()
    assert win.dang_o_man_hinh_dang_phat() is False
    assert win.thanh_tren.nut_tab_thu_vien.isChecked() is True


def test_cai_dat_doi_kieu_nen_cap_nhat_canvas_va_playlist_co_bia(qtbot, tmp_path):
    win, paths, lib = _tao_cua_so(qtbot, tmp_path, so_bai=2)
    pl = lib.tao_playlist("Chill")
    lib.them_vao_playlist(pl.id, [t.id for t in lib.all_tracks()])
    win._on_thu_vien_doi_ngoai()
    win.doi_muc("cai_dat")
    win.show()

    win.trang_cai_dat._nut_kieu_nen["tinh"].click()
    assert load_config(paths)["kieu_nen"] == "tinh"
    assert win.nen_toan_cua_so._kieu_nen == "tinh"
    assert pl.id in win.sidebar._nut_playlist
