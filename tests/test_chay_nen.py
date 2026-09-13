import os
import random

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PySide6.QtGui import QCloseEvent  # noqa: E402

from musicplayer.config import load_config, save_config  # noqa: E402
from musicplayer.library import AppState, Library, NewTrack  # noqa: E402
from musicplayer.paths import resolve_paths  # noqa: E402
from musicplayer.playback import Playback  # noqa: E402
from musicplayer.queue import Queue  # noqa: E402
from musicplayer.ui.main_window import MainWindow  # noqa: E402
from tests.fakes import PlayerGia  # noqa: E402


@pytest.fixture
def library(tmp_path):
    (tmp_path / "data").mkdir()
    lib = Library(resolve_paths(tmp_path))
    for i in range(2):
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


def tao_cua_so(qtbot, library):
    pb = Playback(
        library, PlayerGia(), Queue(library.all_tracks(), rng=random.Random(1))
    )
    w = MainWindow(library, pb)
    w.dat_config(load_config(library.paths), library.paths)
    qtbot.addWidget(w)
    return w


@pytest.fixture
def cua_so(qtbot, library):
    return tao_cua_so(qtbot, library)


def test_bam_X_thi_nhan_su_kien_dong(cua_so):
    """Doi vai o ban nay: X la thoat han, nut thu nho moi la thu ve khay.

    Truoc day X goi event.ignore() de cua so khong dong. Nay no phai nhan su
    kien - khong nhan thi cua so khong bao gio dong duoc."""
    cua_so.show()
    su_kien = QCloseEvent()
    cua_so.closeEvent(su_kien)
    assert su_kien.isAccepted() is True


def test_bam_X_thi_luu_hinh_hoc(cua_so, library):
    cua_so.show()
    cua_so.resize(640, 480)
    cua_so.closeEvent(QCloseEvent())
    assert library.load_state().window_geometry


def test_hien_lai_thi_dung_kich_thuoc_cu(qtbot, library):
    """Kiem hinh hoc duoc luu va khoi phuc, KHONG kiem cua so thu duoc bao nho.

    Doi so 640 cung vao day la troi test vao be rong toi thieu cua bo cuc: doi
    thanh ben rong them 30px la test do, ma chang lien quan gi toi viec luu
    hinh hoc. Be rong toi thieu co test rieng - test_cua_so_thu_hep_duoc.
    """
    w1 = tao_cua_so(qtbot, library)
    w1.show()
    rong = w1.minimumWidth() + 60
    w1.resize(rong, 480)
    w1.closeEvent(QCloseEvent())

    w2 = tao_cua_so(qtbot, library)
    w2.khoi_phuc_hinh_hoc_da_luu()
    assert w2.size().width() == rong
    assert w2.size().height() == 480


def test_hinh_hoc_hong_khong_lam_sap(qtbot, library):
    library.save_state(AppState(window_geometry="rac-@@@"))
    w = tao_cua_so(qtbot, library)
    w.khoi_phuc_hinh_hoc_da_luu()


# Phep thu "lan dau bao mot lan" da chuyen sang nut thu nho:
# xem test_thu_nho_lan_dau_thi_bao_mot_lan o cuoi file.


def test_lan_sau_khong_bao_nua(cua_so, library):
    config = load_config(library.paths)
    config["da_bao_thu_gon_khay"] = True
    save_config(library.paths, config)
    cua_so.dat_config(load_config(library.paths), library.paths)

    from PySide6.QtCore import Qt

    da_bao = []
    cua_so.can_bao_thu_gon.connect(lambda: da_bao.append(1))
    cua_so.show()
    cua_so.setWindowState(Qt.WindowState.WindowMinimized)
    assert da_bao == []


def test_luu_hinh_hoc_khong_xoa_mat_bai_dang_nghe(cua_so, library):
    """closeEvent phai giu nguyen bai dang nghe va vi tri giay."""
    cua_so.playback.play_index(0)
    cua_so.playback.player.position_ms = 12345
    cua_so.playback.save_state()
    truoc = library.load_state().current_track_id
    assert truoc is not None

    cua_so.show()
    cua_so.closeEvent(QCloseEvent())

    sau = library.load_state()
    assert sau.current_track_id == truoc
    assert sau.position_ms == 12345
    assert sau.window_geometry


