import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

from musicplayer.ui.clipboard_watcher import ClipboardWatcher  # noqa: E402

ID = "FN7ALfpGxiI"
URL = f"https://www.youtube.com/watch?v={ID}"


class ClipboardGia:
    """Bat chuoc QClipboard: co text() va tin hieu dataChanged."""

    def __init__(self):
        self._chu = ""
        self._ham = []

    def text(self):
        return self._chu

    @property
    def dataChanged(self):
        kho = self

        class _TinHieu:
            def connect(self, ham):
                kho._ham.append(getattr(ham, "emit", ham))

            def disconnect(self, ham):
                pass

        return _TinHieu()

    def dat(self, chu):
        self._chu = chu
        for ham in self._ham:
            ham()


@pytest.fixture
def theo_doi(qtbot):
    kho = ClipboardGia()
    w = ClipboardWatcher(kho)
    w.bat_dau()
    w._clipboard_gia = kho
    yield w
    w.dung()


def test_copy_link_youtube_thi_hoi(theo_doi, qtbot):
    with qtbot.waitSignal(theo_doi.yeu_cau_hoi, timeout=1000) as bat:
        theo_doi._clipboard_gia.dat(URL)
    assert bat.args[0] == ID


def test_copy_chu_thuong_thi_im_lang(theo_doi, qtbot):
    nhan = []
    theo_doi.yeu_cau_hoi.connect(lambda vid, url: nhan.append(vid))
    theo_doi._clipboard_gia.dat("mua ca phe giup toi")
    assert nhan == []


def test_copy_lai_cung_link_thi_khong_hoi_nua(theo_doi, qtbot):
    """Clipboard ban tin hieu rat nhieu; copy lai chinh no khong duoc hoi
    hai lan."""
    nhan = []
    theo_doi.yeu_cau_hoi.connect(lambda vid, url: nhan.append(vid))
    theo_doi._clipboard_gia.dat(URL)
    theo_doi._clipboard_gia.dat(URL)
    assert len(nhan) == 1


def test_copy_link_khac_thi_hoi_lai(theo_doi, qtbot):
    nhan = []
    theo_doi.yeu_cau_hoi.connect(lambda vid, url: nhan.append(vid))
    theo_doi._clipboard_gia.dat(URL)
    theo_doi._clipboard_gia.dat("https://youtu.be/dQw4w9WgXcQ")
    assert len(nhan) == 2


def test_xac_nhan_tra_video_id_dang_cho(theo_doi):
    theo_doi._clipboard_gia.dat(URL)
    assert theo_doi.xac_nhan() == ID


def test_xac_nhan_chi_dung_duoc_mot_lan(theo_doi):
    theo_doi._clipboard_gia.dat(URL)
    theo_doi.xac_nhan()
    assert theo_doi.xac_nhan() is None


def test_chua_copy_gi_thi_xac_nhan_tra_None(theo_doi):
    assert theo_doi.xac_nhan() is None


def test_het_han_thi_khong_xac_nhan_duoc(theo_doi, qtbot):
    """messageClicked cua khay khong cho biet bam vao thong bao nao, nen bam
    vao mot thong bao cu phai khong lam gi ca."""
    theo_doi._clipboard_gia.dat(URL)
    theo_doi._het_han()
    assert theo_doi.xac_nhan() is None


def test_dung_roi_thi_khong_hoi_nua(theo_doi, qtbot):
    nhan = []
    theo_doi.yeu_cau_hoi.connect(lambda vid, url: nhan.append(vid))
    theo_doi.dung()
    theo_doi._clipboard_gia.dat(URL)
    assert nhan == []
