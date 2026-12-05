import os
import random

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

from musicplayer.library import Library, NewTrack  # noqa: E402
from musicplayer.paths import resolve_paths  # noqa: E402
from musicplayer.playback import Playback  # noqa: E402
from musicplayer.queue import Queue, RepeatMode  # noqa: E402
from musicplayer.ui.main_window import MainWindow  # noqa: E402
from musicplayer.ui.theme import MAU  # noqa: E402
from tests.fakes import PlayerGia  # noqa: E402


@pytest.fixture
def library(tmp_path):
    (tmp_path / "data").mkdir()
    lib = Library(resolve_paths(tmp_path))
    for i in range(3):
        lib.add(
            NewTrack(
                video_id=f"vid{i}",
                title=f"Bai {i}",
                artist="Ca si",
                duration_sec=200,
                file_path=f"Ca si/Bai {i} [vid{i}].m4a",
                cover_path=None,
                source="search",
            )
        )
    return lib


@pytest.fixture
def cua_so(qtbot, library):
    pb = Playback(
        library, PlayerGia(), Queue(library.all_tracks(), rng=random.Random(1))
    )
    w = MainWindow(library, pb)
    qtbot.addWidget(w)
    return w


def test_hien_du_so_bai(cua_so):
    assert cua_so.danh_sach.model().rowCount() == 3


def test_loc_thu_vien_bang_o_tim(cua_so):
    cua_so.o_tim.setText("Bai 1")
    assert cua_so.danh_sach.model().rowCount() == 1


def test_loc_khong_dau_van_ra(cua_so):
    cua_so.o_tim.setText("ca si")
    assert cua_so.danh_sach.model().rowCount() == 3


def test_xoa_o_tim_thi_hien_lai_het(cua_so):
    cua_so.o_tim.setText("Bai 1")
    cua_so.o_tim.setText("")
    assert cua_so.danh_sach.model().rowCount() == 3


def test_bam_dup_thi_phat_dung_bai(cua_so):
    # all_tracks() sap theo added_at DESC nen khong duoc gia dinh thu tu them.
    mong_doi = cua_so.danh_sach.track_tai(2)
    cua_so.danh_sach.yeu_cau_phat.emit(2)
    assert cua_so.playback.queue.current.id == mong_doi.id
    assert cua_so.playback.player.state == "playing"


def test_loc_roi_bam_dup_phat_dung_bai_vua_bam(cua_so):
    """Loi that: chi so DONG tren man hinh bi dung lam chi so trong HANG DOI."""
    cua_so.o_tim.setText("Bai 0")
    assert cua_so.danh_sach.model().rowCount() == 1
    mong_doi = cua_so.danh_sach.track_tai(0)
    cua_so.danh_sach.yeu_cau_phat.emit(0)
    assert cua_so.playback.queue.current.id == mong_doi.id
    assert cua_so.playback.queue.current.title == "Bai 0"


def test_bai_them_sau_khi_mo_cua_so_van_phat_duoc(cua_so, library):
    """Bai tai ve luc app dang chay phai vao duoc hang doi."""
    from musicplayer.library import NewTrack

    library.add(
        NewTrack(
            video_id="moi",
            title="Bai moi",
            artist="Ca si",
            duration_sec=200,
            file_path="Ca si/Bai moi [moi].m4a",
            cover_path=None,
            source="search",
        )
    )
    cua_so.nap_lai_danh_sach()
    assert cua_so.danh_sach.model().rowCount() == 4

    dong = next(
        i
        for i in range(4)
        if cua_so.danh_sach.track_tai(i).title == "Bai moi"
    )
    cua_so.danh_sach.yeu_cau_phat.emit(dong)
    assert cua_so.playback.queue.current.title == "Bai moi"


def test_doi_bai_thi_thanh_duoi_cap_nhat(cua_so):
    cua_so.playback.play_index(1)
    assert "Bai 1" in cua_so.thanh_duoi.nhan_ten.text()


def test_doi_bai_thi_danh_sach_danh_dau_dung(cua_so):
    cua_so.playback.play_index(1)
    dang = cua_so.playback.queue.current
    assert cua_so.danh_sach.model().id_dang_phat() == dang.id


def test_muc_nghe_gan_day_rong_luc_dau(cua_so):
    cua_so.doi_muc("gan_day")
    assert cua_so.danh_sach.model().rowCount() == 0


