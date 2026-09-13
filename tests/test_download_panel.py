import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

from musicplayer.queue_store import MucHangDoi, TrangThai  # noqa: E402
from musicplayer.ui.download_panel import (  # noqa: E402
    DownloadPanel,
    mo_ta_trang_thai,
)


def lam_muc(muc_id=1, status=TrangThai.CHO, ma_loi=None, attempts=0,
            title="Bai mot"):
    return MucHangDoi(
        id=muc_id,
        video_id=f"v{muc_id}",
        title_hint=title,
        status=str(status),
        error_code=ma_loi,
        error_message="chi tiet loi" if ma_loi else None,
        attempts=attempts,
        created_at="2026-09-13T00:00:00+00:00",
    )


@pytest.fixture
def bang(qtbot):
    p = DownloadPanel()
    qtbot.addWidget(p)
    return p


def test_mo_ta_dang_cho():
    assert "chờ" in mo_ta_trang_thai(lam_muc()).lower()


def test_mo_ta_dang_tai_khong_co_phan_tram():
    chu = mo_ta_trang_thai(lam_muc(status=TrangThai.DANG_TAI))
    assert "tải" in chu.lower()


def test_mo_ta_dang_tai_co_phan_tram():
    chu = mo_ta_trang_thai(lam_muc(status=TrangThai.DANG_TAI), phan_tram=45)
    assert "45" in chu


def test_mo_ta_that_bai_hien_ma_loi():
    chu = mo_ta_trang_thai(lam_muc(status=TrangThai.THAT_BAI, ma_loi="bot_check"))
    assert "bot_check" in chu


def test_mo_ta_hien_so_lan_thu_khi_lon_hon_khong():
    assert "2" in mo_ta_trang_thai(lam_muc(attempts=2))


def test_mo_ta_khong_hien_so_lan_thu_khi_bang_khong():
    assert "lần" not in mo_ta_trang_thai(lam_muc(attempts=0)).lower()


def test_hien_dung_so_dong(bang):
    bang.dat_muc([lam_muc(1), lam_muc(2), lam_muc(3)])
    assert bang.danh_sach.count() == 3


def test_danh_sach_rong_khong_no(bang):
    bang.dat_muc([])
    assert bang.danh_sach.count() == 0


def test_moi_dong_hien_title_hint(bang):
    bang.dat_muc([lam_muc(1, title="Nơi này có anh")])
    assert "Nơi này có anh" in bang.danh_sach.item(0).text()


def test_bam_thu_lai_phat_tin_hieu_dung_id(bang, qtbot):
    bang.dat_muc([lam_muc(7), lam_muc(8)])
    bang.danh_sach.setCurrentRow(1)
    with qtbot.waitSignal(bang.yeu_cau_thu_lai, timeout=1000) as bat:
        bang.nut_thu_lai.click()
    assert bat.args[0] == 8


def test_bam_xoa_phat_tin_hieu_dung_id(bang, qtbot):
    bang.dat_muc([lam_muc(7)])
    bang.danh_sach.setCurrentRow(0)
    with qtbot.waitSignal(bang.yeu_cau_xoa, timeout=1000) as bat:
        bang.nut_xoa.click()
    assert bat.args[0] == 7


def test_khong_chon_gi_ma_bam_thi_khong_no(bang):
    bang.dat_muc([lam_muc(1)])
    bang.danh_sach.setCurrentRow(-1)
    bang.nut_thu_lai.click()
    bang.nut_xoa.click()


def test_tien_trinh_cap_nhat_dong_dang_tai(bang):
    bang.dat_muc([lam_muc(5, status=TrangThai.DANG_TAI)])
    bang.dat_tien_trinh(5, 62)
    assert "62" in bang.danh_sach.item(0).text()


def test_tien_trinh_cua_muc_khac_khong_dung_toi(bang):
    bang.dat_muc([lam_muc(5, status=TrangThai.DANG_TAI)])
    truoc = bang.danh_sach.item(0).text()
    bang.dat_tien_trinh(999, 62)
    assert bang.danh_sach.item(0).text() == truoc
