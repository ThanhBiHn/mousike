from musicplayer.youtube_source import (
    SearchResult,
    YouTubeSource,
    filter_results,
    parse_duration,
)


def test_doc_thoi_luong_iso8601():
    assert parse_duration("PT4M9S") == 249
    assert parse_duration("PT1H2M3S") == 3723
    assert parse_duration("PT45S") == 45


def test_loc_bo_video_qua_dai_va_tieu_de_lap():
    results = [
        SearchResult("a", "Nơi này có anh", "Sơn Tùng", 249, 1000),
        SearchResult("b", "Nơi này có anh 1 hour loop", "Ai đó", 3600, 500),
        SearchResult("c", "Nơi này có anh nightcore", "Ai đó", 200, 50),
        SearchResult("d", "Mix nhạc 2 tiếng", "Ai đó", 7200, 10),
    ]
    kept = filter_results(results)
    assert [r.video_id for r in kept] == ["a"]


def test_tat_bo_loc_thi_giu_nguyen():
    results = [SearchResult("b", "1 hour loop", "Ai đó", 3600, 500)]
    assert filter_results(results, enabled=False) == results
