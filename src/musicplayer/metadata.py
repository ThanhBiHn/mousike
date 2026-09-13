import re
import unicodedata

_JUNK = re.compile(
    r"(?i)\b(mv|m/v|official|audio|lyrics?|video|hd|full|4k|8k|visuali[sz]er)\b"
)
_CHANNEL_SUFFIX = re.compile(r"(?i)\s*(-\s*topic|official|vevo|music)\s*$")
_ILLEGAL = re.compile(r'[<>:"/\\|?*]')
# Phan ghi ten khach moi, nam trong ngoac o CUOI mot ve.
_KHACH_MOI = re.compile(r"(?i)\s*(\((?:feat|ft|with)\.?\s[^)]*\))\s*$")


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


def _tu_khoa(text: str) -> set:
    """Tap hop tu cua mot chuoi, da bo dau va bo ky tu khong phai chu so.

    So bang TAP HOP TU chu khong bang chuoi con: "ta" nam trong "tuyen" neu so
    chuoi con tho, va ham se tuong ten kenh la nghe si roi dao nguoc vo co.
    """
    return {t for t in re.split(r"[^a-z0-9]+", strip_accents(text)) if t}


def _do_trung_kenh(phan: str, tu_kenh: set) -> int:
    return len(_tu_khoa(phan) & tu_kenh)


def _tach_khach_moi(nghe_si: str, ten_bai: str) -> tuple[str, str]:
    """Chuyen phan "(ft. ...)" tu ve nghe si sang ve ten bai.

    Nghe si la "MCK", khong phai "MCK (ft. RPT ORIJINN & THANHDRAW)". De nguyen
    thi thu muc nhac tach MCK thanh hai cho khac nhau, va loc theo nghe si
    khong gom duoc cac bai cua cung mot nguoi.

    Chi chuyen khi phan do nam o ve NGHE SI. O ve ten bai thi no dung cho roi.
    """
    khop = _KHACH_MOI.search(nghe_si)
    if khop is None:
        return nghe_si, ten_bai
    con_lai = nghe_si[: khop.start()].strip()
    if not con_lai:
        return nghe_si, ten_bai
    return con_lai, f"{ten_bai} {khop.group(1)}".strip()


def normalize_title(raw_title: str, channel: str) -> tuple[str, str]:
    text = _drop_junk_brackets(raw_title)
    text = text.split("|")[0]
    text = re.sub(r"\s+", " ", text).strip(" -–—")

    artist_from_channel = _clean_channel(channel)
    tu_kenh = _tu_khoa(artist_from_channel)

    parts = [p.strip() for p in re.split(r"\s+[-–—]\s+", text, maxsplit=1)]
    if len(parts) == 2 and all(parts):
        left, right = parts
        # Ben nao trung voi ten kenh NHIEU tu hon thi ben do la nghe si.
        #
        # Khong so khop chinh xac: ten kenh hiem khi trung khit ten nghe si
        # trong tieu de. "MCK // Nger" chua "MCK" nhung khong bang no, va phep
        # so khop chinh xac truot roi roi ve gia dinh "Nghe si - Ten bai" -
        # sai voi nhac Viet von hay dat nguoc thanh "Ten bai - Nghe si".
        #
        # Khong dung phep bao ham mot chieu: ben nghe si co the dai hon ten
        # kenh vi cho ten khach moi, nhu "MCK (ft. RPT ORIJINN & THANHDRAW)".
        trai, phai = _do_trung_kenh(left, tu_kenh), _do_trung_kenh(right, tu_kenh)
        if phai > trai:
            return _tach_khach_moi(right, left)
        # Hoa nhau - ke ca hoa 0 - thi giu quy uoc pho bien "Nghe si - Ten bai".
        return _tach_khach_moi(left, right)

    return artist_from_channel, text


def safe_filename(text: str) -> str:
    cleaned = _ILLEGAL.sub("", text)
    return re.sub(r"\s+", " ", cleaned).strip()[:120]
