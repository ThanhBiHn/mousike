"""Bo test cho Dot 2 + Dot 3: da nguon tai, nhap cuc bo, dieu khien hang tai,
Up Next, loi bai hat .lrc, Smart Playlists, thong ke, xuat M3U, toc do & mau dong.
"""

import os
import threading
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PySide6.QtCore import QObject, Qt, Signal  # noqa: E402
from PySide6.QtGui import QColor, QImage, QPixmap  # noqa: E402

from musicplayer.downloader import DownloadManager  # noqa: E402
from musicplayer.library import Library, NewTrack  # noqa: E402
from musicplayer.local_import import (  # noqa: E402
    doc_metadata_file,
    nhap_nhac_cuc_bo,
    thu_thap_file_nhac,
)
from musicplayer.lyrics import (  # noqa: E402
    doc_lrc_cuc_bo,
    dong_hien_tai,
    luu_lrc_cuc_bo,
    phan_tich_lrc,
)
from musicplayer.paths import resolve_paths  # noqa: E402
from musicplayer.playback import Playback  # noqa: E402
from musicplayer.queue import Queue  # noqa: E402
from musicplayer.queue_store import QueueStore, TrangThai  # noqa: E402
from musicplayer.ui.covers import BoNhoDemAnhBia, mau_chu_dao  # noqa: E402
from musicplayer.ui.download_panel import DownloadPanel  # noqa: E402
from musicplayer.ui.lyrics_panel import BangLoiBaiHat  # noqa: E402
from musicplayer.ui.main_window import MainWindow  # noqa: E402
from musicplayer.ui.player_bar import PlayerBar  # noqa: E402
from musicplayer.ui.search_page import SearchPage  # noqa: E402
from musicplayer.ui.stats_dialog import HopThongKe  # noqa: E402
from musicplayer.ui.up_next_panel import BangHangDoiPhat  # noqa: E402
from musicplayer.url_parse import (  # noqa: E402
    ma_video_nguon_ngoai,
    url_nguon_ngoai_tu_text,
)
from musicplayer.youtube_source import (  # noqa: E402
    DownloadResult,
    YouTubeSource,
    build_ydl_opts,
)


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
        self.da_seek: list[int] = []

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
        self.da_seek.append(int(ms))
        self.position_changed.emit(int(ms))

    def set_volume(self, v):
        self.volume = int(v)

    def set_playback_rate(self, rate: float):
        self.rate = float(rate)


def _tao_lib(tmp_path):
    (tmp_path / "data").mkdir(parents=True, exist_ok=True)
    paths = resolve_paths(tmp_path)
    paths.music_dir.mkdir(parents=True, exist_ok=True)
    return paths, Library(paths)


def _them_bai(lib: Library, vid: str, title: str, artist: str, dur: int = 200):
    tep = lib.paths.music_dir / f"{vid}.m4a"
    tep.write_bytes(b"nhac-gia")
    tid = lib.add(
        NewTrack(
            video_id=vid,
            title=title,
            artist=artist,
            duration_sec=dur,
            file_path=f"{vid}.m4a",
            cover_path=None,
            source="search",
        )
    )
    return lib.track_by_id(tid)


# --- 1. Da nguon ngoai YouTube ----------------------------------------------


@pytest.mark.parametrize(
    "text,mong_doi",
    [
        ("https://soundcloud.com/artist/track-name", "https://soundcloud.com/artist/track-name"),
        ("nghe thu https://www.tiktok.com/@user/video/7123456789.", "https://www.tiktok.com/@user/video/7123456789"),
        ("https://artist.bandcamp.com/track/demo-song", "https://artist.bandcamp.com/track/demo-song"),
        ("https://www.bilibili.com/video/BV1xx411c7mD", "https://www.bilibili.com/video/BV1xx411c7mD"),
        ("https://www.youtube.com/watch?v=FN7ALfpGxiI", None),
        ("https://soundcloud.com/", None),
        ("tim bai son tung", None),
    ],
)
def test_boc_url_nguon_ngoai(text, mong_doi):
    assert url_nguon_ngoai_tu_text(text) == mong_doi


