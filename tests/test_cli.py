from musicplayer.cli import format_result_line
from musicplayer.youtube_source import SearchResult


def test_dinh_dang_dong_ket_qua():
    result = SearchResult("abc123", "Nơi này có anh", "Sơn Tùng M-TP", 249, 1234567)
    dong = format_result_line(1, result)
    assert dong.startswith("1.")
    assert "4:09" in dong
    assert "Sơn Tùng M-TP" in dong
    assert "1,234,567" in dong
