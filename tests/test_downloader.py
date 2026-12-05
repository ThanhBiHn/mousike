import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

from musicplayer.downloader import DownloadManager, TaiWorker  # noqa: E402
from musicplayer.library import Library, NewTrack  # noqa: E402
from musicplayer.paths import resolve_paths  # noqa: E402
from musicplayer.queue_store import QueueStore, TrangThai  # noqa: E402
from musicplayer.youtube_source import DownloadFailed, DownloadResult  # noqa: E402


class SourceGia:
    """Tai ngay lap tuc, khong mang. loi_theo_video quyet dinh bai nao hong."""

    def __init__(self, loi_theo_video=None):
        self.loi_theo_video = loi_theo_video or {}
        self.da_goi = []

    def download(self, video_id, music_dir, covers_dir, clients, progress_hooks=None):
        self.da_goi.append(video_id)
        loi = self.loi_theo_video.get(video_id)
        if loi is not None:
            raise loi
        return DownloadResult(
            video_id=video_id,
            title=f"Ten {video_id}",
            artist="Ca si",
            duration_sec=200,
            file_path=Path(music_dir) / "Ca si" / f"Ten {video_id} [{video_id}].m4a",
            cover_path=None,
        )


class Bo:
    """Gom paths, library, kho lai mot cho.

    Tra ve tuple roi bat moi test tu giai nen se sinh ra NameError tham lang o
    test nao quen giai nen ma van dung toi kho.
    """

    def __init__(self, paths, library, kho):
        self.paths = paths
        self.library = library
        self.kho = kho


@pytest.fixture
def bo(qapp, tmp_path):
    """Phu thuoc qapp: DownloadManager tao QThread va QTimer, can QApplication.

    Va phai dung() moi manager luc don dep - de luong chay tiep sau khi test
    ket thuc thi Qt sap cung ("QThread: Destroyed while thread is still
    running"), khong nem ngoai le nao de doc.
    """
    (tmp_path / "data").mkdir()
    paths = resolve_paths(tmp_path)
    library = Library(paths)
    kho = QueueStore(paths)
    b = Bo(paths, library, kho)
    b.managers = []
    yield b
    for m in b.managers:
        m.dung()
    # Rut het tin hieu con nam trong hang doi su kien TRUOC khi dong database.
    # Tin hieu xong cua worker la ket noi kieu hang doi, no co the con cho o
    # do va se no ra sau khi kho.dong() - luc do se nem
    # "Cannot operate on a closed database".
    qapp.processEvents()
    kho.dong()


def tao_manager(bo, source):
    m = DownloadManager(bo.library, bo.kho, lambda: source)
    bo.managers.append(m)
    return m


def chay_toi_khi_yen(m, qtbot, so_vong=6):
    """Goi dieu phoi nhieu lan de chuoi thu lai chay het."""
    for _ in range(so_vong):
        m.dieu_phoi()
        qtbot.wait(60)


def test_them_tra_True_khi_xep_duoc(bo):
    m = tao_manager(bo, SourceGia())
    assert m.them("v1", "Bai mot") is True


def test_khong_xep_bai_da_co_trong_thu_vien(bo):
    bo.library.add(
        NewTrack("v1", "Bai mot", "Ca si", 200, "Ca si/a.m4a", None, "search")
    )
    m = tao_manager(bo, SourceGia())
    assert m.them("v1", "Bai mot") is False
    assert bo.kho.tat_ca() == []


def test_khong_xep_trung_khi_dang_cho(bo):
    m = tao_manager(bo, SourceGia())
    m.them("v1", "Bai mot")
    assert m.them("v1", "Bai mot") is False


def test_dieu_phoi_chay_toi_da_hai_bai(bo):
    m = tao_manager(bo, SourceGia())
    for i in range(5):
        m.them(f"v{i}", f"Bai {i}")
    m.dieu_phoi()
    dang_tai = [x for x in bo.kho.tat_ca() if x.status == TrangThai.DANG_TAI]
    assert len(dang_tai) == DownloadManager.SO_SONG_SONG


