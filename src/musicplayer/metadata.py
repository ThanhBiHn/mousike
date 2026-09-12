import re
import unicodedata

_JUNK = re.compile(
    r"(?i)\b(mv|m/v|official|audio|lyrics?|video|hd|full|4k|8k|visuali[sz]er)\b"
)
_CHANNEL_SUFFIX = re.compile(r"(?i)\s*(-\s*topic|official|vevo|music)\s*$")
_ILLEGAL = re.compile(r'[<>:"/\\|?*]')


def strip_accents(text: str) -> str:
    text = text.replace("đ", "d").replace("Đ", "D")
    decomposed = unicodedata.normalize("NFD", text)
    stripped = "".join(c for c in decomposed if unicodedata.category(c) != "Mn")
    return stripped.lower().strip()


def _drop_junk_brackets(text: str) -> str:
    def replace(match: re.Match) -> str:
        return "" if _JUNK.search(match.group(0)) else match.group(0)

    text = re.sub(r"\[[^\]]*\]", replace, text)
    text = re.sub(r"\([^)]*\)", replace, text)
    return text


def _clean_channel(channel: str) -> str:
    cleaned = _CHANNEL_SUFFIX.sub("", channel).strip()
    return cleaned or channel.strip()


def normalize_title(raw_title: str, channel: str) -> tuple[str, str]:
    text = _drop_junk_brackets(raw_title)
    text = text.split("|")[0]
    text = re.sub(r"\s+", " ", text).strip(" -–—")

    artist_from_channel = _clean_channel(channel)
    channel_key = strip_accents(artist_from_channel)

    parts = [p.strip() for p in re.split(r"\s+[-–—]\s+", text, maxsplit=1)]
    if len(parts) == 2 and all(parts):
        left, right = parts
        if strip_accents(left) == channel_key:
            return left, right
        if strip_accents(right) == channel_key:
            return right, left
        return left, right

    return artist_from_channel, text


def safe_filename(text: str) -> str:
    cleaned = _ILLEGAL.sub("", text)
    return re.sub(r"\s+", " ", cleaned).strip()[:120]
