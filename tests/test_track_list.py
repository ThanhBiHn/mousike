import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PySide6.QtCore import QModelIndex, QRect  # noqa: E402
from PySide6.QtGui import QPainter, QPixmap  # noqa: E402
from PySide6.QtWidgets import QStyleOptionViewItem  # noqa: E402

from musicplayer.library import Track  # noqa: E402
from musicplayer.ui.covers import BoNhoDemAnhBia  # noqa: E402
from musicplayer.ui.theme import SO_DO
from musicplayer.ui.track_list import (  # noqa: E402
    TrackDelegate,
    TrackListModel,
    TrackListView,
)


def make_tracks(n=3, co_bia=True):
    return [
        Track(
            id=i,
            video_id=f"vid{i}",
            title=f"Bai {i}",
            artist="Ca si",
            duration_sec=249,
            file_path=f"Ca si/Bai {i} [vid{i}].m4a",
            cover_path=f"vid{i}.jpg" if co_bia else None,
            source="search",
            added_at="2026-09-13T00:00:00+00:00",
        )
        for i in range(n)
    ]


@pytest.fixture
def cache(tmp_path):
    return BoNhoDemAnhBia(tmp_path)


def test_model_dung_so_dong(qtbot):
    m = TrackListModel(make_tracks(3))
    assert m.rowCount(QModelIndex()) == 3


def test_model_tra_dung_bai(qtbot):
    m = TrackListModel(make_tracks(3))
    assert m.track_tai(1).title == "Bai 1"
    assert m.track_tai(99) is None


def test_model_thay_danh_sach(qtbot):
    m = TrackListModel(make_tracks(3))
    m.dat_tracks(make_tracks(5))
    assert m.rowCount(QModelIndex()) == 5


def test_model_rong_khong_no(qtbot):
    m = TrackListModel([])
    assert m.rowCount(QModelIndex()) == 0
    assert m.track_tai(0) is None


def test_delegate_ve_khong_nem_ngoai_le(qtbot, cache):
    m = TrackListModel(make_tracks(2))
    d = TrackDelegate(cache)
    pm = QPixmap(400, 44)
    ho = QPainter(pm)
    opt = QStyleOptionViewItem()
    opt.rect = QRect(0, 0, 400, 44)
    d.paint(ho, opt, m.index(0, 0))
    ho.end()


def test_delegate_ve_duoc_khi_thieu_anh_bia(qtbot, cache):
    """Thu vien that co bai khong co anh bia. Khong duoc no."""
    m = TrackListModel(make_tracks(2, co_bia=False))
    d = TrackDelegate(cache)
    pm = QPixmap(400, 44)
    ho = QPainter(pm)
    opt = QStyleOptionViewItem()
    opt.rect = QRect(0, 0, 400, 44)
    d.paint(ho, opt, m.index(0, 0))
    ho.end()


def test_delegate_cao_dung_theo_so_do(qtbot, cache):
    m = TrackListModel(make_tracks(1))
    d = TrackDelegate(cache)
    opt = QStyleOptionViewItem()
    assert d.sizeHint(opt, m.index(0, 0)).height() == SO_DO["dong_cao"]


def test_bam_dup_phat_tin_hieu_dung_chi_so(qtbot, cache):
    v = TrackListView(cache)
    v.dat_tracks(make_tracks(3))
    qtbot.addWidget(v)
    v.resize(400, 200)

    nhan = []
    v.yeu_cau_phat.connect(lambda i: nhan.append(i))
    v.doubleClicked.emit(v.model().index(1, 0))
    assert nhan == [1]


def test_danh_dau_bai_dang_phat(qtbot, cache):
    v = TrackListView(cache)
    v.dat_tracks(make_tracks(3))
    qtbot.addWidget(v)
    v.dat_bai_dang_phat(2)
    assert v.model().id_dang_phat() == 2


def test_cache_tra_none_khi_khong_co_file(cache):
    assert cache.lay(None, 34) is None
    assert cache.lay("khong-ton-tai.jpg", 34) is None


def test_cache_dung_lai_pixmap_da_nap(qtbot, tmp_path):
    """Ve lai xay ra hang chuc lan moi giay khi cuon. Doc dia trong paint()
    se giat thay ro, nen phai dung lai dung mot doi tuong."""
    pm = QPixmap(40, 40)
    pm.fill()
    pm.save(str(tmp_path / "a.jpg"))
    c = BoNhoDemAnhBia(tmp_path)
    lan1 = c.lay("a.jpg", 34)
    lan2 = c.lay("a.jpg", 34)
    assert lan1 is not None
    assert lan1 is lan2