def test_tai_xong_thi_them_vao_thu_vien(bo, qtbot):
    m = tao_manager(bo, SourceGia())
    m.them("v1", "Bai mot")
    m.dieu_phoi()
    qtbot.waitUntil(lambda: bo.library.exists("v1"), timeout=5000)
    assert bo.kho.tat_ca()[0].status == TrangThai.XONG


def test_loi_vo_phuong_thi_that_bai_ngay_khong_thu_lai(bo, qtbot):
    """Gioi han tuoi, chan quoc gia, DRM: thu nua cung vo ich."""
    nguon = SourceGia({"v1": DownloadFailed("v1", "drm", "co DRM")})
    m = tao_manager(bo, nguon)
    m.them("v1", "Bai mot")
    m.dieu_phoi()
    qtbot.waitUntil(
        lambda: bo.kho.tat_ca()[0].status == TrangThai.THAT_BAI, timeout=5000
    )
    assert bo.kho.tat_ca()[0].attempts == 0
    assert len(nguon.da_goi) == 1


def test_loi_thuong_thi_thu_lai_toi_ba_lan(bo, qtbot):
    nguon = SourceGia({"v1": DownloadFailed("v1", "unknown", "hong tam thoi")})
    m = tao_manager(bo, nguon)
    m.them("v1", "Bai mot")
    chay_toi_khi_yen(m, qtbot)
    qtbot.waitUntil(
        lambda: bo.kho.tat_ca()[0].status == TrangThai.THAT_BAI, timeout=5000
    )
    assert len(nguon.da_goi) == DownloadManager.SO_LAN_THU


def test_429_khong_tinh_la_mot_lan_thu(bo, qtbot):
    """429 khong phai loi cua bai hat ma la ca hang doi bi chan."""
    nguon = SourceGia({"v1": DownloadFailed("v1", "rate_limited", "429")})
    m = tao_manager(bo, nguon)
    m.them("v1", "Bai mot")
    m.dieu_phoi()
    qtbot.waitUntil(
        lambda: bo.kho.tat_ca()[0].status == TrangThai.CHO, timeout=5000
    )
    assert bo.kho.tat_ca()[0].attempts == 0


def test_429_thi_tam_dung_ca_hang_doi(bo, qtbot):
    nguon = SourceGia({"v1": DownloadFailed("v1", "rate_limited", "429")})
    m = tao_manager(bo, nguon)
    m.them("v1", "Bai mot")
    m.them("v2", "Bai hai")
    with qtbot.waitSignal(m.tam_dung, timeout=5000) as bat:
        m.dieu_phoi()
    assert bat.args[0] == DownloadManager.NGHI_KHI_429_GIAY
    assert m.dang_tam_dung() is True


def test_dang_tam_dung_thi_khong_giao_viec_moi(bo, qtbot):
    nguon = SourceGia({"v1": DownloadFailed("v1", "rate_limited", "429")})
    m = tao_manager(bo, nguon)
    m.them("v1", "Bai mot")
    m.them("v2", "Bai hai")
    m.dieu_phoi()
    qtbot.waitUntil(lambda: m.dang_tam_dung(), timeout=5000)
    da_goi_truoc = len(nguon.da_goi)
    m.dieu_phoi()
    qtbot.wait(100)
    assert len(nguon.da_goi) == da_goi_truoc


def test_thu_lai_dat_lai_va_chay_duoc_tiep(bo, qtbot):
    nguon = SourceGia({"v1": DownloadFailed("v1", "bot_check", "bi chan")})
    m = tao_manager(bo, nguon)
    muc_id = m.them_tra_id("v1", "Bai mot")
    chay_toi_khi_yen(m, qtbot)
    qtbot.waitUntil(
        lambda: bo.kho.tat_ca()[0].status == TrangThai.THAT_BAI, timeout=5000
    )

    nguon.loi_theo_video = {}
    m.thu_lai(muc_id)
    assert bo.kho.tat_ca()[0].attempts == 0
    m.dieu_phoi()
    qtbot.waitUntil(lambda: bo.library.exists("v1"), timeout=5000)


def test_bao_hang_doi_doi_khi_them(bo, qtbot):
    m = tao_manager(bo, SourceGia())
    with qtbot.waitSignal(m.hang_doi_doi, timeout=1000):
        m.them("v1", "Bai mot")