def test_muc_nghe_gan_day_hien_bai_da_nghe(cua_so, library):
    library.mark_played(library.all_tracks()[0].id)
    cua_so.doi_muc("gan_day")
    assert cua_so.danh_sach.model().rowCount() == 1


def test_bam_phat_dung_tren_thanh_duoi(cua_so):
    cua_so.playback.play_index(0)
    cua_so.thanh_duoi.nut_phat.click()
    assert cua_so.playback.player.state == "paused"


def test_thanh_duoi_tua_duoc(cua_so):
    cua_so.playback.play_index(0)
    cua_so.thanh_duoi.yeu_cau_tua.emit(30000)
    assert cua_so.playback.player.position_ms == 30000


def test_nut_bai_sau_tren_thanh_duoi(cua_so):
    cua_so.playback.play_index(0)
    cua_so.thanh_duoi.nut_sau.click()
    assert cua_so.playback.queue.current.title == "Bai 1"


def test_nut_lap_doi_vong_ba_che_do(cua_so):
    assert cua_so.playback.queue.repeat == RepeatMode.OFF
    cua_so.thanh_duoi.nut_lap.click()
    assert cua_so.playback.queue.repeat == RepeatMode.ALL
    cua_so.thanh_duoi.nut_lap.click()
    assert cua_so.playback.queue.repeat == RepeatMode.ONE
    cua_so.thanh_duoi.nut_lap.click()
    assert cua_so.playback.queue.repeat == RepeatMode.OFF


def test_nut_ngau_nhien_bat_tat(cua_so):
    cua_so.thanh_duoi.nut_ngau_nhien.click()
    assert cua_so.playback.queue.shuffle is True


def test_qss_duoc_gan_vao_cua_so(cua_so):
    assert MAU["nhan"] in cua_so.styleSheet()


def test_sidebar_co_dung_nam_muc(cua_so):
    assert cua_so.sidebar.khoa_cac_muc() == ["tat_ca", "gan_day", "dang_tai", "tim", "cai_dat"]


def test_doi_sang_muc_dang_tai_thi_doi_trang(cua_so):
    cua_so.show()
    cua_so.doi_muc("dang_tai")
    assert cua_so.chong.currentWidget() is cua_so.bang_tai
    assert cua_so.o_tim.isVisible()
    assert not cua_so.hop_sap_xep.isVisible()
    assert not cua_so.nut_che_do_xem.isVisible()


def test_quay_lai_muc_thu_vien_thi_ve_danh_sach_bai(cua_so):
    cua_so.show()
    cua_so.doi_muc("dang_tai")
    cua_so.doi_muc("tat_ca")
    assert cua_so.chong.currentWidget() is cua_so.chong_danh_sach
    assert cua_so.chong_danh_sach.currentWidget() is cua_so.danh_sach
    assert cua_so.o_tim.isVisible()
    assert cua_so.hop_sap_xep.isVisible()
    assert cua_so.danh_sach.model().rowCount() == 3


def test_bam_them_nhac_thi_sang_trang_tim_chu_khong_mo_hop_thoai(cua_so):
    cua_so.show()
    cua_so._on_them_nhac()
    assert cua_so.chong.currentWidget() is cua_so.trang_tim
    assert cua_so.sidebar.khoa_dang_chon() == "tim"


def test_thu_vien_trong_thi_hien_loi_moi_chu_khong_phai_o_den(cua_so):
    cua_so.show()
    cua_so.danh_sach.dat_tracks([])
    cua_so._cap_nhat_rong(0, "")
    assert cua_so.chong_danh_sach.currentWidget() is cua_so.rong_thu_vien
    assert cua_so.rong_thu_vien.nut.isVisible()


def test_loc_khong_khop_thi_nhac_lai_chu_da_go_va_an_nut(cua_so):
    """Bam "Them nhac" luc nay la vo nghia: van de la chu dang loc."""
    cua_so.show()
    cua_so._cap_nhat_rong(0, "xyz")
    assert cua_so.chong_danh_sach.currentWidget() is cua_so.rong_thu_vien
    assert "xyz" in cua_so.rong_thu_vien.nhan_tieu_de.text()
    assert not cua_so.rong_thu_vien.nut.isVisible()