def test_ma_video_nguon_ngoai_on_dinh_va_khong_trung():
    a = ma_video_nguon_ngoai("https://soundcloud.com/a/b")
    b = ma_video_nguon_ngoai("https://soundcloud.com/a/b")
    c = ma_video_nguon_ngoai("https://soundcloud.com/a/c")
    assert a == b
    assert a != c
    assert a.startswith("ext_")


def test_build_ydl_opts_bo_extractor_args_khi_client_rong(tmp_path):
    opts = build_ydl_opts("", tmp_path / "o.%(ext)s", tmp_path)
    assert "extractor_args" not in opts


def test_youtube_source_tai_url_nguon_ngoai(tmp_path, monkeypatch):
    import yt_dlp

    music_dir = tmp_path / "music"
    covers_dir = tmp_path / "covers"
    music_dir.mkdir()
    covers_dir.mkdir()

    url = "https://soundcloud.com/nghe-si/bai-hay"
    ma = ma_video_nguon_ngoai(url)

    class YdlGia:
        def __init__(self, opts):
            self.opts = opts

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def extract_info(self, target_url, download=True):
            assert target_url == url
            assert "extractor_args" not in self.opts
            out = Path(self.opts["outtmpl"].replace("%(ext)s", "m4a"))
            out.write_bytes(b"audio")
            return {"title": "Nghe si - Bai hay", "uploader": "Nghe si", "duration": 180}

    monkeypatch.setattr(yt_dlp, "YoutubeDL", YdlGia)
    src = YouTubeSource.__new__(YouTubeSource)
    src.ffmpeg_dir = tmp_path
    src.js_runtimes = None
    src.deno_path = None

    kq = src.download(url, music_dir, covers_dir, ["default", "tv"])
    assert kq.video_id == ma
    assert kq.file_path.exists()
    assert f"[{ma}]" in kq.file_path.name


def test_search_page_dan_link_soundcloud_xep_thang(qtbot, tmp_path):
    _, lib = _tao_lib(tmp_path)
    da_xep = []
    trang = SearchPage(
        lib,
        tao_source=lambda: None,
        xep_hang=lambda vid, ten: da_xep.append((vid, ten)) or True,
    )
    qtbot.addWidget(trang)
    url = "https://soundcloud.com/a/b"
    trang.o_tim.setText(url)
    with qtbot.waitSignal(trang.da_xep_hang, timeout=1000):
        trang.nut_tim.click()
    assert da_xep == [(url, url)]
    trang.close()


# --- 2. Nhap nhac cuc bo & keo tha ------------------------------------------


def test_local_import_khong_dinh_Qt():
    import ast
    import inspect
    import musicplayer.local_import as m

    cay = ast.parse(inspect.getsource(m))
    nhap = {
        a.name.split(".")[0]
        for n in ast.walk(cay)
        if isinstance(n, ast.Import)
        for a in n.names
    } | {
        n.module.split(".")[0]
        for n in ast.walk(cay)
        if isinstance(n, ast.ImportFrom) and n.module
    }
    assert "PySide6" not in nhap


def test_nhap_nhac_cuc_bo_thu_thap_va_chong_trung(tmp_path):
    _, lib = _tao_lib(tmp_path / "app")
    nguon = tmp_path / "nhac_ngoai" / "Ca si Test"
    nguon.mkdir(parents=True)
    f1 = nguon / "Bai A.mp3"
    f1.write_bytes(b"mp3-content-1")
    f2 = nguon / "sub" / "Bai B.flac"
    f2.parent.mkdir()
    f2.write_bytes(b"flac-content-2")
    (nguon / "ghi_chu.txt").write_text("bo qua", encoding="utf-8")

    gom = thu_thap_file_nhac([nguon, f1])
    assert len(gom) == 2

    title, artist, dur, _, _ = doc_metadata_file(f1)
    assert title == "Bai A"
    assert artist == "Ca si Test"
    assert dur == 0

    da_nhap, bo_qua = nhap_nhac_cuc_bo(lib, [nguon])
    assert (da_nhap, bo_qua) == (2, 0)
    assert len(lib.all_tracks()) == 2
    assert all(t.source == "local" for t in lib.all_tracks())

    # Nhap lai cung thu muc -> bo qua trung lap.
    da_nhap2, bo_qua2 = nhap_nhac_cuc_bo(lib, [nguon])
    assert (da_nhap2, bo_qua2) == (0, 2)


