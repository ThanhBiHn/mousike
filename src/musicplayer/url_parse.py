import re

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
