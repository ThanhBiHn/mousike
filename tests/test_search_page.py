import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PySide6.QtCore import Qt  # noqa: E402

from musicplayer.library import Library, NewTrack  # noqa: E402
from musicplayer.paths import resolve_paths  # noqa: E402
from musicplayer.ui.search_page import SearchPage, YouTubeWorker  # noqa: E402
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
    d = SearchPage(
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
    qtbot.waitUntil(lambda: hop._model.rowCount() == 2, timeout=5000)


def test_tim_chuoi_rong_thi_khong_goi_gi(hop):
    hop.o_tim.setText("   ")
    hop.nut_tim.click()
    assert hop._model.rowCount() == 0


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
    qtbot.waitUntil(lambda: d._model.rowCount() == 2, timeout=5000)

    d.danh_sach.setCurrentIndex(d._model.index(0, 0))
    with qtbot.waitSignal(d.da_xep_hang, timeout=2000):
        d.nut_tai.click()
    assert da_xep == [("v1", "Bai mot")]
    d.close()


def test_xep_hang_that_bai_thi_bao_ro(qtbot, library):
    d = tao_hop(qtbot, library, xep_hang=lambda vid, ten: False)
    d.o_tim.setText("bai")
    d.nut_tim.click()
    qtbot.waitUntil(lambda: d._model.rowCount() == 2, timeout=5000)

    d.danh_sach.setCurrentIndex(d._model.index(0, 0))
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


def test_la_widget_khong_phai_hop_thoai(hop):
    """Hop thoai duoc Windows cap cho mot thanh tieu de rieng - hai lop chrome
    long nhau trong cung mot app. Trang thi khong."""
    from PySide6.QtWidgets import QDialog, QWidget

    assert isinstance(hop, QWidget)
    assert not isinstance(hop, QDialog)


def test_chua_go_gi_thi_hien_loi_moi_chu_khong_phai_o_den(hop):
    assert hop.chong.currentWidget() is hop.rong
    assert "Enter" in hop.rong.nhan_tieu_de.text()


def test_tim_khong_ra_thi_noi_ro(hop):
    hop._on_co_ket_qua([])
    assert hop.chong.currentWidget() is hop.rong
    assert "Không tìm thấy" in hop.rong.nhan_tieu_de.text()


def test_co_ket_qua_thi_hien_danh_sach(hop):
    from musicplayer.youtube_source import SearchResult

    hop._on_co_ket_qua([SearchResult("v9", "Bai chin", "Kenh C", 100, 5)])
    assert hop.chong.currentWidget() is hop.danh_sach


def test_bai_da_co_trong_thu_vien_duoc_danh_dau(qtbot, library):
    library.add(NewTrack("v1", "Bai mot", "Kenh A", 200, "Kenh A/a.m4a", None, "search"))
    d = tao_hop(qtbot, library)
    d.o_tim.setText("bai")
    d.nut_tim.click()
    qtbot.waitUntil(lambda: d._model.rowCount() == 2, timeout=5000)
    assert d._model.da_co_tai(0) is True
    assert d._model.da_co_tai(1) is False
    assert d._model.flags(d._model.index(0, 0)) & Qt.ItemFlag.ItemIsSelectable == Qt.ItemFlag(0)
    d.close()


def test_chon_tat_ca_chua_co_bo_qua_bai_da_co(qtbot, library):
    library.add(NewTrack("v1", "Bai mot", "Kenh A", 200, "Kenh A/a.m4a", None, "search"))
    d = tao_hop(qtbot, library)
    d.o_tim.setText("bai")
    d.nut_tim.click()
    qtbot.waitUntil(lambda: d._model.rowCount() == 2, timeout=5000)
    d.nut_chon_chua_co.click()
    assert d._hang_duoc_chon() == [1]
    assert d.nut_tai.text() == "Xếp 1 bài"
    d.close()


def test_xep_loat_goi_ham_loat_va_bo_qua_bai_da_co(qtbot, library):
    library.add(NewTrack("v1", "Bai mot", "Kenh A", 200, "Kenh A/a.m4a", None, "search"))
    goi = []

    def xep_loat(muc):
        goi.append(muc)
        return len(muc), 0

    d = SearchPage(
        library,
        tao_source=lambda: SourceGia(
            [SearchResult("v1", "Bai mot", "A", 1, 1), SearchResult("v2", "Bai hai", "B", 1, 1), SearchResult("v3", "Bai ba", "C", 1, 1)]
        ),
        xep_hang=lambda vid, ten: True,
        xep_hang_nhieu=xep_loat,
    )
    qtbot.addWidget(d)
    d.o_tim.setText("bai")
    d.nut_tim.click()
    qtbot.waitUntil(lambda: d._model.rowCount() == 3, timeout=5000)
    d.nut_chon_chua_co.click()
    d.nut_tai.click()
    # v1 da co nen khong nam trong lo; hai bai con lai duoc gui di mot lan.
    assert goi == [[("v2", "Bai hai"), ("v3", "Bai ba")]]
    d.close()


def test_dan_link_playlist_thi_gui_yeu_cau_playlist(qtbot, library):
    d = tao_hop(qtbot, library)
    phat = []
    d.yeu_cau_playlist.connect(lambda url, ck: phat.append((url, ck)))
    d.o_tim.setText("https://www.youtube.com/playlist?list=PLabc123")
    d.o_tim.returnPressed.emit()
    assert phat == [("https://www.youtube.com/playlist?list=PLabc123", False)]
    d.close()


def test_dan_link_mix_watch_gui_yeu_cau_danh_sach_chu_khong_tim(qtbot, library):
    d = tao_hop(qtbot, library)
    phat, tim = [], []
    d.yeu_cau_playlist.connect(lambda url, ck: phat.append(url))
    d.yeu_cau_tim.connect(lambda q: tim.append(q))
    d.o_tim.setText("https://www.youtube.com/watch?v=q8zsrBrbPLE&list=RDq8zsrBrbPLE&start_radio=1")
    d.o_tim.returnPressed.emit()
    assert phat == ["https://www.youtube.com/watch?v=q8zsrBrbPLE&list=RDq8zsrBrbPLE"]
    assert tim == []
    d.close()


def test_lam_moi_da_co_sau_khi_tai_xong(qtbot, library):
    d = tao_hop(qtbot, library)
    d._on_co_ket_qua([SearchResult("v1", "Bai mot", "A", 1, 1), SearchResult("v2", "Bai hai", "B", 1, 1)])
    assert d._model.da_co_tai(0) is False
    # Bai v1 tai xong o noi khac (vd hang doi), nhan phai doi ma khong can tim lai.
    library.add(NewTrack("v1", "Bai mot", "A", 1, "A/a.m4a", None, "search"))
    d.lam_moi_da_co()
    assert d._model.da_co_tai(0) is True
    assert d._model.da_co_tai(1) is False
    d.close()


def test_playlist_mac_dinh_khong_dung_cookie(qtbot, library):
    d = tao_hop(qtbot, library)
    assert d._dung_cookie_chrome() is False
    d.close()


def test_playlist_ket_qua_hien_len_danh_sach(qtbot, library):
    d = tao_hop(qtbot, library)
    d._on_co_ket_qua([SearchResult("p1", "Bai playlist", "Kenh", 100, 5)])
    assert d._model.rowCount() == 1
    d.close()


def test_worker_reads_updated_source_without_restarting():
    from musicplayer.ui.search_page import YouTubeWorker

    source = SourceGia(loi=RuntimeError("old key"))
    worker = YouTubeWorker(lambda: source)
    failures, results = [], []
    worker.that_bai.connect(lambda *args: failures.append(args))
    worker.ket_qua_tim.connect(results.append)
    worker.tim("bai")
    assert failures

    source = SourceGia()
    worker.tim("bai")
    assert results
