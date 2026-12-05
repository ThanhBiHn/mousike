"""Bo test cho Dot 6: 5 Theme + Auto Accent, icon vector moi, Floating Glass Dock,
man hinh Dang phat toan cua so (Karaoke), hover Play, Ambient Glow va thanh pill.
"""

import os
import random
import re

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PySide6.QtCore import QEvent, QModelIndex, QObject, QPointF, QRect, QRectF, Qt, Signal  # noqa: E402
from PySide6.QtGui import QColor, QImage, QMouseEvent, QPainter, QPixmap  # noqa: E402
from PySide6.QtWidgets import QStyle, QStyleOptionViewItem  # noqa: E402

from musicplayer.config import DEFAULTS, load_config  # noqa: E402
from musicplayer.library import Library, NewTrack  # noqa: E402
from musicplayer.lyrics import luu_lrc_cuc_bo  # noqa: E402
from musicplayer.paths import resolve_paths  # noqa: E402
from musicplayer.playback import Playback  # noqa: E402
from musicplayer.queue import Queue  # noqa: E402
from musicplayer.ui.covers import BoNhoDemAnhBia  # noqa: E402
from musicplayer.ui.main_window import MainWindow  # noqa: E402
from musicplayer.ui.now_playing_view import ManHinhDangPhat  # noqa: E402
from musicplayer.ui.player_bar import PlayerBar  # noqa: E402
from musicplayer.ui.row import DuLieuDong, ve_dong  # noqa: E402
from musicplayer.ui.settings_page import SettingsPage  # noqa: E402
from musicplayer.ui.style import sinh_qss  # noqa: E402
from musicplayer.ui.theme import MAU, THEMES, ap_dung_theme, theme_hien_tai  # noqa: E402
from musicplayer.ui.track_list import TrackDelegate, TrackListModel  # noqa: E402
from musicplayer.ui.vector_icons import ve_icon_vector  # noqa: E402
from tests.test_theme import CAP_TUONG_PHAN, ti_so_tuong_phan  # noqa: E402


class _PlayerGia(QObject):
    state_changed = Signal(str)
    position_changed = Signal("qlonglong")
    duration_changed = Signal("qlonglong")
    track_finished = Signal()

    def __init__(self):
        super().__init__()
        self.state = "stopped"
        self.volume = 70
        self.position_ms = 0
        self.duration_ms = 200_000
        self.rate = 1.0

    def play(self, path):
        self.state = "playing"
        self.state_changed.emit("playing")

    def pause(self):
        self.state = "paused"
        self.state_changed.emit("paused")

    def resume(self):
        self.state = "playing"
        self.state_changed.emit("playing")

    def stop(self):
        self.state = "stopped"
        self.state_changed.emit("stopped")

    def seek(self, ms):
        self.position_ms = int(ms)
        self.position_changed.emit(int(ms))

    def set_volume(self, v):
        self.volume = int(v)

    def set_playback_rate(self, rate: float):
        self.rate = float(rate)


@pytest.fixture(autouse=True)
def _khoi_phuc_theme():
    yield
    ap_dung_theme("obsidian")


def _tao_lib(tmp_path):
    (tmp_path / "data").mkdir(parents=True, exist_ok=True)
    paths = resolve_paths(tmp_path)
    paths.music_dir.mkdir(parents=True, exist_ok=True)
    return paths, Library(paths)


def _them_bai(lib: Library, vid: str, title: str, artist: str, cover: str | None = None):
    tep = lib.paths.music_dir / f"{vid}.m4a"
    tep.write_bytes(b"nhac-gia")
    tid = lib.add(
        NewTrack(
            video_id=vid,
            title=title,
            artist=artist,
            duration_sec=210,
            file_path=f"{vid}.m4a",
            cover_path=cover,
            source="search",
        )
    )
    return lib.track_by_id(tid)


# --- 1. Bo 5 Theme & WCAG & QSS ---------------------------------------------


@pytest.mark.parametrize("ten_theme", list(THEMES.keys()))
def test_moi_theme_dat_chuan_hex_tuong_phan_va_qss(ten_theme, qapp):
    assert ap_dung_theme(ten_theme) == ten_theme
    assert theme_hien_tai() == ten_theme

    for khoa, gia_tri in MAU.items():
        assert re.fullmatch(r"#[0-9a-fA-F]{6}", gia_tri), f"{ten_theme}.{khoa}"

    for truoc, sau, can in CAP_TUONG_PHAN:
        ty_so = ti_so_tuong_phan(MAU[truoc], MAU[sau])
        assert ty_so >= can, f"{ten_theme}: {truoc} tren {sau} chi dat {ty_so:.2f}"

    qss = sinh_qss()
    assert re.findall(r"\{[a-z_]+\}", qss) == []
    hop_le = {v.lower() for v in MAU.values()}
    trong_qss = {m.lower() for m in re.findall(r"#[0-9a-fA-F]{6}", qss)}
    assert trong_qss <= hop_le


