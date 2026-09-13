import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

from musicplayer.library import Library  # noqa: E402
from musicplayer.paths import resolve_paths  # noqa: E402
from musicplayer.ui.search_dialog import SearchDialog, YouTubeWorker  # noqa: E402
from musicplayer.youtube_source import SearchResult  # noqa: E402


class SourceGia:
    """Chi can search: viec tai da chuyen sang DownloadManager."""

    def __init__(self, ket_qua=None, loi=None):
        self._ket_qua = ket_qua or [
            SearchResult("v1", "Bai mot", "Kenh A", 200, 1000),
            SearchResult("v2", "Bai hai", "Kenh B", 240, 2000),
        ]
        self._loi = loi

    def search(self, query, limit=8):
        if self._loi:
            raise self._loi
        return list(self._ket_qua)


@pytest.fixture
def library(tmp_path):
    (tmp_path / "data").mkdir()
    return Library(resolve_paths(tmp_path))


def tao_hop(qtbot, library, xep_hang=None, nguon=None):
    d = SearchDialog(
        library,
        tao_source=lambda: nguon or SourceGia(),
        xep_hang=xep_hang or (lambda vid, ten: True),
    )
    qtbot.addWidget(d)
    return d


@pytest.fixture
def hop(qtbot, library):
    d = tao_hop(qtbot, library)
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


def test_tim_that_bai_thi_bao(qtbot, library):
    d = tao_hop(qtbot, library, nguon=SourceGia(loi=RuntimeError("mang hong")))
    d.o_tim.setText("bai")
    d.nut_tim.click()
    qtbot.waitUntil(
        lambda: "thất bại" in d.nhan_trang_thai.text().lower(), timeout=5000
    )
    d.close()


def test_chon_roi_bam_thi_xep_hang(qtbot, library):
    da_xep = []
    d = tao_hop(
        qtbot, library, xep_hang=lambda vid, ten: da_xep.append((vid, ten)) or True
    )
    d.o_tim.setText("bai")
    d.nut_tim.click()
    qtbot.waitUntil(lambda: d.danh_sach.count() == 2, timeout=5000)

    d.danh_sach.setCurrentRow(0)
    with qtbot.waitSignal(d.da_xep_hang, timeout=2000):
        d.nut_tai.click()
    assert da_xep == [("v1", "Bai mot")]
    d.close()


def test_xep_hang_that_bai_thi_bao_ro(qtbot, library):
    d = tao_hop(qtbot, library, xep_hang=lambda vid, ten: False)
    d.o_tim.setText("bai")
    d.nut_tim.click()
    qtbot.waitUntil(lambda: d.danh_sach.count() == 2, timeout=5000)

    d.danh_sach.setCurrentRow(0)
    d.nut_tai.click()
    assert "đã có" in d.nhan_trang_thai.text().lower()
    d.close()


def test_khong_chon_gi_ma_bam_thi_khong_no(hop):
    hop.nut_tai.click()


def test_worker_khong_con_ham_tai():
    """Chi con mot duong tai trong du an: qua DownloadManager.

    Hai duong tai song song nghia la moi loi phai sua hai cho.
    """
    assert not hasattr(YouTubeWorker, "tai")


def test_build_ydl_opts_nhan_progress_hooks(tmp_path):
    from musicplayer.youtube_source import build_ydl_opts

    def ham(d):
        pass

    opts = build_ydl_opts("tv", tmp_path / "o.%(ext)s", tmp_path, None, [ham])
    assert opts["progress_hooks"] == [ham]


def _ten_worker_dung_toi() -> set[str]:
    """Doc bang cu phap, khong quet chu.

    Quet chu se khop ca chu nam trong docstring giai thich quy tac va bao dong
    gia - dung loi ma du an nay da dinh nhieu lan.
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
    """Ket noi SQLite bi rang vao luong tao ra no."""
    dung = _ten_worker_dung_toi()
    for cam in ("Library", "library", "NewTrack", "add", "exists"):
        assert cam not in dung, f"Worker dang cham database: {cam}"
