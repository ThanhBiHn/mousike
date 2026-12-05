import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PySide6.QtCore import QPoint, QPointF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPixmap, QWheelEvent  # noqa: E402

from musicplayer.library import Track  # noqa: E402
from musicplayer.ui.covers import BoNhoDemAnhBia  # noqa: E402
from musicplayer.ui.mini_overlay import (  # noqa: E402
    CAO_THE,
    LE_BONG,
    RONG_THE,
    MiniOverlay,
)


def _track_mau(cover_path=None):
    return Track(
        id=1,
        video_id="abc12345678",
        title="Tháng Tư Là Lời Nói Dối Của Em",
        artist="Hà Anh Tuấn",
        duration_sec=309,
        file_path="a.m4a",
        cover_path=cover_path,
        source="search",
        added_at="2026-09-13T00:00:00+00:00",
    )


@pytest.fixture
def overlay(qtbot, tmp_path):
    ov = MiniOverlay(BoNhoDemAnhBia(tmp_path))
    qtbot.addWidget(ov)
    return ov


def test_overlay_khong_chiem_tieu_diem_va_luon_o_tren(overlay):
    flags = overlay.windowFlags()
    assert bool(flags & Qt.WindowType.FramelessWindowHint)
    assert bool(flags & Qt.WindowType.WindowStaysOnTopHint)
    assert bool(flags & Qt.WindowType.Tool)
    assert overlay.testAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
    assert overlay.width() == RONG_THE + 2 * LE_BONG
    assert overlay.height() == CAO_THE + 2 * LE_BONG
    assert RONG_THE == 360
    assert CAO_THE == 96


def test_overlay_tao_nen_mo_khi_co_anh_bia(qtbot, tmp_path):
    pm = QPixmap(200, 200)
    p = QPainter(pm)
    g = QLinearGradient(0, 0, 200, 200)
    g.setColorAt(0.0, QColor("#3a1c71"))
    g.setColorAt(1.0, QColor("#d76d77"))
    p.fillRect(pm.rect(), g)
    p.end()
    pm.save(str(tmp_path / "bia.png"))

    ov = MiniOverlay(BoNhoDemAnhBia(tmp_path))
    qtbot.addWidget(ov)
    ov.dat_bai(_track_mau(cover_path="bia.png"))

    assert ov._nen_mo is not None
    assert ov._nen_mo.width() == RONG_THE
    assert ov._nen_mo.height() == CAO_THE
    assert "Tháng Tư" in ov.nhan_ten.text()
    assert "Hà Anh Tuấn" in ov.nhan_nghe_si.text()


def test_overlay_cac_nut_phat_tin_hieu_chinh_xac(overlay, qtbot):
    with qtbot.waitSignal(overlay.yeu_cau_phat_dung, timeout=1000):
        overlay.nut_phat.click()
    with qtbot.waitSignal(overlay.yeu_cau_bai_sau, timeout=1000):
        overlay.nut_sau.click()
    with qtbot.waitSignal(overlay.yeu_cau_bai_truoc, timeout=1000):
        overlay.nut_truoc.click()
    with qtbot.waitSignal(overlay.yeu_cau_hien_cua_so, timeout=1000):
        overlay.nut_mo_rong.click()
    overlay.dat_bai(_track_mau())
    with qtbot.waitSignal(overlay.yeu_cau_doi_yeu_thich, timeout=1000) as bat_tim:
        overlay.nut_yeu_thich.click()
    assert bat_tim.args == [1, True]


def test_overlay_chinh_am_luong_bang_thanh_loa_va_cuon_chuot(overlay, qtbot):
    overlay.dat_am_luong(60)
    with qtbot.waitSignal(overlay.yeu_cau_am_luong, timeout=1000) as bat:
        overlay.nut_loa.click()
    assert bat.args == [0]

    # Bam lai bat ve muc cu 60
    with qtbot.waitSignal(overlay.yeu_cau_am_luong, timeout=1000) as bat2:
        overlay.nut_loa.click()
    assert bat2.args == [60]

    # Cuon chuot len tang +5%
    ev = QWheelEvent(
        QPointF(50, 50),
        QPointF(50, 50),
        QPoint(0, 0),
        QPoint(0, 120),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )
    with qtbot.waitSignal(overlay.yeu_cau_am_luong, timeout=1000) as bat3:
        overlay.wheelEvent(ev)
    assert bat3.args == [65]


def test_overlay_ve_khong_loi_ca_khi_co_va_khong_co_bia(overlay):
    overlay.dat_bai(None)
    overlay.show()
    img1 = overlay.grab().toImage()
    assert not img1.isNull()

    overlay.dat_bai(_track_mau(None))
    overlay.dat_trang_thai("playing")
    overlay.dat_thoi_luong(300_000)
    overlay.dat_vi_tri(120_000)
    img2 = overlay.grab().toImage()
    assert not img2.isNull()


def test_overlay_khong_cam_playback():
    import ast
    import inspect
    import textwrap

    cay = ast.parse(textwrap.dedent(inspect.getsource(MiniOverlay)))
    ten = {n.id for n in ast.walk(cay) if isinstance(n, ast.Name)}
    ten |= {n.attr for n in ast.walk(cay) if isinstance(n, ast.Attribute)}
    for cam in ("Playback", "playback", "Library", "library"):
        assert cam not in ten, f"MiniOverlay dang cam {cam}"


def test_overlay_nen_dong_chuyen_dong_va_tu_ngu_khi_an(qtbot, tmp_path):
    pm = QPixmap(200, 200)
    p = QPainter(pm)
    g = QLinearGradient(0, 0, 200, 200)
    g.setColorAt(0.0, QColor("#e11d48"))
    g.setColorAt(1.0, QColor("#2563eb"))
    p.fillRect(pm.rect(), g)
    p.end()
    pm.save(str(tmp_path / "bia_dong.png"))

    ov = MiniOverlay(BoNhoDemAnhBia(tmp_path))
    qtbot.addWidget(ov)
    ov.dat_bai(_track_mau(cover_path="bia_dong.png"))
    ov.dat_trang_thai("playing")
    assert not ov.dang_chay_timer()

    ov.show()
    assert ov.dang_chay_timer()
    ov._anim_nen.stop()
    ov._on_xong_chuyen_nen()

    img1 = ov.grab().toImage()
    for _ in range(30):
        ov._nhip_nen_dong()
    img2 = ov.grab().toImage()

    khac = 0
    for y in range(LE_BONG + 6, LE_BONG + CAO_THE - 6, 4):
        for x in range(LE_BONG + 90, LE_BONG + RONG_THE - 8, 4):
            c1 = img1.pixelColor(x, y)
            c2 = img2.pixelColor(x, y)
            if (
                abs(c1.red() - c2.red())
                + abs(c1.green() - c2.green())
                + abs(c1.blue() - c2.blue())
                >= 6
            ):
                khac += 1
    assert khac > 80

    ov.hide()
    assert not ov.dang_chay_timer()