def test_ap_dung_theme_voi_mau_dong_va_khoi_phuc():
    ap_dung_theme("obsidian", mau_dong=("#ff6688", "#ff99aa", "#cc4466"))
    assert MAU["nhan"] == "#ff6688"
    assert MAU["nhan_sang"] == "#ff99aa"
    ap_dung_theme("obsidian")
    assert MAU["nhan"] == THEMES["obsidian"]["nhan"]


# --- 2. Icon vector moi -----------------------------------------------------


@pytest.mark.parametrize("ten", ("loi", "hang_doi", "phong_to", "tim", "tim_day"))
def test_icon_vector_moi_ve_duoc_ra_diem_anh(qapp, ten):
    pm = QPixmap(32, 32)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    ve_icon_vector(p, ten, QRectF(0, 0, 32, 32), QColor("#f4f4f6"), co=16.0)
    p.end()
    img = pm.toImage()
    assert any(img.pixelColor(x, y).alpha() > 0 for x in range(32) for y in range(32))


# --- 3. Floating Glass Dock (PlayerBar) & Hover Play -------------------------


def test_player_bar_dock_va_mo_man_hinh_dang_phat(qtbot, tmp_path):
    bar = PlayerBar(BoNhoDemAnhBia(tmp_path))
    qtbot.addWidget(bar)
    bar.resize(720, 84)
    bar.dat_mau_nhan(QColor("#a855f7"))
    pm = QPixmap(bar.size())
    bar.render(pm)
    assert not pm.isNull()

    with qtbot.waitSignal(bar.yeu_cau_mo_dang_phat, timeout=1000):
        bar.nut_phong_to.click()

    with qtbot.waitSignal(bar.yeu_cau_mo_dang_phat, timeout=1000):
        ev = QMouseEvent(
            QEvent.Type.MouseButtonRelease,
            QPointF(10.0, 10.0),
            QPointF(10.0, 10.0),
            Qt.MouseButton.LeftButton,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
        )
        bar.anh_bia.mouseReleaseEvent(ev)


def test_hover_play_tren_dong_va_the_luoi_ve_khong_loi(qtbot, tmp_path):
    _, lib = _tao_lib(tmp_path)
    t = _them_bai(lib, "vid00000001", "Mot", "Ca si")
    cache = BoNhoDemAnhBia(lib.paths.covers_dir)

    pm = QPixmap(400, 58)
    p = QPainter(pm)
    ve_dong(p, QRect(0, 0, 400, 58), DuLieuDong(ten="Mot", phu="Ca si"), di_qua=True)
    p.end()
    assert not pm.isNull()

    model = TrackListModel([t])
    delegate = TrackDelegate(cache)
    delegate.che_do_luoi = True
    opt = QStyleOptionViewItem()
    opt.rect = QRect(0, 0, 156, 202)
    opt.state = QStyle.StateFlag.State_MouseOver
    pm_luoi = QPixmap(156, 202)
    p2 = QPainter(pm_luoi)
    delegate.paint(p2, opt, model.index(0, 0))
    p2.end()
    assert not pm_luoi.isNull()


# --- 4. Man hinh Dang phat toan cua so (Cinema / Karaoke View) --------------


