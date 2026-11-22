import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PySide6.QtCore import QObject, Qt, Signal  # noqa: E402
from PySide6.QtGui import QKeyEvent  # noqa: E402

from musicplayer.downloader import DownloadManager  # noqa: E402
from musicplayer.library import Library, NewTrack  # noqa: E402
from musicplayer.paths import resolve_paths  # noqa: E402
from musicplayer.playback import Playback  # noqa: E402
from musicplayer.queue import Queue  # noqa: E402
from musicplayer.queue_store import QueueStore, TrangThai  # noqa: E402
from musicplayer.ui.download_panel import DownloadPanel  # noqa: E402
from musicplayer.ui.main_window import MainWindow  # noqa: E402


class _PlayerGia(QObject):
    state_changed = Signal(str)
    position_changed = Signal("qlonglong")
    duration_changed = Signal("qlonglong")
    track_finished = Signal()
    error_occurred = Signal(str)

    def __init__(self):
        super().__init__()
        self.state = "stopped"
        self.volume = 70
        self.position_ms = 0
        self.duration_ms = 200_000
        self.da_seek: list[int] = []

    def play(self, path):
        self.state = "playing"
        self.position_ms = 0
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
        self.da_seek.append(int(ms))
        self.position_changed.emit(int(ms))

    def set_volume(self, v):
        self.volume = int(v)


def _tao_thu_vien_mau(tmp_path):
    (tmp_path / "data").mkdir(exist_ok=True)
    paths = resolve_paths(tmp_path)
    paths.music_dir.mkdir(parents=True, exist_ok=True)
    lib = Library(paths)
    mau = [
        ("vid00000001", "Zebra Song", "Binh", 180),
        ("vid00000002", "Anh Nang", "An", 300),
        ("vid00000003", "Mua Thu", "Cuong", 240),
    ]
    for vid, ten, ns, tl in mau:
        tep = paths.music_dir / f"{vid}.m4a"
        tep.write_bytes(b"fake")
        lib.add(
            NewTrack(
                video_id=vid,
                title=ten,
                artist=ns,
                duration_sec=tl,
                file_path=f"{vid}.m4a",
                cover_path=None,
                source="search",
            )
        )
    return paths, lib


# --- Library: Yeu thich & Sua thong tin -------------------------------------


def test_library_yeu_thich_va_sua_thong_tin(tmp_path):
    _, lib = _tao_thu_vien_mau(tmp_path)
    tracks = lib.all_tracks()
    t0 = tracks[0]

    assert t0.is_favorite is False
    lib.dat_yeu_thich(t0.id, True)
    assert lib.track_by_id(t0.id).is_favorite is True
    assert [t.id for t in lib.favorite_tracks()] == [t0.id]

    lib.dat_yeu_thich(t0.id, False)
    assert lib.favorite_tracks() == []

    moi = lib.cap_nhat_thong_tin(t0.id, "  Nơi Này Có Anh  ", "  Sơn Tùng  ")
    assert moi is not None
    assert moi.title == "Nơi Này Có Anh"
    assert moi.artist == "Sơn Tùng"
    # Tim khong dau phai khop ten/nghe si moi.
    assert [t.id for t in lib.search("noi nay")] == [t0.id]
    assert [t.id for t in lib.search("son tung")] == [t0.id]

    with pytest.raises(ValueError):
        lib.cap_nhat_thong_tin(t0.id, "   ", "Ca si")


# --- Queue & Playback: Phat tiep theo, Them cuoi, Tua/Am luong tuong doi ----


def test_queue_chen_ke_tiep_va_them_vao_cuoi(tmp_path):
    _, lib = _tao_thu_vien_mau(tmp_path)
    tracks = lib.all_tracks()
    t0, t1, t2 = tracks[0], tracks[1], tracks[2]

    q = Queue([t0, t1, t2])
    assert q.current.id == t0.id

    # Chen t2 ngay sau t0 -> thu tu moi la [t0, t2, t1].
    assert q.chen_ke_tiep([t2]) == 1
    assert q.current.id == t0.id
    assert q.next().id == t2.id
    assert q.next().id == t1.id

    # Quay lai t0 roi dua t2 xuong cuoi -> thu tu [t0, t1, t2].
    q.jump_to(0)
    assert q.them_vao_cuoi([t2]) == 1
    assert q.next().id == t1.id
    assert q.next().id == t2.id