def test_nut_them_nhac_khong_gian_khi_an_o_loc(cua_so):
    """An o loc di thi nut tro thanh muc duy nhat trong hang, va layout gian
    no ra het chieu ngang - trong nhu mot thanh mau chan ngang man hinh."""
    cua_so.resize(900, 600)
    cua_so.show()
    cua_so.doi_muc("tat_ca")
    rong_khi_co_o_loc = cua_so.nut_them.width()
    cua_so.doi_muc("dang_tai")
    assert cua_so.nut_them.width() == rong_khi_co_o_loc
    assert cua_so.nut_them.width() < 300


def test_nut_them_nhac_nam_sat_phai_ke_ca_khi_an_o_loc(cua_so):
    """Nut Them nhac o thanh tren luon giu o ben phai khi chuyen muc."""
    cua_so.resize(900, 600)
    cua_so.show()
    cua_so.doi_muc("dang_tai")
    assert cua_so.nut_them.geometry().right() >= cua_so.thanh_tren.width() - 150


def test_doi_sang_muc_cai_dat_thi_doi_trang(cua_so):
    cua_so.show()
    cua_so.doi_muc("cai_dat")
    assert cua_so.chong.currentWidget() is cua_so.trang_cai_dat
    assert not cua_so.hop_sap_xep.isVisible()
    assert not cua_so.nut_che_do_xem.isVisible()
    assert cua_so.thanh_tren.isVisible()


def test_trang_cai_dat_biet_hoi_trang_thai_phat(cua_so):
    """Khong noi hai nguon chan thi trang Cai dat cho doi thu muc trong luc
    dang phat, va file dang mo bi Windows khoa."""
    cua_so.show()
    assert cua_so.trang_cai_dat.ly_do_khong_doi_duoc() == ""
    cua_so.playback.play_index(0)
    assert cua_so.trang_cai_dat.ly_do_khong_doi_duoc() != ""


def test_xoa_bai_thi_bien_khoi_thu_vien(cua_so, library):
    truoc = len(library.all_tracks())
    bai = library.all_tracks()[0]
    cua_so.xoa_bai([bai.id])
    assert len(library.all_tracks()) == truoc - 1


def test_xoa_nhieu_bai_mot_lan(cua_so, library):
    ids = [t.id for t in library.all_tracks()[:2]]
    cua_so.xoa_bai(ids)
    assert len(library.all_tracks()) == 1


def test_xoa_xong_thi_nap_lai_danh_sach(cua_so, library):
    cua_so.show()
    cua_so.doi_muc("tat_ca")
    truoc = cua_so.danh_sach.model().rowCount()
    cua_so.xoa_bai([library.all_tracks()[0].id])
    assert cua_so.danh_sach.model().rowCount() == truoc - 1


def test_xoa_bai_dang_phat_thi_dung_nhac_truoc(cua_so, library):
    """Windows khoa file dang mo: unlink that bai im lang, ban ghi bien mat ma
    file van nam do, va nut Don se nhap lai chinh bai do."""
    cua_so.show()
    cua_so.playback.play_index(0)
    assert cua_so.playback.player.state == "playing"
    dang_phat = cua_so.playback.queue.current
    cua_so.xoa_bai([dang_phat.id])
    assert cua_so.playback.player.state != "playing"


def test_xoa_bai_khac_thi_khong_dung_nhac(cua_so, library):
    cua_so.show()
    cua_so.playback.play_index(0)
    dang_phat = cua_so.playback.queue.current
    khac = [t.id for t in library.all_tracks() if t.id != dang_phat.id][0]
    cua_so.xoa_bai([khac])
    assert cua_so.playback.player.state == "playing"


def test_xoa_danh_sach_rong_thi_khong_lam_gi(cua_so, library):
    truoc = len(library.all_tracks())
    cua_so.xoa_bai([])
    assert len(library.all_tracks()) == truoc


def test_loi_nhan_xac_nhan_neu_dich_danh_ten_bai(cua_so, library):
    """Mot bai thi neu dung ten. Nhieu bai thi neu so luong."""
    bai = library.all_tracks()[0]
    assert bai.title in cua_so.loi_xac_nhan_xoa([bai.id])
    ids = [t.id for t in library.all_tracks()[:2]]
    assert "2" in cua_so.loi_xac_nhan_xoa(ids)


