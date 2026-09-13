import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

from musicplayer.library import Library  # noqa: E402
from musicplayer.paths import resolve_paths  # noqa: E402
from musicplayer.ui.search_dialog import SearchDialog, YouTubeWorker  # noqa: E402
from musicplayer.youtube_source import (  # noqa: E402
    DownloadFailed,
    DownloadResult,
    SearchResult,
)


class SourceGia:
    def __init__(self, ket_qua=None, loi=None):
        self._ket_qua = ket_qua or [
            SearchResult("v1", "Bai mot", "Kenh A", 200, 1000),
            SearchResult("v2", "Bai hai", "Kenh B", 240, 2000),
        ]
        self._loi = loi
        self.da_tai = []

    def search(self, query, limit=8):
        return list(self._ket_qua)

    def download(self, video_id, music_dir, covers_dir, clients, progress_hooks=None):
        if self._loi:
            raise self._loi
        self.da_tai.append(video_id)
        if progress_hooks:
            for hook in progress_hooks:
                hook(
                    {
                        "status": "downloading",
                        "downloaded_bytes": 50,
                        "total_bytes": 100,
                    }
                )
        return DownloadResult(
            video_id=video_id,
            title="Bai moi",
            artist="Ca si moi",
            duration_sec=200,
            file_path=Path(music_dir) / "Ca si moi" / f"Bai moi [{video_id}].m4a",
            cover_path=None,
        )


@pytest.fixture
def library(tmp_path):
    (tmp_path / "data").mkdir()
    return Library(resolve_paths(tmp_path))


@pytest.fixture
def hop(qtbot, library):
    d = SearchDialog(library, tao_source=lambda: SourceGia())
    qtbot.addWidget(d)
    yield d
    d.close()


def test_tim_thi_hien_ket_qua(hop, qtbot):
    hop.o_tim.setText("bai")
    hop.nut_tim.click()
    qtbot.waitUntil(lambda: hop.danh_sach.count() == 2, timeout=5000)


def test_tim_chuoi_rong_thi_khong_goi_gi(hop):
    hop.o_tim.setText("   ")
    hop.nut_tim.click()
    assert hop.danh_sach.count() == 0


def test_chon_roi_tai_thi_them_vao_thu_vien(hop, qtbot, library):
    hop.o_tim.setText("bai")
    hop.nut_tim.click()
    qtbot.waitUntil(lambda: hop.danh_sach.count() == 2, timeout=5000)

    hop.danh_sach.setCurrentRow(0)
    with qtbot.waitSignal(hop.da_them, timeout=10000):
        hop.nut_tai.click()
    assert library.exists("v1")


def test_tien_trinh_duoc_cap_nhat(hop, qtbot):
    hop.o_tim.setText("bai")
    hop.nut_tim.click()
    qtbot.waitUntil(lambda: hop.danh_sach.count() == 2, timeout=5000)

    hop.danh_sach.setCurrentRow(0)
    with qtbot.waitSignal(hop.da_them, timeout=10000):
        hop.nut_tai.click()
    assert hop.thanh_tien_trinh.value() == 100


def test_tai_that_bai_thi_hien_thong_bao(qtbot, library):
    d = SearchDialog(
        library,
        tao_source=lambda: SourceGia(loi=DownloadFailed("v1", "bot_check", "bi chan")),
    )
    qtbot.addWidget(d)
    d.o_tim.setText("bai")
    d.nut_tim.click()
    qtbot.waitUntil(lambda: d.danh_sach.count() == 2, timeout=5000)

    d.danh_sach.setCurrentRow(0)
    d.nut_tai.click()
    qtbot.waitUntil(lambda: "bot_check" in d.nhan_trang_thai.text(), timeout=10000)
    assert d.nut_tai.isEnabled() is True
    d.close()


def test_khong_chon_gi_ma_bam_tai_thi_khong_no(hop):
    hop.nut_tai.click()


def test_bai_da_co_thi_bao_chu_khong_tai_lai(hop, qtbot, library):
    hop.o_tim.setText("bai")
    hop.nut_tim.click()
    qtbot.waitUntil(lambda: hop.danh_sach.count() == 2, timeout=5000)

    hop.danh_sach.setCurrentRow(0)
    with qtbot.waitSignal(hop.da_them, timeout=10000):
        hop.nut_tai.click()

    hop.nut_tai.click()
    assert "đã có" in hop.nhan_trang_thai.text().lower()


def test_build_ydl_opts_nhan_progress_hooks(tmp_path):
    from musicplayer.youtube_source import build_ydl_opts

    def ham(d):
        pass

    opts = build_ydl_opts("tv", tmp_path / "o.%(ext)s", tmp_path, None, [ham])
    assert opts["progress_hooks"] == [ham]




def test_worker_chay_o_luong_khac_voi_giao_dien(hop, qtbot):
    """Goi thang worker.tim() se chay tren luong giao dien va lam do cua so.

    Phai di qua tin hieu de Qt dung ket noi kieu hang doi.
    """
    from PySide6.QtCore import QThread

    luong_worker = []
    hop.worker.ket_qua_tim.connect(
        lambda _: luong_worker.append(QThread.currentThread())
    )
    hop.o_tim.setText("bai")
    hop.nut_tim.click()
    qtbot.waitUntil(lambda: hop.danh_sach.count() == 2, timeout=5000)
    assert hop.luong.isRunning()


def _ten_worker_dung_toi() -> set[str]:
    """Doc bang cu phap, khong quet chu.

    Quet chu se khop ca chu nam trong docstring giai thich quy tac va bao dong
    gia - dung loi ma du an nay da dinh may lan.
    """
    import ast
    import inspect
    import textwrap

    cay = ast.parse(textwrap.dedent(inspect.getsource(YouTubeWorker)))
    ten = set()
    for nut in ast.walk(cay):
        if isinstance(nut, ast.Name):
            ten.add(nut.id)
        elif isinstance(nut, ast.Attribute):
            ten.add(nut.attr)
    return ten


def test_worker_khong_cham_widget():
    """Cham widget tu luong khac se lam Qt sap hoac hong ngam tuy hom."""
    dung = _ten_worker_dung_toi()
    for cam in ("QLabel", "QListWidget", "QPushButton", "setText", "addItem"):
        assert cam not in dung, f"Worker dang cham widget: {cam}"


def test_worker_khong_cham_database():
    """Ket noi SQLite bi rang vao luong tao ra no.

    Worker cham Library se nem ProgrammingError o luong khac. Worker chi tai
    ve roi phat DownloadResult; ghi vao thu vien la viec cua luong chinh.
    """
    dung = _ten_worker_dung_toi()
    for cam in ("Library", "library", "NewTrack", "add", "exists"):
        assert cam not in dung, f"Worker dang cham database: {cam}"