def test_man_hinh_dang_phat_karaoke_va_yeu_thich(qtbot, tmp_path):
    paths, lib = _tao_lib(tmp_path)
    img = QImage(120, 120, QImage.Format.Format_ARGB32)
    img.fill(QColor("#5b8def"))
    img.save(str(paths.covers_dir / "c1.png"))
    t = _them_bai(lib, "vid00000001", "Dem Trang", "Ca si", cover="c1.png")
    nhac = paths.music_dir / t.file_path
    luu_lrc_cuc_bo(nhac, "[00:01.00]Dong mot\n[00:05.00]Dong hai\n")

    man = ManHinhDangPhat(BoNhoDemAnhBia(paths.covers_dir))
    qtbot.addWidget(man)
    man.resize(820, 520)
    man.dat_bai(t, nhac, tu_dong_tai_mang=False)
    man.dat_dang_phat(True)

    assert "Dem Trang" in man.nhan_ten.text()
    assert man.danh_sach_loi.count() == 2

    man.cap_nhat_vi_tri(5500)
    assert man._chi_so_dang_hat == 1
    assert man.danh_sach_loi.item(1).font().bold() is True

    with qtbot.waitSignal(man.yeu_cau_tua, timeout=1000) as bat_tua:
        man.danh_sach_loi.itemClicked.emit(man.danh_sach_loi.item(0))
    assert bat_tua.args == [1000]

    with qtbot.waitSignal(man.yeu_cau_doi_yeu_thich, timeout=1000) as bat_yt:
        man.nut_yeu_thich.click()
    assert bat_yt.args == [t.id, True]

    # Tab Sap phat ngay trong ManHinhDangPhat
    man.chuyen_tab("sap_phat")
    assert man.chong_phai.currentWidget() is man.bang_sap_phat
    man.chuyen_tab("loi")

    pm = QPixmap(man.size())
    man.render(pm)
    assert not pm.isNull()


def test_bang_hang_doi_phat_phim_alt_doi_thu_tu(qtbot, tmp_path):
    from musicplayer.ui.up_next_panel import BangHangDoiPhat

    _, lib = _tao_lib(tmp_path)
    t1 = _them_bai(lib, "vid00000001", "Bai A", "Ca si")
    t2 = _them_bai(lib, "vid00000002", "Bai B", "Ca si")
    bang = BangHangDoiPhat(BoNhoDemAnhBia(lib.paths.covers_dir))
    qtbot.addWidget(bang)
    bang.dat_hang_doi([(0, t1), (1, t2)], 0)
    bang.danh_sach.setCurrentRow(0)
    with qtbot.waitSignal(bang.yeu_cau_di_chuyen, timeout=1000) as bat:
        qtbot.keyClick(bang.danh_sach, Qt.Key.Key_Down, Qt.KeyboardModifier.AltModifier)
    assert bat.args == [0, 1]


# --- 5. MainWindow tich hop: Cinema Mode, Pill loc nhanh, Doi theme ---------


def test_main_window_cinema_mode_pills_va_doi_theme(qtbot, tmp_path):
    paths, lib = _tao_lib(tmp_path)
    t1 = _them_bai(lib, "vid00000001", "Mot", "A")
    t2 = _them_bai(lib, "vid00000002", "Hai", "B")
    lib.dat_yeu_thich(t1.id, True)
    lib.mark_played(t2.id)

    pb = Playback(lib, _PlayerGia(), Queue(lib.all_tracks()))
    win = MainWindow(lib, pb)
    win.dat_config(load_config(paths), paths)
    qtbot.addWidget(win)
    win.show()

    # Pill loc nhanh: Yeu thich -> Nghe nhieu -> Tat ca.
    win.nut_pill["yeu_thich"].click()
    assert win._loc_yeu_thich is True
    assert win.sidebar._nut_smart["yeu_thich"].isChecked() is True
    assert win.danh_sach.model().rowCount() == 1
    assert win.danh_sach.track_tai(0).id == t1.id

    win.nut_pill["nghe_nhieu"].click()
    assert win.smart_playlist_hien_tai == "nghe_nhieu"
    assert win.danh_sach.model().rowCount() == 1
    assert win.danh_sach.track_tai(0).id == t2.id

    win.nut_pill["tat_ca"].click()
    assert win.danh_sach.model().rowCount() == 2

    # Phim tat Ctrl+P mo man hinh Dang phat, Esc thu gon lai.
    assert not win.dang_o_man_hinh_dang_phat()
    assert win.xu_ly_phim_tat(Qt.Key.Key_P, Qt.KeyboardModifier.ControlModifier) is True
    assert win.dang_o_man_hinh_dang_phat() is True
    assert win.xu_ly_phim_tat(Qt.Key.Key_Escape, Qt.KeyboardModifier.NoModifier) is True
    assert not win.dang_o_man_hinh_dang_phat()

    # Doi che do Sang/Toi va mau nhan tu SettingsPage -> MainWindow doi theo ngay.
    from musicplayer.ui.theme import BANG_NEN, BO_MAU_NHAN, la_nen_sang

    win.trang_cai_dat._nut_che_do["sang"].click()
    assert la_nen_sang() is True
    assert MAU["nen"] == BANG_NEN["sang"]["nen"]

    win.trang_cai_dat._nut_mau_nhan["violet"].click()
    assert load_config(paths)["mau_nhan"] == "violet"
    assert MAU["nhan"] == BO_MAU_NHAN["violet"]["sang"]["nhan"]

    win.trang_cai_dat._nut_che_do["toi"].click()
    assert la_nen_sang() is False
    assert MAU["nhan"] == BO_MAU_NHAN["violet"]["toi"]["nhan"]