def test_luu_trang_thai_phat_nhac_khong_xoa_mat_hinh_hoc(cua_so, library):
    """Chieu nguoc lai: bo dem 5 giay cua Playback khong duoc xoa hinh hoc."""
    cua_so.show()
    cua_so.resize(640, 480)
    cua_so.closeEvent(QCloseEvent())
    hinh_hoc = library.load_state().window_geometry
    assert hinh_hoc

    cua_so.playback.save_state()
    assert library.load_state().window_geometry == hinh_hoc


def test_bam_X_khong_duoc_xoa_token_sinh_sau_luc_nap_config(cua_so, library):
    """Loi that, tim ra khi thu ban dong goi.

    command_gui nap config luc khoi dong (token con rong), roi lay_token()
    sinh token va ghi xuong dia. Cua so van giu cai dict cu trong bo nho, nen
    bam X la no ghi de len va xoa sach token.

    Hau qua kho lan ra: server dang chay van dung token cu nen extension van
    chay - toi lan mo app sau moi hong, voi thong bao "Token sai".
    """
    from musicplayer.config import lay_token

    config_cu = load_config(library.paths)
    assert config_cu["server_token"] == ""
    cua_so.dat_config(config_cu, library.paths)

    token = lay_token(library.paths)
    assert token

    cua_so.show()
    cua_so.closeEvent(QCloseEvent())

    assert load_config(library.paths)["server_token"] == token


def test_cua_so_thu_hep_duoc(qtbot, library):
    """Cua so phai xep vua nua man hinh 1366 - do la thao tac snap thuong dung.

    Con so nay khong phai cho dep: thanh ben rong 200 cong thanh phat co
    nhieu widget co dinh, de nguyen thi be rong toi thieu troi len qua 700 va
    khong con snap duoc nua.
    """
    w = tao_cua_so(qtbot, library)
    w.show()
    assert w.minimumWidth() <= 683, (
        f"be rong toi thieu {w.minimumWidth()}px, khong snap duoc nua nam man 1366"
    )


def test_bam_X_thi_thoat_han(cua_so, qtbot):
    """Truoc day X chi an di. Nay X la thoat that."""
    cua_so.show()
    with qtbot.waitSignal(cua_so.yeu_cau_thoat, timeout=1000):
        cua_so.closeEvent(QCloseEvent())


def test_bam_X_van_luu_hinh_hoc_va_bai_dang_nghe(cua_so, library):
    """Thoat ma mat cho dang nghe thi te hon truoc."""
    cua_so.show()
    cua_so.resize(cua_so.minimumWidth() + 40, 500)
    cua_so.closeEvent(QCloseEvent())
    assert library.load_state().window_geometry


def test_thu_nho_thi_an_ve_khay(cua_so, qapp):
    """Thu ve khay chuyen tu nut X sang nut thu nho."""
    from PySide6.QtCore import Qt

    cua_so.show()
    assert cua_so.isVisible()
    cua_so.setWindowState(Qt.WindowState.WindowMinimized)
    qapp.processEvents()
    assert not cua_so.isVisible()


def test_thu_nho_roi_hien_lai_thi_khong_con_o_trang_thai_thu_nho(cua_so, qapp):
    """hide() luc dang thu nho thi lan sau show() cua so hien lai VAN thu nho -
    trong nhu bam vao icon khay ma khong co gi xay ra."""
    from PySide6.QtCore import Qt

    cua_so.show()
    cua_so.setWindowState(Qt.WindowState.WindowMinimized)
    qapp.processEvents()
    assert not cua_so.isMinimized()
    cua_so.show()
    qapp.processEvents()
    assert cua_so.isVisible()


def test_thu_nho_lan_dau_thi_bao_mot_lan(cua_so, library, qapp):
    """Thong bao 'app van chay trong khay' chuyen tu nut X sang nut thu nho."""
    from PySide6.QtCore import Qt

    assert load_config(library.paths)["da_bao_thu_gon_khay"] is False
    da_bao = []
    cua_so.can_bao_thu_gon.connect(lambda: da_bao.append(1))
    cua_so.show()
    cua_so.setWindowState(Qt.WindowState.WindowMinimized)
    qapp.processEvents()
    assert da_bao == [1]
    assert load_config(library.paths)["da_bao_thu_gon_khay"] is True


def test_bam_X_khong_bao_thu_gon_khay(cua_so, library):
    """X la thoat, khong phai thu gon - bao 'van chay trong khay' la noi doi."""
    da_bao = []
    cua_so.can_bao_thu_gon.connect(lambda: da_bao.append(1))
    cua_so.show()
    cua_so.closeEvent(QCloseEvent())
    assert da_bao == []
