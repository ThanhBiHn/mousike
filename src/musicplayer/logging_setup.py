import logging
import re
from logging.handlers import RotatingFileHandler

from musicplayer.paths import AppPaths

TEN_LOGGER_GOC = "musicplayer"

# Khoa Google API co dang AIza theo sau 35 ky tu.
_KHOA_API = re.compile(r"AIza[0-9A-Za-z_\-]{35}")
# Va truong hop khoa nam trong JSON hoac dict da in ra chuoi.
_TRUONG_KHOA = re.compile(
    r"(['\"]?youtube_api_key['\"]?\s*[:=]\s*['\"])([^'\"]*)(['\"])"
)


def loc_nhay_cam(text: str) -> str:
    """Xoa khoa API khoi chuoi truoc khi ghi log.

    Thiet ke tong yeu cau ghi "lenh yt-dlp day du", ma config chua khoa
    YouTube API. Ro ri vao log la ro ri vao mot file nam mai tren dia.
    """
    text = _TRUONG_KHOA.sub(r"\g<1>***\g<3>", text)
    return _KHOA_API.sub("***", text)


class _BoLoc(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = loc_nhay_cam(str(record.getMessage()))
        record.args = ()
        return True


def cai_dat_log(paths: AppPaths, muc: int = logging.INFO) -> None:
    """Cai dat ghi log ra logs/app.log. Goi nhieu lan cung khong nhan doi dong."""
    logger = logging.getLogger(TEN_LOGGER_GOC)
    logger.setLevel(muc)

    duong_dan = str(paths.log_path)
    for cu in list(logger.handlers):
        if getattr(cu, "baseFilename", None) == duong_dan:
            return

    paths.log_path.parent.mkdir(parents=True, exist_ok=True)
    tay_cam = RotatingFileHandler(
        duong_dan, maxBytes=1_000_000, backupCount=3, encoding="utf-8"
    )
    tay_cam.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    )
    tay_cam.addFilter(_BoLoc())
    logger.addHandler(tay_cam)
