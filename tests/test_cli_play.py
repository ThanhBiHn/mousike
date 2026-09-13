from types import SimpleNamespace

from musicplayer.cli import format_status_line
from musicplayer.queue import RepeatMode


def lam_playback(
    title="Noi nay co anh",
    artist="Son Tung M-TP",
    pos_ms=69000,
    dur_ms=278000,
    state="playing",
    volume=70,
    shuffle=False,
    repeat=RepeatMode.OFF,
    co_bai=True,
):
    track = SimpleNamespace(title=title, artist=artist) if co_bai else None
    return SimpleNamespace(
        queue=SimpleNamespace(current=track, shuffle=shuffle, repeat=repeat),
        player=SimpleNamespace(position_ms=pos_ms, duration_ms=dur_ms, state=state),
        volume=volume,
    )


def test_dong_trang_thai_co_du_thong_tin():
    dong = format_status_line(lam_playback())
    assert "Noi nay co anh" in dong
    assert "Son Tung M-TP" in dong
    assert "1:09" in dong
    assert "4:38" in dong
    assert "70" in dong


def test_dang_tam_dung_thi_hien_ro():
    dong = format_status_line(lam_playback(state="paused"))
    assert "dung" in dong.lower()


def test_hang_doi_rong_thi_khong_no():
    dong = format_status_line(lam_playback(co_bai=False))
    assert isinstance(dong, str)
    assert dong


def test_hien_che_do_ngau_nhien_va_lap():
    dong = format_status_line(lam_playback(shuffle=True, repeat=RepeatMode.ALL))
    assert "ngau nhien" in dong
    assert "lap" in dong


def test_tat_ca_che_do_thi_khong_hien_duoi():
    dong = format_status_line(lam_playback(shuffle=False, repeat=RepeatMode.OFF))
    assert "ngau nhien" not in dong
    assert "lap" not in dong


def test_thoi_luong_bang_0_khong_lam_no():
    dong = format_status_line(lam_playback(pos_ms=0, dur_ms=0))
    assert "0:00/0:00" in dong
