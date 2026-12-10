import json
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

from musicplayer.metadata import normalize_title, safe_filename
from musicplayer.url_parse import ma_video_nguon_ngoai


def _lay_yt_dlp():
    mod = globals().get("yt_dlp")
    if mod is None:
        import yt_dlp as mod

        globals()["yt_dlp"] = mod
    return mod


def _lay_build():
    fn = globals().get("build")
    if fn is None:
        from googleapiclient.discovery import build as fn

        globals()["build"] = fn
    return fn


def __getattr__(name: str):
    if name == "yt_dlp":
        return _lay_yt_dlp()
    if name == "build":
        return _lay_build()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

_DURATION = re.compile(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?")
_SPAM = re.compile(r"(?i)\b(1 ?hour|loop|nightcore|sped ?up|slowed|mix)\b")
MAX_DURATION_SEC = 900
# So bai toi da lay tu mot danh sach phat/mix. Yeu cau cua nguoi dung.
MAX_DANH_SACH = 200

_ERROR_PATTERNS = [
    ("proxy_error", re.compile(r"(?i)unable to connect to proxy|tunnel connection failed")),
    ("ffmpeg_missing", re.compile(r"(?i)ffmpeg (?:not found|is not installed)|ffprobe and ffmpeg not found")),
    ("rate_limited", re.compile(r"(?i)429|too many requests")),
    ("bot_check", re.compile(r"(?i)not a bot|sign in to confirm")),
    ("age_restricted", re.compile(r"(?i)age.restricted|age.gate")),
    ("drm", re.compile(r"(?i)drm")),
    ("region_blocked", re.compile(r"(?i)not available in your country")),
    ("format_unavailable", re.compile(r"(?i)requested format is not available")),
]

# Loi khong the cuu bang cach doi client, thu tiep chi ton thoi gian.
FATAL_ERRORS = {"age_restricted", "region_blocked", "drm", "proxy_error", "ffmpeg_missing"}

DEFAULT_JS_RUNTIMES = ("node", "deno", "bun")


@dataclass(frozen=True)
class SearchResult:
    video_id: str
    title: str
    channel: str
    duration_sec: int
    view_count: int


class SearchFailed(Exception):
    """A user-facing API error that never contains the request URL or key."""


def _api_error_message(error) -> str:
    try:
        body = json.loads(error.content).get("error", {})
        reasons = {item.get("reason") for item in body.get("errors", []) + body.get("details", [])}
    except (ValueError, TypeError, AttributeError):
        reasons = set()
    quota_reasons = {
        "quotaExceeded", "dailyLimitExceeded", "rateLimitExceeded", "userRateLimitExceeded",
        "RESOURCE_EXHAUSTED", "QUOTA_EXCEEDED", "RATE_LIMIT_EXCEEDED",
    }
    if reasons & quota_reasons or error.status_code == 429:
        return "YouTube Data API đã hết hạn mức. Kiểm tra Quotas trong Google Cloud Console."
    if reasons & {"accessNotConfigured", "SERVICE_DISABLED"}:
        return "Hãy bật YouTube Data API v3 trong dự án Google Cloud chứa khóa."
    if reasons & {"keyInvalid", "API_KEY_INVALID", "API_KEY_EXPIRED"}:
        return "Google từ chối khóa YouTube Data API. Kiểm tra khóa trong Cài đặt → Tải nhạc."
    if error.status_code in (401, 403) or any(
        reason and reason.startswith("API_KEY_") for reason in reasons
    ):
        return "Google từ chối quyền tìm kiếm. Kiểm tra giới hạn API và ứng dụng của khóa trong Google Cloud Console."
    return f"YouTube Data API trả lỗi HTTP {error.status_code} khi tìm kiếm."


class DownloadFailed(Exception):
    def __init__(self, video_id: str, error_code: str, message: str):
        super().__init__(f"{video_id}: {error_code} - {message}")
        self.video_id = video_id
        self.error_code = error_code
        self.message = message


@dataclass
class DownloadResult:
    video_id: str
    title: str
    artist: str
    duration_sec: int
    file_path: Path
    cover_path: Path | None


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


def classify_error(message: str) -> str:
    for code, pattern in _ERROR_PATTERNS:
        if pattern.search(message):
            return code
    return "unknown"


def build_ydl_opts(
    client: str,
    outtmpl: Path,
    ffmpeg_dir: Path,
    js_runtimes: list[str] | None = None,
    progress_hooks: list | None = None,
    deno_path: Path | None = None,
) -> dict:
    # yt-dlp nhan js_runtimes la dict {ten: {cau hinh}}, khong phai list nhu co CLI.
    # Bat ca ba, yt-dlp tu dung cai nao tim thay tren may.
    runtimes = {name: {} for name in (js_runtimes or DEFAULT_JS_RUNTIMES)}
    # Ban deno kem theo khong nam tren PATH nen phai chi thang duong dan. Chi
    # chen vao muc deno da bat, khong tu bat them runtime nguoi dung da tat.
    if deno_path is not None and "deno" in runtimes:
        runtimes["deno"] = {"path": str(deno_path)}
    opts = {
        "format": "bestaudio[ext=m4a]/bestaudio/best",
        "outtmpl": str(outtmpl),
        "ffmpeg_location": str(ffmpeg_dir),
        "js_runtimes": runtimes,
        # Cho phep yt-dlp tu tai solver JS moi tu GitHub khi ban yt_dlp_ejs kem
        # theo cu hon ban yt-dlp vua duoc tu cap nhat.
        "remote_components": ["ejs:github"],
        "progress_hooks": list(progress_hooks or []),
        "writethumbnail": True,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "postprocessors": [
            {"key": "FFmpegExtractAudio", "preferredcodec": "m4a"},
            {"key": "FFmpegMetadata"},
        ],
    }
    if client:
        opts["extractor_args"] = {"youtube": {"player_client": [client]}}
    return opts


def build_flat_opts(cookies_from_browser: bool = False) -> dict:
    """Opts de liet ke playlist ma khong tai noi dung nao.

    extract_flat lay danh sach video (id, tieu de, kenh) ma khong mo tung
    video, nen nhanh va khong ton bang thong. Cookie chi bat khi nguoi dung
    chu dong bat trong Cai dat, de doc playlist rieng tu.
    """
    opts = {
        "extract_flat": "in_playlist",
        "skip_download": True,
        "quiet": True,
        "no_warnings": True,
        # Chan tren de mot playlist hang nghin bai khong lam app cham hoac nang
        # hang doi. yt-dlp dung som sau khi du so nay, khong tai them trang.
        "playlistend": MAX_DANH_SACH,
    }
    if cookies_from_browser:
        opts["cookiesfrombrowser"] = ("chrome",)
    return opts


class YouTubeSource:
    def __init__(
        self,
        api_key: str,
        ffmpeg_dir: Path,
        js_runtimes: list[str] | None = None,
        deno_path: Path | None = None,
    ):
        self.api_key = api_key.strip()
        self.ffmpeg_dir = ffmpeg_dir
        self.js_runtimes = js_runtimes
        self.deno_path = deno_path
        self._youtube_client = None

    @property
    def _youtube(self):
        if self._youtube_client is None:
            self._youtube_client = _lay_build()(
                "youtube", "v3", developerKey=self.api_key
            )
        return self._youtube_client

    def search(self, query: str, limit: int = 8) -> list[SearchResult]:
        from googleapiclient.errors import HttpError

        if not self.api_key:
            raise SearchFailed("Nhập khóa YouTube Data API v3 trong Cài đặt → Tải nhạc để tìm theo tên.")
        try:
            return self._search_videos(query, limit)
        except HttpError as error:
            raise SearchFailed(_api_error_message(error)) from None

    def _search_videos(self, query: str, limit: int) -> list[SearchResult]:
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

    def list_playlist(
        self, url: str, cookies_from_browser: bool = False
    ) -> list[SearchResult]:
        # Nhan URL da dung dang (xem url_parse.url_danh_sach_tu_text), khong tu
        # ghep: mix RD... chi mo duoc qua link watch.
        yt_dlp = _lay_yt_dlp()
        try:
            with yt_dlp.YoutubeDL(build_flat_opts()) as ydl:
                info = ydl.extract_info(url, download=False)
        except yt_dlp.utils.DownloadError as error:
            message = str(error)
            needs_login = re.search(r"private|sign in|login|log in", message, re.IGNORECASE)
            if not cookies_from_browser or not needs_login or classify_error(message) == "bot_check":
                raise
            with yt_dlp.YoutubeDL(build_flat_opts(cookies_from_browser=True)) as ydl:
                info = ydl.extract_info(url, download=False)
        results = []
        da_thay = set()
        for entry in info.get("entries") or []:
            # Video da bi xoa hoac an thi yt-dlp tra None hoac thieu id.
            if not entry or not entry.get("id"):
                continue
            # Mix cua YouTube hay tra lap lai cung mot video o cac trang khi dat
            # playlistend (da gap 77 video trung trong 200 dau). Chi giu lan dau.
            if entry["id"] in da_thay:
                continue
            da_thay.add(entry["id"])
            results.append(
                SearchResult(
                    video_id=entry["id"],
                    title=entry.get("title") or "",
                    channel=entry.get("channel") or entry.get("uploader") or "",
                    duration_sec=int(entry.get("duration") or 0),
                    view_count=int(entry.get("view_count") or 0),
                )
            )
        return results

    @staticmethod
    def _don_staging(staging: Path, tmp_goc: Path) -> None:
        shutil.rmtree(staging, ignore_errors=True)
        # Chi xoa .tmp cha khi rong, khong dong vao thu muc cua worker song song khac.
        try:
            tmp_goc.rmdir()
        except OSError:
            pass

    def _try_download(
        self,
        video_id: str,
        client: str,
        music_dir: Path,
        covers_dir: Path,
        progress_hooks: list | None = None,
    ) -> DownloadResult:
        la_url_ngoai = video_id.startswith(("http://", "https://"))
        ma_luu = ma_video_nguon_ngoai(video_id) if la_url_ngoai else video_id
        url_tai = video_id if la_url_ngoai else f"https://www.youtube.com/watch?v={video_id}"
        client_dung = "" if la_url_ngoai else client

        tmp_goc = music_dir / ".tmp"
        # Moi video mot thu muc tam rieng: DownloadManager chay 2 worker song song,
        # dung chung .tmp se khien worker xong truoc xoa mat file dang tai cua worker kia.
        staging = tmp_goc / ma_luu
        shutil.rmtree(staging, ignore_errors=True)
        staging.mkdir(parents=True, exist_ok=True)
        outtmpl = staging / (f"{ma_luu}.%(ext)s" if la_url_ngoai else "%(id)s.%(ext)s")
        opts = build_ydl_opts(
            client_dung,
            outtmpl,
            self.ffmpeg_dir,
            getattr(self, "js_runtimes", None),
            progress_hooks,
            getattr(self, "deno_path", None),
        )

        try:
            with _lay_yt_dlp().YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url_tai, download=True)
        except Exception as exc:
            self._don_staging(staging, tmp_goc)
            message = str(exc)
            code = classify_error(message)
            if code == "proxy_error":
                message = "Không kết nối được YouTube qua proxy. Kiểm tra cấu hình proxy hoặc mạng."
            elif code == "ffmpeg_missing":
                message = "Không tìm thấy FFmpeg hoặc ffprobe để lưu âm thanh."
            raise DownloadFailed(ma_luu, code, message) from exc

        audio = next(staging.glob(f"{ma_luu}.m4a"), None) or next(
            staging.glob("*.m4a"), None
        )
        if audio is None:
            self._don_staging(staging, tmp_goc)
            raise DownloadFailed(ma_luu, "no_output_file", "khong tao ra file m4a")

        artist, title = normalize_title(
            info.get("title", ""), info.get("uploader", "") or info.get("channel", "")
        )
        artist_dir = music_dir / safe_filename(artist)
        artist_dir.mkdir(parents=True, exist_ok=True)
        final = artist_dir / f"{safe_filename(title)} [{ma_luu}].m4a"
        shutil.move(str(audio), final)

        cover = None
        for thumb in list(staging.glob(f"{ma_luu}.*")) + list(staging.iterdir()):
            if thumb.is_file() and thumb.suffix.lower() in {".jpg", ".webp", ".png"}:
                cover = covers_dir / f"{ma_luu}{thumb.suffix.lower()}"
                covers_dir.mkdir(parents=True, exist_ok=True)
                shutil.move(str(thumb), cover)
                break
        self._don_staging(staging, tmp_goc)

        return DownloadResult(
            video_id=ma_luu,
            title=title,
            artist=artist,
            duration_sec=int(info.get("duration") or 0),
            file_path=final,
            cover_path=cover,
        )

    def download(
        self,
        video_id: str,
        music_dir: Path,
        covers_dir: Path,
        clients: list[str],
        progress_hooks: list | None = None,
    ) -> DownloadResult:
        if video_id.startswith(("http://", "https://")):
            return self._try_download(
                video_id, "", music_dir, covers_dir, progress_hooks
            )
        last_error: DownloadFailed | None = None
        for client in clients:
            try:
                return self._try_download(
                    video_id, client, music_dir, covers_dir, progress_hooks
                )
            except DownloadFailed as exc:
                last_error = exc
                if exc.error_code in FATAL_ERRORS:
                    raise
        raise last_error