def test_worker_khong_cham_database_hay_widget():
    """Ket noi SQLite rang vao luong tao ra no; cham widget tu luong khac lam
    Qt sap. Doc bang cu phap chu khong quet chu: quet chu se khop ca chu nam
    trong docstring giai thich chinh quy tac do."""
    import ast
    import inspect
    import textwrap

    cay = ast.parse(textwrap.dedent(inspect.getsource(TaiWorker)))
    ten = {n.id for n in ast.walk(cay) if isinstance(n, ast.Name)}
    ten |= {n.attr for n in ast.walk(cay) if isinstance(n, ast.Attribute)}
    for cam in ("Library", "library", "QueueStore", "queue_store", "NewTrack"):
        assert cam not in ten, f"TaiWorker dang cham {cam}"


def test_them_nhieu_bo_qua_bai_da_co_va_bai_trung(bo):
    bo.library.add(
        NewTrack("da_co", "Bai cu", "Ca si", 200, "Ca si/a.m4a", None, "search")
    )
    m = tao_manager(bo, SourceGia())
    da_xep, bo_qua = m.them_nhieu(
        [("moi1", "Bai 1"), ("da_co", "Bai cu"), ("moi1", "Bai 1 lap"), ("moi2", "Bai 2")]
    )
    assert (da_xep, bo_qua) == (2, 2)
    assert sorted(muc.video_id for muc in bo.kho.tat_ca()) == ["moi1", "moi2"]


def test_them_nhieu_phat_tin_hieu_mot_lan(bo):
    m = tao_manager(bo, SourceGia())
    so_lan = []
    m.hang_doi_doi.connect(lambda: so_lan.append(1))
    m.them_nhieu([("a1", "A"), ("a2", "B"), ("a3", "C")])
    assert len(so_lan) == 1


def test_them_nhieu_danh_sach_rong(bo):
    m = tao_manager(bo, SourceGia())
    assert m.them_nhieu([]) == (0, 0)


def test_bat_dau_don_thu_muc_tmp_mo_coi(bo):
    file_rac = bo.paths.music_dir / ".tmp" / "vidCu" / "vidCu.part"
    file_rac.parent.mkdir(parents=True)
    file_rac.write_bytes(b"rac")

    m = tao_manager(bo, SourceGia())
    m.bat_dau()

    assert not (bo.paths.music_dir / ".tmp").exists()


def test_dieu_phoi_hang_doi_rong_khong_phat_hang_doi_doi(bo):
    m = tao_manager(bo, SourceGia())
    so_lan = []
    m.hang_doi_doi.connect(lambda: so_lan.append(1))
    m.dieu_phoi()
    assert so_lan == []


def test_worker_loc_trung_va_tiet_che_tien_trinh(qapp, tmp_path, monkeypatch):
    gio = [10.0]
    monkeypatch.setattr("musicplayer.downloader.time.monotonic", lambda: gio[0])

    class SourceTienTrinh:
        def download(self, video_id, music_dir, covers_dir, clients, progress_hooks=None):
            hook = (progress_hooks or [])[0]
            hook({"status": "downloading", "downloaded_bytes": 0, "total_bytes": 100})
            gio[0] = 10.2
            for _ in range(50):
                hook({"status": "downloading", "downloaded_bytes": 50, "total_bytes": 100})
            gio[0] = 10.25
            for pt in range(51, 100):
                hook({"status": "downloading", "downloaded_bytes": pt, "total_bytes": 100})
            hook({"status": "downloading", "downloaded_bytes": 100, "total_bytes": 100})
            return DownloadResult(
                video_id=video_id,
                title=f"Ten {video_id}",
                artist="Ca si",
                duration_sec=200,
                file_path=Path(music_dir) / "Ca si" / f"Ten {video_id} [{video_id}].m4a",
                cover_path=None,
            )

    worker = TaiWorker(SourceTienTrinh(), tmp_path, tmp_path, ["tv"])
    da_phat = []
    worker.tien_trinh.connect(lambda muc_id, pt: da_phat.append((muc_id, pt)))
    worker.tai(7, "v7")

    assert da_phat == [(7, 0), (7, 50), (7, 100)]
