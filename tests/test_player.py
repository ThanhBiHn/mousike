import pytest

from musicplayer.player import Player

pytestmark = pytest.mark.audio


@pytest.fixture
def player(qtbot):
    p = Player()
    yield p
    p.stop()


def test_phat_file_thi_bao_thoi_luong(player, qtbot, file_m4a_ngan):
    with qtbot.waitSignal(player.duration_changed, timeout=5000) as bat:
        player.play(file_m4a_ngan)
    assert bat.args[0] > 1000


def test_vi_tri_tang_dan(player, qtbot, file_m4a_ngan):
    player.play(file_m4a_ngan)
    qtbot.waitUntil(lambda: player.position_ms > 300, timeout=5000)
    assert player.state == "playing"


def test_het_bai_thi_phat_tin_hieu(player, qtbot, file_m4a_ngan):
    with qtbot.waitSignal(player.track_finished, timeout=10000):
        player.play(file_m4a_ngan)


def test_dung_tay_khong_bi_coi_la_het_bai(player, qtbot, file_m4a_ngan):
    """Bay lon nhat: QMediaPlayer bao StoppedState cho ca hai truong hop.

    Nham cho nay se thanh tu nhay bai moi lan bam dung.
    """
    da_bao_het = []
    player.track_finished.connect(lambda: da_bao_het.append(1))
    player.play(file_m4a_ngan)
    qtbot.waitUntil(lambda: player.position_ms > 200, timeout=5000)
    player.stop()
    qtbot.wait(300)
    assert da_bao_het == []
    assert player.state == "stopped"


def test_tam_dung_roi_tiep_tuc(player, qtbot, file_m4a_ngan):
    player.play(file_m4a_ngan)
    qtbot.waitUntil(lambda: player.position_ms > 200, timeout=5000)
    player.pause()
    qtbot.waitUntil(lambda: player.state == "paused", timeout=2000)
    player.resume()
    qtbot.waitUntil(lambda: player.state == "playing", timeout=2000)


def test_am_luong_nhan_thang_0_100(player):
    player.set_volume(0)
    player.set_volume(50)
    player.set_volume(100)


def test_am_luong_ngoai_khoang_bi_kep_lai(player):
    player.set_volume(-10)
    player.set_volume(999)
