import re
from dataclasses import dataclass
from pathlib import Path

from googleapiclient.discovery import build

_DURATION = re.compile(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?")
_SPAM = re.compile(r"(?i)\b(1 ?hour|loop|nightcore|sped ?up|slowed|mix)\b")
MAX_DURATION_SEC = 900


@dataclass(frozen=True)
class SearchResult:
    video_id: str
    title: str
    channel: str
    duration_sec: int
    view_count: int


def parse_duration(iso: str) -> int:
    match = _DURATION.fullmatch(iso)
    if match is None:
        return 0
    hours, minutes, seconds = (int(g) if g else 0 for g in match.groups())
    return hours * 3600 + minutes * 60 + seconds


def filter_results(results: list[SearchResult], enabled: bool = True) -> list[SearchResult]:
    if not enabled:
        return results
    return [
        r
        for r in results
        if r.duration_sec <= MAX_DURATION_SEC and not _SPAM.search(r.title)
    ]


class YouTubeSource:
    def __init__(self, api_key: str, ffmpeg_dir: Path):
        self.api_key = api_key
        self.ffmpeg_dir = ffmpeg_dir
        self._youtube = build("youtube", "v3", developerKey=api_key)

    def search(self, query: str, limit: int = 8) -> list[SearchResult]:
        found = (
            self._youtube.search()
            .list(q=query, part="id", type="video", maxResults=limit)
            .execute()
        )
        video_ids = [item["id"]["videoId"] for item in found.get("items", [])]
        if not video_ids:
            return []

        details = (
            self._youtube.videos()
            .list(id=",".join(video_ids), part="snippet,contentDetails,statistics")
            .execute()
        )
        results = [
            SearchResult(
                video_id=item["id"],
                title=item["snippet"]["title"],
                channel=item["snippet"]["channelTitle"],
                duration_sec=parse_duration(item["contentDetails"]["duration"]),
                view_count=int(item["statistics"].get("viewCount", 0)),
            )
            for item in details.get("items", [])
        ]
        return results