# --- 3. Tam dung / Tiep tuc & Huy bai dang tai ------------------------------


def test_download_manager_tam_dung_thu_cong_va_huy_bai_dang_tai(qapp, tmp_path):
    paths, lib = _tao_lib(tmp_path)
    kho = QueueStore(paths)

    dang_chay = threading.Event()
    cho_tiep = threading.Event()

    class SourceCham:
        def __init__(self):
            self.da_goi = []

        def download(self, video_id, music_dir, covers_dir, clients, progress_hooks=None):
            self.da_goi.append(video_id)
            dang_chay.set()
            cho_tiep.wait(timeout=2.0)
            if progress_hooks:
                progress_hooks[0](
                    {"status": "downloading", "downloaded_bytes": 50, "total_bytes": 100}
                )
            return DownloadResult(
                video_id=video_id,
                title=f"Ten {video_id}",
                artist="Ca si",
                duration_sec=120,
                file_path=Path(music_dir) / f"{video_id}.m4a",
                cover_path=None,
            )

    src = SourceCham()
    mgr = DownloadManager(lib, kho, lambda: src)
    try:
        # Tam dung thu cong -> khong bat dau tai.
        assert mgr.doi_tam_dung() is True
        mgr.them("v1", "Bai 1")
        mgr.dieu_phoi()
        assert src.da_goi == []

        # Tiep tuc -> bat dau tai v1, roi huy ngay trong luc dang chay.
        assert mgr.doi_tam_dung() is False
        muc_id = kho.tat_ca()[0].id
        mgr.dieu_phoi()
        assert dang_chay.wait(timeout=2.0)

        mgr.xoa(muc_id)
        cho_tiep.set()
        qapp.processEvents()
        time.sleep(0.05)
        qapp.processEvents()

        assert kho.tat_ca() == []
        assert not lib.exists("v1")
    finally:
        cho_tiep.set()
        mgr.dung()
        qapp.processEvents()
        kho.dong()


def test_download_panel_nut_tam_dung(qtbot):
    p = DownloadPanel()
    qtbot.addWidget(p)
    assert "Tạm dừng" in p.nut_tam_dung.text()
    p.dat_tam_dung(True)
    assert "Tiếp tục" in p.nut_tam_dung.text()
    with qtbot.waitSignal(p.yeu_cau_doi_tam_dung, timeout=1000):
        p.nut_tam_dung.click()


# --- 4. Up Next Queue, Toc do phat & BangHangDoiPhat ------------------------


def test_queue_di_chuyen_go_va_nhay_vi_tri(tmp_path):
    _, lib = _tao_lib(tmp_path)
    t1 = _them_bai(lib, "vid00000001", "Mot", "A")
    t2 = _them_bai(lib, "vid00000002", "Hai", "A")
    t3 = _them_bai(lib, "vid00000003", "Ba", "A")

    q = Queue([t1, t2, t3])
    assert [t.title for _, t in q.danh_sach_hang_doi()] == ["Mot", "Hai", "Ba"]
    assert q.vi_tri_hien_tai() == 0

    # Di chuyen Bai 3 len vi tri 1.
    assert q.di_chuyen_trong_hang(2, 1) is True
    assert [t.title for _, t in q.danh_sach_hang_doi()] == ["Mot", "Ba", "Hai"]
    assert q.current.id == t1.id

    # Khong cho go bai dang phat o vi tri 0; cho go vi tri 2.
    assert q.go_khoi_hang(0) is False
    assert q.go_khoi_hang(2) is True
    assert [t.title for _, t in q.danh_sach_hang_doi()] == ["Mot", "Ba"]

    # Nhay toi vi tri 1.
    assert q.nhay_toi_vi_tri_hang(1).id == t3.id


