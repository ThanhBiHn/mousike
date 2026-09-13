import io
import json
import logging
import re
import shutil
import urllib.request
import zipfile
from pathlib import Path

from musicplayer.paths import AppPaths

log = logging.getLogger("musicplayer.ytdlp_update")

PYPI_JSON = "https://pypi.org/pypi/yt-dlp/json"
_PHIEN_BAN = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
_TRONG_VERSION_PY = re.compile(r"__version__\s*=\s*['\"]([^'\"]+)['\"]")


def _tai_bytes(url: str, timeout: int) -> bytes:
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.read()


def tach_phien_ban(chuoi: str) -> tuple | None:
    """Doi '2026.08.19' thanh (2026, 8, 19). Chuoi la tra None - khong doan."""
    if not chuoi:
        return None
    khop = _PHIEN_BAN.match(chuoi.strip())
    if khop is None:
        return None
    return tuple(int(g) for g in khop.groups())


def can_cap_nhat(dang_chay: str, moi_nhat: str | None) -> bool:
    a = tach_phien_ban(dang_chay)
    b = tach_phien_ban(moi_nhat or "")
    if a is None or b is None:
        return False
    return b > a


def ban_dang_chay() -> str:
    """Phien ban yt-dlp DANG NAP trong bo nho.

    Ham nay co import yt_dlp, nen KHONG duoc goi tu __main__.py truoc luc
    chen sys.path. Dung phien_ban_ban_dong_goi() o do.
    """
    import yt_dlp.version

    return yt_dlp.version.__version__


def phien_ban_ban_dong_goi() -> str | None:
    """Doc phien ban cua ban yt-dlp dong goi ma KHONG import no.

    find_spec chi tim cho file, khong chay module. Import vao day se lam
    sys.modules['yt_dlp'] tro vao ban dong goi, va luc do chen sys.path
    khong con tac dung - tu pha dung tinh nang cap nhat.
    """
    import importlib.util

    try:
        spec = importlib.util.find_spec("yt_dlp")
    except Exception:
        return None
    if spec is None or not spec.origin:
        return None
    tep = Path(spec.origin).parent / "version.py"
    if not tep.exists():
        return None
    khop = _TRONG_VERSION_PY.search(tep.read_text(encoding="utf-8", errors="replace"))
    return khop.group(1) if khop else None


def phien_ban_da_tai(paths: AppPaths) -> str | None:
    """Doc phien ban trong data/ytdlp bang cach QUET CHU, khong import."""
    tep = paths.ytdlp_dir / "yt_dlp" / "version.py"
    if not tep.exists():
        return None
    khop = _TRONG_VERSION_PY.search(tep.read_text(encoding="utf-8", errors="replace"))
    return khop.group(1) if khop else None


def ban_moi_nhat_tren_pypi(timeout: int = 10) -> str | None:
    try:
        du_lieu = json.loads(_tai_bytes(PYPI_JSON, timeout))
        return du_lieu["info"]["version"]
    except Exception as exc:
        log.info("Khong hoi duoc PyPI: %s", exc)
        return None


def _url_wheel(phien_ban: str, timeout: int) -> str | None:
    try:
        du_lieu = json.loads(_tai_bytes(PYPI_JSON, timeout))
        for tep in du_lieu["releases"].get(phien_ban, []):
            if tep["filename"].endswith(".whl"):
                return tep["url"]
    except Exception as exc:
        log.info("Khong tim duoc wheel cho %s: %s", phien_ban, exc)
    return None


def tai_ban_moi(paths: AppPaths, phien_ban: str, timeout: int = 60) -> bool:
    """Tai wheel roi giai nen vao data/ytdlp.

    Khong dung pip: app dong bang khong co pip. Wheel von chi la mot file zip
    nen giai nen thang ra la co ngay mot cay yt_dlp dung duoc.
    """
    url = _url_wheel(phien_ban, timeout)
    if url is None:
        return False
    try:
        tho = _tai_bytes(url, timeout)
        dich = paths.ytdlp_dir
        tam = dich.parent / (dich.name + ".tam")
        shutil.rmtree(tam, ignore_errors=True)
        tam.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(io.BytesIO(tho)) as z:
            z.extractall(tam)
        # Giai nen ra thu muc tam roi moi hoan doi: dut mang giua chung se de
        # lai mot cay yt_dlp do dang ma lan sau app van co nap.
        shutil.rmtree(dich, ignore_errors=True)
        tam.rename(dich)
        log.info("Da tai yt-dlp %s vao %s", phien_ban, dich)
        return True
    except Exception as exc:
        log.warning("Tai yt-dlp %s that bai: %s", phien_ban, exc)
        return False


def kiem_va_cap_nhat(paths: AppPaths) -> str | None:
    """Chay o luong nen luc khoi dong. Tra ve phien ban vua tai, hoac None.

    Mot lan kiem that bai khong bao gio duoc lam app khong mo duoc.
    """
    try:
        hien_co = phien_ban_da_tai(paths) or phien_ban_ban_dong_goi() or ""
        moi_nhat = ban_moi_nhat_tren_pypi()
        if not can_cap_nhat(hien_co, moi_nhat):
            return None
        if tai_ban_moi(paths, moi_nhat):
            return moi_nhat
    except Exception as exc:
        log.warning("Kiem cap nhat yt-dlp that bai: %s", exc)
    return None
