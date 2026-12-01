import re
import shutil
from dataclasses import dataclass
from pathlib import Path

from musicplayer.metadata import normalize_title, safe_filename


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
    ("rate_limited", re.compile(r"(?i)429|too many requests")),
    ("bot_check", re.compile(r"(?i)not a bot|sign in to confirm")),
    ("age_restricted", re.compile(r"(?i)age.restricted|age.gate")),
    ("drm", re.compile(r"(?i)drm")),
    ("region_blocked", re.compile(r"(?i)not available in your country")),
    ("format_unavailable", re.compile(r"(?i)requested format is not available")),
]

# Loi khong the cuu bang cach doi client, thu tiep chi ton thoi gian.
FATAL_ERRORS = {"age_restricted", "region_blocked", "drm"}

DEFAULT_JS_RUNTIMES = ("node", "deno", "bun")


@dataclass(frozen=True)
class SearchResult:
    video_id: str
    title: str
    channel: str
    duration_sec: int
    view_count: int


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
    return {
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
        "extractor_args": {"youtube": {"player_client": [client]}},
        "postprocessors": [
            {"key": "FFmpegExtractAudio", "preferredcodec": "m4a"},
            {"key": "FFmpegMetadata"},
        ],
    }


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
        self.api_key = api_key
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
        with _lay_yt_dlp().YoutubeDL(build_flat_opts(cookies_from_browser)) as ydl:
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
        tmp_goc = music_dir / ".tmp"
        # Moi video mot thu muc tam rieng: DownloadManager chay 2 worker song song,
        # dung chung .tmp se khien worker xong truoc xoa mat file dang tai cua worker kia.
        staging = tmp_goc / video_id
        shutil.rmtree(staging, ignore_errors=True)
        staging.mkdir(parents=True, exist_ok=True)
        outtmpl = staging / "%(id)s.%(ext)s"
        opts = build_ydl_opts(
            client,
            outtmpl,
            self.ffmpeg_dir,
            getattr(self, "js_runtimes", None),
            progress_hooks,
            getattr(self, "deno_path", None),
        )

        try:
            with _lay_yt_dlp().YoutubeDL(opts) as ydl:
                info = ydl.extract_info(
                    f"https://www.youtube.com/watch?v={video_id}", download=True
                )
        except Exception as exc:
            self._don_staging(staging, tmp_goc)
            raise DownloadFailed(video_id, classify_error(str(exc)), str(exc)) from exc

        audio = next(staging.glob(f"{video_id}.m4a"), None)
        if audio is None:
            self._don_staging(staging, tmp_goc)
            raise DownloadFailed(video_id, "no_output_file", "khong tao ra file m4a")

        artist, title = normalize_title(info.get("title", ""), info.get("uploader", ""))
        artist_dir = music_dir / safe_filename(artist)
        artist_dir.mkdir(parents=True, exist_ok=True)
        final = artist_dir / f"{safe_filename(title)} [{video_id}].m4a"
        shutil.move(str(audio), final)

        cover = None
        for thumb in staging.glob(f"{video_id}.*"):
            if thumb.suffix.lower() in {".jpg", ".webp", ".png"}:
                cover = covers_dir / f"{video_id}{thumb.suffix.lower()}"
                covers_dir.mkdir(parents=True, exist_ok=True)
                shutil.move(str(thumb), cover)
                break
        self._don_staging(staging, tmp_goc)

        return DownloadResult(
            video_id=video_id,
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