def test_playback_toc_do_va_bang_hang_doi(qtbot, tmp_path):
    _, lib = _tao_lib(tmp_path)
    t1 = _them_bai(lib, "vid00000001", "Mot", "A")
    t2 = _them_bai(lib, "vid00000002", "Hai", "B")
    player = _PlayerGia()
    pb = Playback(lib, player, Queue([t1, t2]))

    assert pb.set_playback_rate(1.5) == 1.5
    assert player.rate == 1.5
    pb.play_tracks([t1, t2], 0)
    assert player.rate == 1.5

    bang = BangHangDoiPhat()
    qtbot.addWidget(bang)
    bang.dat_hang_doi(pb.queue.danh_sach_hang_doi(), pb.queue.vi_tri_hien_tai())
    assert bang.danh_sach.count() == 2
    assert "▶" in bang.danh_sach.item(0).text()

    with qtbot.waitSignal(bang.yeu_cau_nhay, timeout=1000) as bat:
        bang.danh_sach.itemDoubleClicked.emit(bang.danh_sach.item(1))
    assert bat.args == [1]


# --- 5. Loi bai hat .lrc ----------------------------------------------------


def test_lyrics_phan_tich_va_tim_dong():
    lrc = "[ti:Demo]\n[00:05.50]Dong mot\n[00:10.00][00:20.00]Dong lap\n"
    ds = phan_tich_lrc(lrc)
    assert [(d.thoi_gian_ms, d.noi_dung) for d in ds] == [
        (5500, "Dong mot"),
        (10000, "Dong lap"),
        (20000, "Dong lap"),
    ]
    assert dong_hien_tai(ds, 1000) == -1
    assert dong_hien_tai(ds, 5500) == 0
    assert dong_hien_tai(ds, 15000) == 1
    assert dong_hien_tai(ds, 25000) == 2


def test_bang_loi_doc_cuc_bo_va_bam_tua(qtbot, tmp_path):
    _, lib = _tao_lib(tmp_path)
    t1 = _them_bai(lib, "vid00000001", "Mot", "A")
    nhac = lib.paths.music_dir / t1.file_path
    luu_lrc_cuc_bo(nhac, "[00:02.00]Cau dau\n[00:08.00]Cau hai\n")
    assert doc_lrc_cuc_bo(nhac) is not None

    bang = BangLoiBaiHat()
    qtbot.addWidget(bang)
    bang.dat_bai(t1, nhac, tu_dong_tai_mang=False)
    assert bang.danh_sach.count() == 2

    bang.cap_nhat_vi_tri(8500)
    assert bang._chi_so_dang_hat == 1
    assert bang.danh_sach.item(1).font().bold() is True

    with qtbot.waitSignal(bang.yeu_cau_tua, timeout=1000) as bat:
        bang.danh_sach.itemClicked.emit(bang.danh_sach.item(0))
    assert bat.args == [2000]


# --- 6. Smart Playlists, Thong ke & Xuat M3U --------------------------------


def test_library_smart_playlists_thong_ke_va_xuat(qtbot, tmp_path):
    _, lib = _tao_lib(tmp_path)
    t1 = _them_bai(lib, "vid00000001", "Mot", "A", dur=180)
    t2 = _them_bai(lib, "vid00000002", "Hai", "B", dur=240)
    t3 = _them_bai(lib, "vid00000003", "Ba", "A", dur=120)

    lib.mark_played(t1.id)
    lib.mark_played(t1.id)
    lib.mark_played(t2.id)
    lib.dat_yeu_thich(t1.id, True)

    nghe_nhieu = lib.smart_nghe_nhieu_nhat()
    assert [t.id for t in nghe_nhieu] == [t1.id, t2.id]
    assert nghe_nhieu[0].play_count == 2

    assert [t.id for t in lib.smart_chua_nghe()] == [t3.id]
    assert len(lib.smart_moi_them(30)) == 3

    tk = lib.thong_ke_thu_vien()
    assert tk["tong_bai"] == 3
    assert tk["tong_thoi_luong_giay"] == 540
    assert tk["tong_luot_phat"] == 3
    assert tk["so_yeu_thich"] == 1

    hop = HopThongKe(tk)
    qtbot.addWidget(hop)
    assert "Mot" in hop.nhan_top_bai.text()

    tep_m3u = tmp_path / "xuat.m3u"
    assert lib.xuat_playlist_m3u([t1, t2], tep_m3u) == 2
    noi_dung = tep_m3u.read_text(encoding="utf-8")
    assert "#EXTM3U" in noi_dung
    assert "A - Mot" in noi_dung

    thu_muc_usb = tmp_path / "usb"
    so, m3u_usb = lib.xuat_playlist_ra_thu_muc([t1, t2], thu_muc_usb)
    assert so == 2
    assert m3u_usb.exists()
    assert (thu_muc_usb / "01 - vid00000001.m4a").exists()


