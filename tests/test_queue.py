import random

import pytest

from musicplayer.library import Track
from musicplayer.queue import Queue, RepeatMode


def make_tracks(n: int) -> list[Track]:
    return [
        Track(
            id=i,
            video_id=f"vid{i}",
            title=f"Bai {i}",
            artist="Ca si",
            duration_sec=200,
            file_path=f"Ca si/Bai {i} [vid{i}].m4a",
            cover_path=None,
            source="search",
            added_at="2026-09-13T00:00:00+00:00",
        )
        for i in range(n)
    ]


@pytest.fixture
def q():
    return Queue(make_tracks(3))


def test_bat_dau_o_bai_dau(q):
    assert q.current_index == 0
    assert q.current.title == "Bai 0"


def test_next_di_toi_bai_ke(q):
    assert q.next().title == "Bai 1"
    assert q.next().title == "Bai 2"


def test_next_o_bai_cuoi_khi_tat_lap(q):
    q.jump_to(2)
    assert q.next() is None


def test_next_o_bai_cuoi_khi_lap_tat_ca(q):
    q.set_repeat(RepeatMode.ALL)
    q.jump_to(2)
    assert q.next().title == "Bai 0"


def test_next_o_bai_cuoi_khi_lap_mot_bai_thi_quay_ve_dau(q):
    # Lap-mot-bai noi ve chuyen TU chuyen bai. Nguoi dung bam "bai sau"
    # la da noi ro ho muon di tiep, nen khong duoc dung chet o day.
    q.set_repeat(RepeatMode.ONE)
    q.jump_to(2)
    assert q.next().title == "Bai 0"


def test_het_bai_khi_lap_mot_bai_thi_phat_lai_chinh_no(q):
    q.set_repeat(RepeatMode.ONE)
    q.jump_to(1)
    assert q.advance_on_finish().title == "Bai 1"
    assert q.current_index == 1


def test_het_bai_khi_tat_lap_thi_di_tiep(q):
    assert q.advance_on_finish().title == "Bai 1"


def test_het_bai_cuoi_khi_tat_lap_thi_dung(q):
    q.jump_to(2)
    assert q.advance_on_finish() is None


def test_het_bai_cuoi_khi_lap_tat_ca_thi_quay_vong(q):
    q.set_repeat(RepeatMode.ALL)
    q.jump_to(2)
    assert q.advance_on_finish().title == "Bai 0"


def test_previous_lui_mot_bai(q):
    q.jump_to(2)
    assert q.previous().title == "Bai 1"


def test_previous_o_bai_dau_khi_tat_lap_thi_giu_nguyen(q):
    assert q.previous().title == "Bai 0"
    assert q.current_index == 0


def test_previous_o_bai_dau_khi_lap_tat_ca_thi_ve_bai_cuoi(q):
    q.set_repeat(RepeatMode.ALL)
    assert q.previous().title == "Bai 2"


def test_hang_doi_rong_khong_no():
    trong = Queue([])
    assert trong.current is None
    assert trong.current_index == -1
    assert trong.next() is None
    assert trong.previous() is None
    assert trong.advance_on_finish() is None
    assert trong.jump_to(0) is None


def test_hang_doi_mot_bai():
    mot = Queue(make_tracks(1))
    assert mot.current.title == "Bai 0"
    assert mot.next() is None
    assert mot.previous().title == "Bai 0"


def test_ngau_nhien_co_dinh_duoc_bang_hat_giong():
    a = Queue(make_tracks(10), rng=random.Random(42))
    b = Queue(make_tracks(10), rng=random.Random(42))
    a.set_shuffle(True)
    b.set_shuffle(True)
    thu_tu_a = [a.next().title for _ in range(9)]
    thu_tu_b = [b.next().title for _ in range(9)]
    assert thu_tu_a == thu_tu_b


def test_ngau_nhien_giu_nguyen_bai_dang_phat():
    q = Queue(make_tracks(10), rng=random.Random(1))
    q.jump_to(5)
    dang_nghe = q.current.title
    q.set_shuffle(True)
    assert q.current.title == dang_nghe


def test_ngau_nhien_di_qua_du_moi_bai_khong_lap_lai():
    q = Queue(make_tracks(5), rng=random.Random(7))
    q.set_shuffle(True)
    da_qua = [q.current.title]
    for _ in range(4):
        da_qua.append(q.next().title)
    assert sorted(da_qua) == sorted(f"Bai {i}" for i in range(5))


def test_previous_trong_che_do_ngau_nhien_quay_dung_bai_vua_nghe():
    q = Queue(make_tracks(5), rng=random.Random(3))
    q.set_shuffle(True)
    dau = q.current.title
    sau = q.next().title
    assert sau != dau
    assert q.previous().title == dau


def test_tat_ngau_nhien_thi_ve_thu_tu_goc_va_giu_bai_dang_phat():
    q = Queue(make_tracks(5), rng=random.Random(9))
    q.set_shuffle(True)
    q.next()
    dang_nghe = q.current
    q.set_shuffle(False)
    assert q.current is dang_nghe
    assert q.current_index == dang_nghe.id


def test_thay_ca_danh_sach_va_nhay_toi_dung_bai():
    q = Queue(make_tracks(3))
    moi = make_tracks(5)
    assert q.dat_tracks(moi, 3).title == "Bai 3"
    assert q.current_index == 3
    assert len(q.tracks) == 5


def test_thay_danh_sach_giu_nguyen_che_do_lap():
    q = Queue(make_tracks(3))
    q.set_repeat(RepeatMode.ALL)
    q.dat_tracks(make_tracks(5), 0)
    assert q.repeat == RepeatMode.ALL


def test_thay_danh_sach_giu_nguyen_che_do_ngau_nhien():
    q = Queue(make_tracks(10), rng=random.Random(5))
    q.set_shuffle(True)
    q.dat_tracks(make_tracks(10), 0)
    assert q.shuffle is True
    # Van di qua du moi bai, khong lap lai
    da_qua = [q.current.title]
    for _ in range(9):
        da_qua.append(q.next().title)
    assert len(set(da_qua)) == 10


def test_thay_bang_danh_sach_rong_khong_no():
    q = Queue(make_tracks(3))
    assert q.dat_tracks([], 0) is None
    assert q.current is None
    assert q.current_index == -1


def test_thay_danh_sach_voi_chi_so_ngoai_khoang_thi_ve_bai_dau():
    q = Queue(make_tracks(3))
    assert q.dat_tracks(make_tracks(2), 99).title == "Bai 0"


def test_xoa_theo_ids_giu_bai_dang_phat_trong_che_do_ngau_nhien():
    q = Queue(make_tracks(5), rng=random.Random(42))
    q.set_shuffle(True)
    dang_nghe = q.current
    bai_khac = [t.id for t in q.tracks if t.id != dang_nghe.id][:2]

    xoa_hien_tai = q.xoa_theo_ids(set(bai_khac))

    assert xoa_hien_tai is False
    assert q.current.id == dang_nghe.id
    assert len(q.tracks) == 3
    assert all(t.id not in bai_khac for t in q.tracks)


def test_xoa_theo_ids_bai_dang_phat_tra_True():
    q = Queue(make_tracks(3))
    q.jump_to(1)
    assert q.xoa_theo_ids({1}) is True
    assert len(q.tracks) == 2
    assert q.current is not None
    assert q.current.id != 1


def test_xoa_theo_ids_het_bai_thi_hang_doi_rong():
    q = Queue(make_tracks(2))
    assert q.xoa_theo_ids({0, 1}) is True
    assert q.tracks == []
    assert q.current is None
    assert q.current_index == -1