def test_playback_tua_va_am_luong_tuong_doi(tmp_path):
    _, lib = _tao_thu_vien_mau(tmp_path)
    tracks = lib.all_tracks()
    player = _PlayerGia()
    pb = Playback(lib, player, Queue(tracks))
    pb.play_tracks(tracks, 0)

    pb.seek(10_000)
    pb.tua_tuong_doi(5_000)
    assert player.position_ms == 15_000

    pb.tua_tuong_doi(-20_000)
    assert player.position_ms == 0

    pb.set_volume(97)
    assert pb.doi_am_luong_tuong_doi(5) == 100
    assert pb.doi_am_luong_tuong_doi(-10) == 90


# --- QueueStore & DownloadManager & DownloadPanel: Thao tac hang loat -------


def test_hang_doi_tai_thu_lai_tat_ca_loi_va_don_da_xong(tmp_path, qapp):
    paths, lib = _tao_thu_vien_mau(tmp_path)
    kho = QueueStore(paths)
    id1 = kho.them("v100", "Bai loi 1")
    id2 = kho.them("v101", "Bai loi 2")
    id3 = kho.them("v102", "Bai xong")
    kho.danh_dau_that_bai(id1, "err", "chi tiet")
    kho.danh_dau_that_bai(id2, "err", "chi tiet")
    kho.danh_dau_xong(id3)

    bang = DownloadPanel()
    bang.dat_muc(kho.tat_ca())
    assert bang.nut_thu_lai_tat_ca.isEnabled() is True
    assert bang.nut_xoa_da_xong.isEnabled() is True

    mgr = DownloadManager(lib, kho, lambda: None)
    assert mgr.thu_lai_tat_ca_loi() == 2
    assert mgr.xoa_da_xong() == 1

    con_lai = kho.tat_ca()
    assert len(con_lai) == 2
    assert all(m.status == TrangThai.CHO for m in con_lai)

    bang.dat_muc(con_lai)
    assert bang.nut_thu_lai_tat_ca.isEnabled() is False
    assert bang.nut_xoa_da_xong.isEnabled() is False
    kho.dong()


# --- MainWindow: Loc yeu thich, Sap xep, Sua bai, Menu, Phim tat ------------


def test_main_window_sap_xep_va_loc_yeu_thich(qtbot, tmp_path):
    _, lib = _tao_thu_vien_mau(tmp_path)
    player = _PlayerGia()
    pb = Playback(lib, player, Queue(lib.all_tracks()))
    win = MainWindow(lib, pb)
    qtbot.addWidget(win)

    # Sap xep theo Ten A-Z
    idx_ten = win.hop_sap_xep.findData("ten")
    win.hop_sap_xep.setCurrentIndex(idx_ten)
    ten_hien = [
        win.danh_sach.track_tai(i).title for i in range(win.danh_sach.model().rowCount())
    ]
    assert ten_hien == ["Anh Nang", "Mua Thu", "Zebra Song"]

    # Sap xep theo Thoi luong giam dan
    idx_tl = win.hop_sap_xep.findData("thoi_luong")
    win.hop_sap_xep.setCurrentIndex(idx_tl)
    tl_hien = [
        win.danh_sach.track_tai(i).duration_sec
        for i in range(win.danh_sach.model().rowCount())
    ]
    assert tl_hien == [300, 240, 180]

    # Loc Yeu thich khi chua co bai nao -> hien trang thai rong
    win.nut_loc_yeu_thich.setChecked(True)
    assert win.danh_sach.model().rowCount() == 0
    assert "yêu thích" in win.rong_thu_vien.nhan_tieu_de.text().lower()

    # Danh dau 1 bai yeu thich -> hien dung 1 bai
    bai_dau = lib.all_tracks()[0]
    win._on_doi_yeu_thich([bai_dau.id], True)
    assert win.danh_sach.model().rowCount() == 1
    assert win.danh_sach.track_tai(0).id == bai_dau.id


def test_main_window_sua_bai_cap_nhat_ca_thanh_duoi_va_sidebar(qtbot, tmp_path):
    _, lib = _tao_thu_vien_mau(tmp_path)
    tracks = lib.all_tracks()
    player = _PlayerGia()
    pb = Playback(lib, player, Queue(tracks))
    win = MainWindow(lib, pb)
    qtbot.addWidget(win)

    pb.play_tracks(tracks, 0)
    assert win.sua_thong_tin_bai(tracks[0].id, "Ten Moi Dep", "Nghe Si Moi") is True
    assert "Ten Moi Dep" in win.thanh_duoi.nhan_ten.text()
    assert "Nghe Si Moi" in win.thanh_duoi.nhan_nghe_si.text()
    assert "Ten Moi Dep" in win.sidebar.ten_the.text()