# --- 7. Mau chu dao, PlayerBar & MainWindow tich hop ------------------------


def test_mau_chu_dao_va_player_bar(qtbot, tmp_path):
    img = QImage(32, 32, QImage.Format.Format_ARGB32)
    img.fill(QColor(220, 60, 80))
    pm = QPixmap.fromImage(img)
    mau = mau_chu_dao(pm)
    assert mau is not None
    assert mau.red() > mau.blue()

    _, lib = _tao_lib(tmp_path)
    bia = lib.paths.covers_dir / "c1.png"
    img.save(str(bia))
    t = _them_bai(lib, "vid00000001", "Mot", "A")
    lib._conn.execute("UPDATE tracks SET cover_path = ? WHERE id = ?", ("c1.png", t.id))
    lib._conn.commit()
    t = lib.track_by_id(t.id)

    bar = PlayerBar(BoNhoDemAnhBia(lib.paths.covers_dir))
    qtbot.addWidget(bar)
    bar.dat_bai(t)
    bar.dat_mau_nhan(mau)
    assert bar._mau_nhan_dong is not None


def test_player_bar_nut_moi_va_main_window_ngan_phu_smart_playlist(qtbot, tmp_path):
    _, lib = _tao_lib(tmp_path)
    t1 = _them_bai(lib, "vid00000001", "Mot", "A")
    _them_bai(lib, "vid00000002", "Hai", "B")
    lib.mark_played(t1.id)

    pb = Playback(lib, _PlayerGia(), Queue(lib.all_tracks()))
    win = MainWindow(lib, pb)
    qtbot.addWidget(win)

    # Xoay toc do tren PlayerBar -> cap nhat Playback.
    with qtbot.waitSignal(win.thanh_duoi.yeu_cau_toc_do, timeout=1000) as bat:
        win.thanh_duoi.nut_toc_do.click()
    assert bat.args == [1.25]
    assert pb.playback_rate == 1.25

    # Mo / dong ngan keo Up Next & Loi qua phim tat / ham chuyen_ngan_phu.
    assert not win.khung_phu.isVisible()
    assert win.xu_ly_phim_tat(Qt.Key.Key_U, Qt.KeyboardModifier.ControlModifier) is True
    assert win.khung_phu.isVisibleTo(win)
    assert win.khung_phu.currentWidget() is win.bang_hang_doi
    assert win.thanh_duoi.nut_hang_doi.isChecked() is True

    win.chuyen_ngan_phu("loi")
    assert win.khung_phu.currentWidget() is win.bang_loi
    assert win.thanh_duoi.nut_loi.isChecked() is True

    win.chuyen_ngan_phu("loi")
    assert not win.khung_phu.isVisibleTo(win)

    # Smart playlist
    win.chon_smart_playlist("nghe_nhieu")
    assert win.danh_sach.model().rowCount() == 1
    assert win.danh_sach.track_tai(0).id == t1.id

    # Nhap file cuc bo qua MainWindow
    file_ngoai = tmp_path / "bai_ngoai.mp3"
    file_ngoai.write_bytes(b"mp3-content")
    assert win.nhap_file_tu_duong_dan([file_ngoai]) == (1, 0)
    assert len(lib.all_tracks()) == 3