# --- 6. Xao tron ngau nhien moi khi mo app ----------------------------------


def test_xao_tron_khi_mo_mac_dinh_va_doi_moi_khi_restart(qtbot, tmp_path):
    assert DEFAULTS["xao_tron_khi_mo"] is True
    paths, lib = _tao_lib(tmp_path)
    tracks = [_them_bai(lib, f"vid000000{i:02d}", f"Bai {i}", "Ca si") for i in range(10)]
    mong_doi_ids = {t.id for t in tracks}

    pb = Playback(lib, _PlayerGia(), Queue(lib.all_tracks()))
    win = MainWindow(lib, pb)
    win.dat_config(load_config(paths), paths)
    qtbot.addWidget(win)

    assert win.hop_sap_xep.currentData() == "ngau_nhien"
    thu_tu_1 = [win.danh_sach.track_tai(i).id for i in range(win.danh_sach.model().rowCount())]
    assert set(thu_tu_1) == mong_doi_ids

    # Trong cung mot phien lam viec, nap lai khong lam dao lon thu tu dang xem.
    win.nap_lai_danh_sach()
    thu_tu_1_lap = [
        win.danh_sach.track_tai(i).id for i in range(win.danh_sach.model().rowCount())
    ]
    assert thu_tu_1_lap == thu_tu_1

    # Gia lap hai lan mo app voi hai rng doc lap -> thu tu khac nhau.
    win.xao_tron_lai_danh_sach(random.Random(101))
    thu_tu_a = [win.danh_sach.track_tai(i).id for i in range(win.danh_sach.model().rowCount())]

    win2 = MainWindow(lib, Playback(lib, _PlayerGia(), Queue(lib.all_tracks())))
    qtbot.addWidget(win2)
    win2.xao_tron_lai_danh_sach(random.Random(202))
    thu_tu_b = [win2.danh_sach.track_tai(i).id for i in range(win2.danh_sach.model().rowCount())]

    assert set(thu_tu_a) == mong_doi_ids
    assert set(thu_tu_b) == mong_doi_ids
    assert thu_tu_a != thu_tu_b


def test_xao_tron_khi_mo_tat_va_giu_thu_tu_gan_day(qtbot, tmp_path):
    paths, lib = _tao_lib(tmp_path)
    t1 = _them_bai(lib, "vid00000001", "Mot", "A")
    t2 = _them_bai(lib, "vid00000002", "Hai", "B")
    lib.mark_played(t1.id)
    lib.mark_played(t2.id)

    cfg = load_config(paths)
    cfg["xao_tron_khi_mo"] = False
    win = MainWindow(lib, Playback(lib, _PlayerGia(), Queue(lib.all_tracks())))
    win.dat_config(cfg, paths)
    qtbot.addWidget(win)
    assert win.hop_sap_xep.currentData() == "mac_dinh"

    # Khi bat ngau_nhien, muc Nghe gan day van giu thu tu gan day nhat.
    cfg_bat = dict(cfg, xao_tron_khi_mo=True)
    win2 = MainWindow(lib, Playback(lib, _PlayerGia(), Queue(lib.all_tracks())))
    win2.dat_config(cfg_bat, paths)
    qtbot.addWidget(win2)
    assert win2.hop_sap_xep.currentData() == "ngau_nhien"
    win2.doi_muc("gan_day")
    hien_thi = [win2.danh_sach.track_tai(i).id for i in range(win2.danh_sach.model().rowCount())]
    assert hien_thi == [t.id for t in lib.recent_tracks()]


def test_cai_dat_cong_tac_xao_tron_khi_mo(qtbot, tmp_path):
    paths, lib = _tao_lib(tmp_path)
    trang = SettingsPage(lib)
    qtbot.addWidget(trang)

    assert trang.cong_tac_xao_tron_khi_mo.isChecked() is True
    trang.cong_tac_xao_tron_khi_mo.setChecked(False)
    assert load_config(paths)["xao_tron_khi_mo"] is False
