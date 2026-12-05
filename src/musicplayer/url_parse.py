import hashlib
import re
from urllib.parse import parse_qs, urlparse

# Video ID cua YouTube luon dai dung 11 ky tu.
_ID = r"[A-Za-z0-9_\-]{11}"

_MAU = [
    # youtube.com/watch?v=ID va music.youtube.com/watch?v=ID
    re.compile(
        rf"(?:https?://)?(?:www\.|m\.|music\.)?youtube\.com/watch\?[^\s]*?v=({_ID})"
    ),
    # youtu.be/ID
    re.compile(rf"(?:https?://)?youtu\.be/({_ID})"),
    # youtube.com/shorts/ID
    re.compile(
        rf"(?:https?://)?(?:www\.|m\.|music\.)?youtube\.com/shorts/({_ID})"
    ),
]


def video_id_tu_url(text: str) -> str | None:
    """Boc video ID tu mot URL YouTube, hoac tu doan van co chua URL.

    Mot cho duy nhat trong ca du an lam viec nay: extension gui nguyen URL
    chu khong tu boc, nen ca clipboard lan LocalServer deu di qua day. Test
    mot lan, dung hai noi - va phan JavaScript khong con logic nao dang test.
    """
    if not text:
        return None
    for mau in _MAU:
        khop = mau.search(text)
        if khop:
            return khop.group(1)
    return None


# Playlist co the dai khac nhau (PL, OLAK5uy, RD...), nen khong ghim do dai.
_MAU_PLAYLIST = re.compile(
    r"(?:https?://)?(?:www\.|m\.|music\.)?youtube\.com/playlist\?[^\s]*?list=([A-Za-z0-9_\-]+)"
)


def playlist_id_tu_url(text: str) -> str | None:
    """Boc playlist ID tu link youtube.com/playlist?list=...

    Link watch?v=...&list=... KHONG tinh la playlist: nguoi dung dan no la
    muon mot bai, va ham video_id_tu_url da xu ly. Chi nhan dang /playlist.
    """
    if not text:
        return None
    khop = _MAU_PLAYLIST.search(text)
    return khop.group(1) if khop else None


def _tham_so_watch_co_list(text: str) -> tuple[str, str] | None:
    """Boc (video_id, list_id) tu link watch co ca hai. Khong phu thuoc thu tu tham so."""
    khop = re.search(r"(?:https?://)?(?:www\.|m\.|music\.)?youtube\.com/watch\?[^\s]+", text)
    if not khop:
        return None
    tham_so = parse_qs(urlparse(khop.group(0)).query)
    vid = (tham_so.get("v") or [""])[0]
    ma = (tham_so.get("list") or [""])[0]
    if re.fullmatch(_ID, vid) and re.fullmatch(r"[A-Za-z0-9_\-]+", ma):
        return vid, ma
    return None


def url_danh_sach_tu_text(text: str) -> str | None:
    """Tra ve URL de yt-dlp liet ke ca danh sach, hoac None neu khong phai danh sach.

    Dan link watch co list= thi nguoi dung muon ca danh sach (vd mix), khong
    phai mot bai. Ham nay la noi quyet dinh dieu do, con video_id_tu_url van
    tra mot bai cho cac duong khac (clipboard, extension).

    Mix tu dong cua YouTube (list=RD...) khong mo duoc qua /playlist?list=,
    chi mo duoc qua /watch?v=...&list=... nen link watch phai giu nguyen dang.
    """
    if not text:
        return None
    watch = _tham_so_watch_co_list(text)
    if watch is not None:
        vid, ma = watch
        return f"https://www.youtube.com/watch?v={vid}&list={ma}"
    ma = playlist_id_tu_url(text)
    if ma:
        return f"https://www.youtube.com/playlist?list={ma}"
    return None


_MAU_NGUON_NGOAI = re.compile(
    r"(https?://(?:(?:www\.|m\.|on\.)?soundcloud\.com/[^\s]+|"
    r"(?:[A-Za-z0-9\-]+\.)?bandcamp\.com/(?:track|album)/[^\s]+|"
    r"(?:www\.|m\.|vt\.)?tiktok\.com/[^\s]+|"
    r"(?:www\.|m\.)?bilibili\.com/video/[^\s]+|"
    r"b23\.tv/[^\s]+))",
    re.IGNORECASE,
)


def url_nguon_ngoai_tu_text(text: str) -> str | None:
    """Boc URL nhac/video tu cac nen tang duoc yt-dlp ho tro ngoai YouTube."""
    if not text:
        return None
    khop = _MAU_NGUON_NGOAI.search(text)
    if not khop:
        return None
    url = khop.group(1).rstrip(".,;!?)]\"'")
    parsed = urlparse(url)
    if not parsed.path.strip("/"):
        return None
    return url


def ma_video_nguon_ngoai(url: str) -> str:
    """Sinh ma ngan on dinh tu URL nguon ngoai de dat ten file va chong trung."""
    return f"ext_{hashlib.sha1(url.strip().encode('utf-8')).hexdigest()[:10]}"
