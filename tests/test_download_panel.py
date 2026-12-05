import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

from musicplayer.queue_store import MucHangDoi, TrangThai  # noqa: E402
from musicplayer.ui.download_panel import (  # noqa: E402
    NHAN_CHUA_BIET_TEN,
    DownloadPanel,
    mo_ta_trang_thai,
    ten_hien_thi,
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
    assert bang._model.rowCount() == 3


def test_danh_sach_rong_khong_no(bang):
    bang.dat_muc([])
    assert bang._model.rowCount() == 0


def test_moi_dong_hien_title_hint(bang):
    bang.dat_muc([lam_muc(1, title="Nơi này có anh")])
    assert "Nơi này có anh" in bang.chu_cho_hang(0)


def test_bam_thu_lai_phat_tin_hieu_dung_id(bang, qtbot):
    bang.dat_muc([lam_muc(7), lam_muc(8)])
    bang.danh_sach.setCurrentIndex(bang._model.index(1, 0))
    with qtbot.waitSignal(bang.yeu_cau_thu_lai, timeout=1000) as bat:
        bang.nut_thu_lai.click()
    assert bat.args[0] == 8


def test_bam_xoa_phat_tin_hieu_dung_id(bang, qtbot):
    bang.dat_muc([lam_muc(7)])
    bang.danh_sach.setCurrentIndex(bang._model.index(0, 0))
    with qtbot.waitSignal(bang.yeu_cau_xoa, timeout=1000) as bat:
        bang.nut_xoa.click()
    assert bat.args[0] == 7


def test_khong_chon_gi_ma_bam_thi_khong_no(bang):
    bang.dat_muc([lam_muc(1)])
    bang.danh_sach.setCurrentIndex(bang._model.index(-1, 0))
    bang.nut_thu_lai.click()
    bang.nut_xoa.click()


def test_tien_trinh_cap_nhat_dong_dang_tai(bang):
    bang.dat_muc([lam_muc(5, status=TrangThai.DANG_TAI)])
    bang.dat_tien_trinh(5, 62)
    assert "62" in bang.chu_cho_hang(0)


def test_tien_trinh_cua_muc_khac_khong_dung_toi(bang):
    bang.dat_muc([lam_muc(5, status=TrangThai.DANG_TAI)])
    truoc = bang.chu_cho_hang(0)
    bang.dat_tien_trinh(999, 62)
    assert bang.chu_cho_hang(0) == truoc


def test_muc_khong_co_ten_thi_hien_dang_lay_ten(bang):
    """Bai them tu extension chi co ma video, chua biet ten.

    Truoc ban nay hang doi hien thang ma tho jNQXAC9IVRw - va MOI bai them tu
    extension deu vay, vi cli truyen video_id lam ca ten.
    """
    muc = lam_muc(1, title="v1")
    assert muc.title_hint == muc.video_id
    assert ten_hien_thi(muc) == NHAN_CHUA_BIET_TEN
    bang.dat_muc([muc])
    assert NHAN_CHUA_BIET_TEN in bang.chu_cho_hang(0)
    assert "v1" not in bang.chu_cho_hang(0)


def test_muc_khong_co_ten_gi_ca_cung_hien_dang_lay_ten():
    assert ten_hien_thi(lam_muc(1, title="")) == NHAN_CHUA_BIET_TEN


def test_muc_co_ten_that_thi_hien_ten():
    assert ten_hien_thi(lam_muc(1, title="Me at the zoo")) == "Me at the zoo"


def test_hang_doi_rong_thi_hien_loi_nhan_chu_khong_phai_o_den(bang):
    bang.dat_muc([])
    assert bang.chong.currentWidget() is bang.rong
    assert "trống" in bang.rong.nhan_tieu_de.text().lower()


def test_co_muc_thi_hien_danh_sach(bang):
    bang.dat_muc([lam_muc(1)])
    assert bang.chong.currentWidget() is bang.danh_sach


def test_dat_tien_trinh_bo_qua_phan_tram_trung_va_chi_ban_mot_hang(bang):
    bang.dat_muc([lam_muc(5, status=TrangThai.DANG_TAI), lam_muc(6)])
    su_kien = []
    bang._model.dataChanged.connect(lambda tl, br, *_: su_kien.append(tl.row()))
    bang.dat_tien_trinh(5, 40)
    bang.dat_tien_trinh(5, 40)
    assert su_kien == [0]
    assert "40" in bang.chu_cho_hang(0)