def test_main_window_phim_tat_va_khong_chan_khi_go_chu(qtbot, tmp_path):
    _, lib = _tao_thu_vien_mau(tmp_path)
    tracks = lib.all_tracks()
    player = _PlayerGia()
    pb = Playback(lib, player, Queue(tracks))
    win = MainWindow(lib, pb)
    qtbot.addWidget(win)
    win.show()

    # Space bat phat
    assert win.xu_ly_phim_tat(Qt.Key.Key_Space, Qt.KeyboardModifier.NoModifier) is True
    assert player.state == "playing"

    # Dang go chu: Space & M KHONG bi chan
    assert (
        win.xu_ly_phim_tat(
            Qt.Key.Key_Space, Qt.KeyboardModifier.NoModifier, dang_go_chu=True
        )
        is False
    )
    assert (
        win.xu_ly_phim_tat(
            Qt.Key.Key_M, Qt.KeyboardModifier.NoModifier, dang_go_chu=True
        )
        is False
    )
    assert player.state == "playing"

    # Right tua +5s, Shift+Right tua +15s
    pb.seek(10_000)
    assert win.xu_ly_phim_tat(Qt.Key.Key_Right, Qt.KeyboardModifier.NoModifier) is True
    assert player.position_ms == 15_000
    assert win.xu_ly_phim_tat(Qt.Key.Key_Right, Qt.KeyboardModifier.ShiftModifier) is True
    assert player.position_ms == 30_000

    # Ctrl+Up tang am luong +5
    pb.set_volume(60)
    assert win.xu_ly_phim_tat(Qt.Key.Key_Up, Qt.KeyboardModifier.ControlModifier) is True
    assert pb.volume == 65
    assert win.thanh_duoi.thanh_am_luong.value() == 65

    # M tat tieng
    assert win.xu_ly_phim_tat(Qt.Key.Key_M, Qt.KeyboardModifier.NoModifier) is True
    assert win.thanh_duoi.thanh_am_luong.value() == 0

    # Ctrl+N mo trang tim nhac, Ctrl+F quay ve thu vien
    assert win.xu_ly_phim_tat(Qt.Key.Key_N, Qt.KeyboardModifier.ControlModifier) is True
    assert win.muc_hien_tai == "tim"
    assert win.xu_ly_phim_tat(Qt.Key.Key_F, Qt.KeyboardModifier.ControlModifier) is True
    assert win.muc_hien_tai == "tat_ca"

    # Escape xoa chu loc
    win.o_tim.setText("Mua")
    assert (
        win.xu_ly_phim_tat(
            Qt.Key.Key_Escape, Qt.KeyboardModifier.NoModifier, dang_go_chu=True
        )
        is True
    )
    assert win.o_tim.text() == ""


def test_track_list_menu_day_du_va_phim_enter_phat_bai(qtbot, tmp_path):
    _, lib = _tao_thu_vien_mau(tmp_path)
    player = _PlayerGia()
    pb = Playback(lib, player, Queue(lib.all_tracks()))
    win = MainWindow(lib, pb)
    qtbot.addWidget(win)

    m = win.danh_sach.model()
    idx = m.index(1, 0)
    win.danh_sach.setCurrentIndex(idx)
    win.danh_sach.selectionModel().select(
        idx, win.danh_sach.selectionModel().SelectionFlag.Select
    )

    menu = win.danh_sach.tao_menu()
    nhan = [a.text() for a in menu.actions() if not a.isSeparator()]
    assert "Phát tiếp theo" in nhan
    assert "Thêm vào cuối hàng đợi" in nhan
    assert "Thêm vào Yêu thích" in nhan
    assert "Sửa thông tin..." in nhan
    assert "Mở thư mục chứa file" in nhan
    assert any("Xoá" in x for x in nhan)

    with qtbot.waitSignal(win.danh_sach.yeu_cau_phat, timeout=1000) as bat:
        win.danh_sach.keyPressEvent(
            QKeyEvent(
                QKeyEvent.Type.KeyPress,
                Qt.Key.Key_Return,
                Qt.KeyboardModifier.NoModifier,
            )
        )
    assert bat.args == [1]
