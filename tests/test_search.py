import json
from pathlib import Path

import httplib2
import pytest
from googleapiclient.errors import HttpError

from musicplayer.youtube_source import (
    SearchFailed,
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


@pytest.mark.parametrize(("reason", "expected"), [
    ("quotaExceeded", "hết hạn mức"),
    ("SERVICE_DISABLED", "bật YouTube Data API"),
    ("API_KEY_INVALID", "từ chối khóa"),
    ("API_KEY_HTTP_REFERRER_BLOCKED", "giới hạn API"),
])
def test_api_error_explains_failure_without_exposing_key(monkeypatch, reason, expected):
    source = YouTubeSource(" new-key ", Path("ffmpeg"))
    assert source.api_key == "new-key"

    def fail(*args):
        response = httplib2.Response({"status": "403"})
        body = {"error": {"details": [{"reason": reason}]}}
        raise HttpError(response, json.dumps(body).encode(), uri="https://example.test/?key=new-key")

    monkeypatch.setattr(source, "_search_videos", fail)
    with pytest.raises(SearchFailed, match=expected) as error:
        source.search("a song")
    assert "new-key" not in str(error.value)
