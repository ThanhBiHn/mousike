import pytest

from musicplayer.paths import resolve_paths
from musicplayer.queue_store import MucHangDoi, QueueStore, TrangThai


@pytest.fixture
def kho(tmp_path):
    (tmp_path / "data").mkdir()
    k = QueueStore(resolve_paths(tmp_path))
    yield k
    k.dong()


def test_them_tra_ve_id(kho):
    assert isinstance(kho.them("v1", "Bai mot"), int)


def test_muc_moi_o_trang_thai_cho(kho):
    kho.them("v1", "Bai mot")
    assert kho.tat_ca()[0].status == TrangThai.CHO


def test_khong_them_trung_khi_dang_cho(kho):
    kho.them("v1", "Bai mot")
    assert kho.them("v1", "Bai mot") is None
    assert len(kho.tat_ca()) == 1


def test_them_lai_duoc_sau_khi_that_bai(kho):
    """Ban ghi that bai khong bao gio tu xoa, nen mot bai tung hong roi sau
    tai lai se can hai dong."""
    muc_id = kho.them("v1", "Bai mot")
    kho.danh_dau_that_bai(muc_id, "bot_check", "bi chan")
    assert kho.them("v1", "Bai mot") is not None
    assert len(kho.tat_ca()) == 2


def test_lay_cho_xu_ly_danh_dau_dang_tai_ngay(kho):
    """Neu khong danh dau ngay, vong lap dieu phoi goi hai lan se giao cung
    mot bai cho ca hai worker."""
    kho.them("v1", "Bai mot")
    lay = kho.lay_cho_xu_ly(2)
    assert len(lay) == 1
    assert kho.tat_ca()[0].status == TrangThai.DANG_TAI
    assert kho.lay_cho_xu_ly(2) == []


def test_lay_cho_xu_ly_ton_trong_so_luong(kho):
    for i in range(5):
        kho.them(f"v{i}", f"Bai {i}")
    assert len(kho.lay_cho_xu_ly(2)) == 2


def test_lay_theo_thu_tu_xep_hang(kho):
    for i in range(3):
        kho.them(f"v{i}", f"Bai {i}")
    assert [m.video_id for m in kho.lay_cho_xu_ly(3)] == ["v0", "v1", "v2"]


def test_danh_dau_xong(kho):
    muc_id = kho.them("v1", "Bai mot")
    kho.danh_dau_xong(muc_id)
    assert kho.tat_ca()[0].status == TrangThai.XONG


def test_danh_dau_that_bai_giu_ma_loi(kho):
    muc_id = kho.them("v1", "Bai mot")
    kho.danh_dau_that_bai(muc_id, "bot_check", "Sign in to confirm")
    m = kho.tat_ca()[0]
    assert m.status == TrangThai.THAT_BAI
    assert m.error_code == "bot_check"
    assert "Sign in" in m.error_message


def test_tra_ve_cho_tang_attempts(kho):
    muc_id = kho.them("v1", "Bai mot")
    kho.lay_cho_xu_ly(1)
    kho.tra_ve_cho(muc_id)
    m = kho.tat_ca()[0]
    assert m.status == TrangThai.CHO
    assert m.attempts == 1


def test_tra_ve_cho_khong_tang_khi_bao_khong(kho):
    """429 khong tinh la mot lan thu: do khong phai loi cua bai hat ma la ca
    hang doi bi chan."""
    muc_id = kho.them("v1", "Bai mot")
    kho.lay_cho_xu_ly(1)
    kho.tra_ve_cho(muc_id, tang_attempts=False)
    assert kho.tat_ca()[0].attempts == 0


def test_thu_lai_dat_lai_attempts_va_trang_thai(kho):
    muc_id = kho.them("v1", "Bai mot")
    kho.tra_ve_cho(muc_id)
    kho.tra_ve_cho(muc_id)
    kho.danh_dau_that_bai(muc_id, "bot_check", "bi chan")
    kho.thu_lai(muc_id)
    m = kho.tat_ca()[0]
    assert m.status == TrangThai.CHO
    assert m.attempts == 0
    assert m.error_code is None


def test_xoa_mot_muc(kho):
    muc_id = kho.them("v1", "Bai mot")
    kho.xoa(muc_id)
    assert kho.tat_ca() == []


def test_don_dang_tai_mo_coi(kho):
    """App tat dot ngot de lai ban ghi mac ket o downloading, khong ai xu ly."""
    kho.them("v1", "Bai mot")
    kho.them("v2", "Bai hai")
    kho.lay_cho_xu_ly(2)
    assert kho.don_dang_tai_mo_coi() == 2
    assert all(m.status == TrangThai.CHO for m in kho.tat_ca())


def test_don_mo_coi_khong_dung_toi_muc_khac(kho):
    xong = kho.them("v1", "Bai mot")
    kho.danh_dau_xong(xong)
    hong = kho.them("v2", "Bai hai")
    kho.danh_dau_that_bai(hong, "drm", "co DRM")
    assert kho.don_dang_tai_mo_coi() == 0
    trang_thai = {m.video_id: m.status for m in kho.tat_ca()}
    assert trang_thai["v1"] == TrangThai.XONG
    assert trang_thai["v2"] == TrangThai.THAT_BAI


def test_song_qua_lan_mo_lai(tmp_path):
    """Hang doi phai song qua cac lan mo app."""
    (tmp_path / "data").mkdir()
    paths = resolve_paths(tmp_path)
    k1 = QueueStore(paths)
    k1.them("v1", "Bai mot")
    k1.dong()

    k2 = QueueStore(paths)
    assert len(k2.tat_ca()) == 1
    k2.dong()


def test_queue_store_khong_dinh_Qt():
    """Cung khuon voi Queue cua 2a: tang thuan khong biet Qt."""
    import ast
    import inspect

    import musicplayer.queue_store as m

    cay = ast.parse(inspect.getsource(m))
    nhap = set()
    for n in ast.walk(cay):
        if isinstance(n, ast.Import):
            nhap |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module:
            nhap.add(n.module.split(".")[0])
    assert "PySide6" not in nhap
    assert isinstance(MucHangDoi, type)


def test_them_nhieu_bo_qua_trung_lap_va_dang_cho(kho):
    kho.them("v0", "Da cho")
    id_tai = kho.them("v_tai", "Dang tai")
    kho.lay_cho_xu_ly(2)
    assert id_tai is not None

    id_xong = kho.them("v_xong", "Da xong")
    kho.danh_dau_xong(id_xong)

    so = kho.them_nhieu(
        [
            ("v0", "Trung dang cho"),
            ("v_tai", "Trung dang tai"),
            ("v1", "Moi 1"),
            ("v1", "Trung trong lo"),
            ("v2", "Moi 2"),
            ("v_xong", "Tai lai bai da xong"),
        ]
    )
    assert so == 3
    ids = [m.video_id for m in kho.tat_ca()]
    assert ids.count("v1") == 1
    assert ids.count("v2") == 1
    assert ids.count("v_xong") == 2


def test_them_nhieu_rong_tra_khong(kho):
    assert kho.them_nhieu([]) == 0
    assert kho.tat_ca() == []