def test_loi_nhan_xac_nhan_noi_ro_xoa_ca_file(cua_so, library):
    chu = cua_so.loi_xac_nhan_xoa([library.all_tracks()[0].id])
    assert "ổ đĩa" in chu.lower() or "file" in chu.lower()


def test_khoi_tao_cua_so_hien_bai_va_vi_tri_da_khoi_phuc(qtbot, library):
    from musicplayer.library import AppState

    tracks = library.all_tracks()
    library.save_state(AppState(current_track_id=tracks[1].id, position_ms=65000))
    pb = Playback(
        library, PlayerGia(), Queue(library.all_tracks(), rng=random.Random(1))
    )
    pb.restore_state()

    w = MainWindow(library, pb)
    qtbot.addWidget(w)

    assert tracks[1].title in w.thanh_duoi.nhan_ten.text()
    assert w.thanh_duoi.nhan_vi_tri.text() == "1:05"
    assert w.danh_sach.model().id_dang_phat() == tracks[1].id


def test_xoa_bai_loai_khoi_hang_doi_va_phat_thu_vien_doi(cua_so, library, qtbot):
    bai = library.all_tracks()[0]
    with qtbot.waitSignal(cua_so.thu_vien_doi, timeout=1000):
        cua_so.xoa_bai([bai.id])
    assert all(t.id != bai.id for t in cua_so.playback.queue.tracks)


def test_don_thu_vien_co_thay_doi_thi_phat_thu_vien_doi(cua_so, library, qtbot):
    # Xoa file cua bai dau tien de Don thu vien xoa ban ghi mo coi
    with qtbot.waitSignal(cua_so.thu_vien_doi, timeout=1000):
        cua_so.trang_cai_dat.nut_don.click()


def test_tieu_de_trang_va_thong_ke_cap_nhat_theo_muc(cua_so):
    cua_so.show()
    assert cua_so.nhan_tieu_de_trang.text() == "Tất cả bài hát"
    assert "3 bài" in cua_so.nhan_thong_ke_trang.text()

    cua_so.doi_muc("cai_dat")
    assert cua_so.nhan_tieu_de_trang.text() == "Cài đặt"
    assert cua_so.nhan_thong_ke_trang.text() == ""


def test_o_loc_co_nut_xoa_nhanh(cua_so):
    assert cua_so.o_tim.isClearButtonEnabled() is True


def test_doi_bai_cap_nhat_thanh_duoi_va_khong_sinh_lai_qss(cua_so, monkeypatch):
    cua_so.show()
    dem = []
    qss_goc = cua_so.setStyleSheet
    monkeypatch.setattr(cua_so, "setStyleSheet", lambda s: (dem.append(s), qss_goc(s)))

    cua_so.playback.play_index(1)
    assert "Bai 1" in cua_so.thanh_duoi.nhan_ten.text()
    assert cua_so.danh_sach.model().id_dang_phat() is not None
    assert dem == []


def test_thanh_tren_lich_su_sidebar_thu_gon_va_dan_link_url(cua_so):
    cua_so.show()
    assert not cua_so.thanh_tren.nut_lui.isEnabled()
    cua_so.doi_muc("gan_day")
    assert cua_so.thanh_tren.nut_lui.isEnabled()
    cua_so.thanh_tren.nut_lui.click()
    assert cua_so.muc_hien_tai == "tat_ca"
    assert cua_so.thanh_tren.nut_toi.isEnabled()
    cua_so.thanh_tren.nut_toi.click()
    assert cua_so.muc_hien_tai == "gan_day"

    # Nut hamburger thu gon sidebar 224 <-> 64
    cua_so.thanh_tren.nut_menu.click()
    assert cua_so.sidebar.width() == 64
    cua_so.thanh_tren.nut_menu.click()
    assert cua_so.sidebar.width() == 224

    # Dan URL YouTube vao TopBar nhan Enter -> sang trang Tim va xep hang offline an toan
    da_xep = []
    cua_so.trang_tim.dat_xep_hang(lambda vid, ten: (da_xep.append(vid), True)[1])
    url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    cua_so.o_tim.setText(url)
    cua_so.o_tim.returnPressed.emit()
    assert cua_so.muc_hien_tai == "tim"
    assert da_xep == ["dQw4w9WgXcQ"]
    assert cua_so.o_tim.text() == ""


def test_toast_undo_xoa_playlist_va_khong_ghi_de_thong_ke(cua_so, library):
    cua_so.show()
    tracks = library.all_tracks()
    pl = library.tao_playlist("Mix Test")
    library.them_vao_playlist(pl.id, [tracks[0].id, tracks[1].id])
    cua_so._cap_nhat_sidebar_playlist(ep=True)

    thong_ke_cu = cua_so.nhan_thong_ke_trang.text()
    cua_so._on_phat_tiep([tracks[2]])
    assert cua_so.toast.isVisible()
    assert cua_so.nhan_thong_ke_trang.text() == thong_ke_cu

    cua_so._on_xoa_playlist(pl.id)
    assert all(p.id != pl.id for p in library.danh_sach_playlist())
    assert cua_so.toast.isVisible()
    assert cua_so.toast.nut_hoan_tac.isVisible()

    cua_so.toast.nut_hoan_tac.click()
    pls_moi = [p for p in library.danh_sach_playlist() if p.name == "Mix Test"]
    assert len(pls_moi) == 1
    assert len(library.bai_trong_playlist(pls_moi[0].id)) == 2


def test_minimum_width_1000_bai_va_tiep_can_tab_focus(qtbot, tmp_path):
    from PySide6.QtCore import Qt
    from musicplayer.config import load_config
    from musicplayer.library import Library, NewTrack
    from musicplayer.paths import resolve_paths
    from musicplayer.playback import Playback
    from musicplayer.queue import Queue
    from musicplayer.ui.main_window import MainWindow

    class _FP:
        state = "stopped"; position_ms = 0; duration_ms = 0
        def __init__(self):
            from PySide6.QtCore import QObject, Signal
            class _S(QObject):
                position_changed = Signal("qlonglong")
                duration_changed = Signal("qlonglong")
                state_changed = Signal(str)
                track_finished = Signal()
            self._s = _S()
            self.position_changed = self._s.position_changed
            self.duration_changed = self._s.duration_changed
            self.state_changed = self._s.state_changed
            self.track_finished = self._s.track_finished
        def play(self, *a): pass
        def pause(self): pass
        def resume(self): pass
        def stop(self): pass
        def seek(self, *a): pass
        def set_volume(self, *a): pass

    (tmp_path / "data").mkdir()
    paths = resolve_paths(tmp_path)
    lib = Library(paths)
    ids = []
    for i in range(1000):
        tid = lib.add(
            NewTrack(
                video_id=f"v{i:010d}",
                title=f"Bai hat ten rat dai so {i} de kiem tra be rong",
                artist=f"Nghe si {i}",
                duration_sec=210,
                file_path=f"{i}.m4a",
                cover_path=None,
                source="search",
            )
        )
        ids.append(tid)
    lib.mark_played(ids[0])
    win = MainWindow(lib, Playback(lib, _FP(), Queue(lib.all_tracks())))
    win.dat_config(load_config(paths), paths)
    qtbot.addWidget(win)
    win.resize(1040, 680)
    win.show()

    assert win.minimumWidth() <= 683
    win.thanh_tren.nut_tab_thu_vien.click()
    assert win.minimumWidth() <= 683
    assert win.khung_nghe_nhanh.isVisible()
    for nut in (
        win.thanh_tren.nut_menu,
        win.thanh_tren.nut_lui,
        win.thanh_tren.nut_toi,
        win.thanh_tren.nut_thong_ke,
        win.thanh_tren.nut_them,
        win.nut_phat_tat_ca,
        win.nut_che_do_xem,
    ):
        assert nut.focusPolicy() == Qt.FocusPolicy.TabFocus
        assert nut.accessibleName().strip() != ""


def test_nut_thu_nho_an_cua_so_va_phat_da_thu_gon(cua_so, qtbot):
    cua_so.show()
    assert cua_so.isVisible()
    with qtbot.waitSignal(cua_so.da_thu_gon, timeout=1000):
        cua_so.thanh_tren.nut_thu_nho.click()
    assert not cua_so.isVisible()


def test_win_chrome_doi_hex_sang_colorref():
    from musicplayer.ui.win_chrome import _hex_sang_colorref

    # #112233 -> BGR = 0x332211
    assert _hex_sang_colorref("#112233") == 0x332211
