"""Kiem tra va cap nhat ung dung Mousike ngay ben trong app.

Ho tro hai kieu dong goi tren Windows:
1. Ban cai dat (Inno Setup - MousikeSetup.exe): tai trinh cai moi va chay im
   lang voi /VERYSILENT /CLOSEAPPLICATIONS /RESTARTAPPLICATIONS. Du lieu nguoi
   dung nam trong %APPDATA%\\Mousike nen duoc giu nguyen 100%.
2. Ban portable (Mousike-x.y.z-portable.zip): giai nen ra thu muc tam, ghi
   script .cmd doi app thoat roi dung robocopy cap nhat toan bo ma/thu vien
   nhung BO QUA thu muc data/ va music/, sau do tu mo lai Mousike.exe.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from musicplayer import PHIEN_BAN

REPO_MAC_DINH = "hungntv210/mousike"
_RE_SO = re.compile(r"\d+")


class LoiCapNhat(RuntimeError):
    """Loi co thong diep ro rang de hien cho nguoi dung khi kiem tra/cap nhat."""


@dataclass(frozen=True)
class ThongTinCapNhat:
    phien_ban: str
    ten_ban: str
    ghi_chu: str
    url_trang: str
    url_setup: str = ""
    url_api_setup: str = ""
    ten_file_setup: str = ""
    url_portable: str = ""
    url_api_portable: str = ""
    ten_file_portable: str = ""


def tach_phien_ban(chuoi: str) -> tuple[int, ...]:
    """Chuyen chuoi phien ban (vd 'v1.3.0' hay '1.12.2') thanh tuple so nguyen."""
    chu = (chuoi or "").strip().lstrip("vV")
    # Bo phan hau to -alpha/-rc de so sanh phan chinh truoc.
    phan_chinh = chu.split("-", 1)[0]
    cac_so = [int(x) for x in _RE_SO.findall(phan_chinh)]
    return tuple(cac_so) if cac_so else (0,)


def co_ban_moi_hon(hien_tai: str, moi: str) -> bool:
    a = tach_phien_ban(hien_tai)
    b = tach_phien_ban(moi)
    do_dai = max(len(a), len(b))
    a_du = a + (0,) * (do_dai - len(a))
    b_du = b + (0,) * (do_dai - len(b))
    return b_du > a_du


def phan_tich_release(
    du_lieu: dict, phien_ban_hien_tai: str = PHIEN_BAN
) -> ThongTinCapNhat | None:
    """Phan tich JSON tu GitHub Releases API. Tra None neu khong co ban moi hon."""
    tag = str(du_lieu.get("tag_name") or "").strip()
    if not tag or not co_ban_moi_hon(phien_ban_hien_tai, tag):
        return None

    url_setup = ""
    url_api_setup = ""
    ten_setup = ""
    url_portable = ""
    url_api_portable = ""
    ten_portable = ""

    for asset in du_lieu.get("assets") or []:
        ten = str(asset.get("name") or "")
        ten_thuong = ten.lower()
        dl_url = str(asset.get("browser_download_url") or "")
        api_url = str(asset.get("url") or "")
        if ten_thuong.endswith(".exe") and not url_setup:
            url_setup = dl_url
            url_api_setup = api_url
            ten_setup = ten
        elif ten_thuong.endswith(".zip") and not url_portable:
            url_portable = dl_url
            url_api_portable = api_url
            ten_portable = ten

    phien_ban_sach = tag.lstrip("vV")
    return ThongTinCapNhat(
        phien_ban=phien_ban_sach,
        ten_ban=str(du_lieu.get("name") or f"Mousike {tag}"),
        ghi_chu=str(du_lieu.get("body") or "").strip(),
        url_trang=str(du_lieu.get("html_url") or ""),
        url_setup=url_setup,
        url_api_setup=url_api_setup,
        ten_file_setup=ten_setup,
        url_portable=url_portable,
        url_api_portable=url_api_portable,
        ten_file_portable=ten_portable,
    )


def kiem_tra_cap_nhat(
    phien_ban_hien_tai: str = PHIEN_BAN,
    repo: str = REPO_MAC_DINH,
    token: str = "",
    timeout: float = 8.0,
) -> ThongTinCapNhat | None:
    """Hoi GitHub Releases API xem co phien ban moi hon phien_ban_hien_tai khong."""
    url = f"https://api.github.com/repos/{repo}/releases/latest"
    headers = {
        "User-Agent": f"Mousike/{phien_ban_hien_tai}",
        "Accept": "application/vnd.github+json",
    }
    token_sach = (token or "").strip()
    if token_sach:
        headers["Authorization"] = f"Bearer {token_sach}"

    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            du_lieu = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise LoiCapNhat(
                "Không tìm thấy bản phát hành (nếu kho GitHub đang ở chế độ riêng tư, "
                "hãy dán GitHub token ở dưới hoặc chuyển kho sang công khai)."
            ) from exc
        if exc.code in (401, 403):
            raise LoiCapNhat(
                "Token GitHub không hợp lệ hoặc đã đạt giới hạn truy cập."
            ) from exc
        raise LoiCapNhat(f"Lỗi máy chủ GitHub (HTTP {exc.code}).") from exc
    except Exception as exc:
        raise LoiCapNhat(f"Không kết nối được tới GitHub: {exc}") from exc

    return phan_tich_release(du_lieu, phien_ban_hien_tai)


def la_ban_cai_dat(thu_muc_app: Path) -> bool:
    """Kiem tra xem thu muc chay hien tai co phai ban cai bang Inno Setup khong."""
    goc = Path(thu_muc_app)
    return (goc / "unins000.exe").is_file() or (goc / "unins001.exe").is_file()


def tai_tep_cap_nhat(
    url: str,
    dich: Path,
    token: str = "",
    bao_tien_trinh: Callable[[int, int], None] | None = None,
    timeout: float = 120.0,
    la_api_asset: bool = False,
) -> Path:
    """Tai file cap nhat theo luong, ghi vao file .part roi doi ten nguyen tu."""
    headers = {"User-Agent": f"Mousike/{PHIEN_BAN}"}
    token_sach = (token or "").strip()
    if token_sach:
        headers["Authorization"] = f"Bearer {token_sach}"
    if la_api_asset:
        headers["Accept"] = "application/octet-stream"

    dich.parent.mkdir(parents=True, exist_ok=True)
    tam = dich.with_suffix(dich.suffix + ".part")

    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            tong_header = resp.headers.get("Content-Length")
            tong = int(tong_header) if tong_header and tong_header.isdigit() else 0
            da_tai = 0
            with tam.open("wb") as f:
                while True:
                    khuc = resp.read(65536)
                    if not khuc:
                        break
                    f.write(khuc)
                    da_tai += len(khuc)
                    if bao_tien_trinh is not None:
                        bao_tien_trinh(da_tai, tong)
        tam.replace(dich)
        return dich
    except Exception as exc:
        tam.unlink(missing_ok=True)
        raise LoiCapNhat(f"Tải file cập nhật thất bại: {exc}") from exc


def tao_script_cap_nhat_portable(
    thu_muc_app: Path,
    thu_muc_giai_nen: Path,
    pid_cho: int,
    ten_exe: str = "Mousike.exe",
) -> str:
    """Tao noi dung file .cmd cap nhat ban portable giu nguyen data/ va music/."""
    nguon = str(thu_muc_giai_nen)
    dich = str(thu_muc_app)
    return (
        "@echo off\r\n"
        "setlocal\r\n"
        f"set PID={int(pid_cho)}\r\n"
        ":waitloop\r\n"
        'tasklist /FI "PID eq %PID%" 2>NUL | find /I "%PID%" >NUL\r\n'
        "if not errorlevel 1 (\r\n"
        "  timeout /t 1 /nobreak >NUL\r\n"
        "  goto waitloop\r\n"
        ")\r\n"
        f'robocopy "{nguon}" "{dich}" /E /XD data music /XF config.json /R:3 /W:1 >NUL\r\n'
        f'rmdir /S /Q "{nguon}" >NUL 2>&1\r\n'
        f'start "" "{dich}\\{ten_exe}"\r\n'
        '(goto) 2>nul & del "%~f0"\r\n'
    )


def _tim_thu_muc_chua_exe(thu_muc_giai_nen: Path, ten_exe: str = "Mousike.exe") -> Path:
    if (thu_muc_giai_nen / ten_exe).is_file():
        return thu_muc_giai_nen
    for con in thu_muc_giai_nen.iterdir():
        if con.is_dir() and (con / ten_exe).is_file():
            return con
    return thu_muc_giai_nen


def khoi_chay_cap_nhat_windows(
    thong_tin: ThongTinCapNhat,
    thu_muc_app: Path,
    token: str = "",
    bao_tien_trinh: Callable[[int, int], None] | None = None,
) -> str:
    """Tai va khoi chay quy trinh cap nhat truc tiep tren Windows.

    Tra ve "ok" khi da khoi chay trinh cap nhat thanh cong va ung dung nen
    thoat de qua trinh thay the file dien ra.
    """
    if sys.platform != "win32":
        raise LoiCapNhat(
            "Tự động cài cập nhật chỉ hỗ trợ trên Windows. "
            "Hãy tải bản mới trực tiếp từ trang GitHub Releases."
        )

    thu_muc_tam = Path(tempfile.gettempdir()) / f"mousike_update_{thong_tin.phien_ban}"
    shutil.rmtree(thu_muc_tam, ignore_errors=True)
    thu_muc_tam.mkdir(parents=True, exist_ok=True)

    dung_token = bool((token or "").strip())
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)

    if la_ban_cai_dat(thu_muc_app) and (thong_tin.url_setup or thong_tin.url_api_setup):
        la_api = dung_token and bool(thong_tin.url_api_setup)
        url = thong_tin.url_api_setup if la_api else thong_tin.url_setup
        ten_file = thong_tin.ten_file_setup or "MousikeSetup.exe"
        tep_setup = tai_tep_cap_nhat(
            url,
            thu_muc_tam / ten_file,
            token=token,
            bao_tien_trinh=bao_tien_trinh,
            la_api_asset=la_api,
        )
        subprocess.Popen(
            [
                str(tep_setup),
                "/VERYSILENT",
                "/SUPPRESSMSGBOXES",
                "/NORESTART",
                "/CLOSEAPPLICATIONS",
                "/RESTARTAPPLICATIONS",
            ],
            close_fds=True,
        )
        return "ok"

    if thong_tin.url_portable or thong_tin.url_api_portable:
        la_api = dung_token and bool(thong_tin.url_api_portable)
        url = thong_tin.url_api_portable if la_api else thong_tin.url_portable
        ten_file = thong_tin.ten_file_portable or f"Mousike-{thong_tin.phien_ban}-portable.zip"
        tep_zip = tai_tep_cap_nhat(
            url,
            thu_muc_tam / ten_file,
            token=token,
            bao_tien_trinh=bao_tien_trinh,
            la_api_asset=la_api,
        )
        thu_muc_giai_nen = thu_muc_tam / "extracted"
        with zipfile.ZipFile(tep_zip, "r") as zf:
            zf.extractall(thu_muc_giai_nen)
        nguon = _tim_thu_muc_chua_exe(thu_muc_giai_nen)
        noi_dung_cmd = tao_script_cap_nhat_portable(
            thu_muc_app, nguon, os.getpid()
        )
        tep_cmd = thu_muc_tam / "apply_update.cmd"
        tep_cmd.write_text(noi_dung_cmd, encoding="utf-8")
        subprocess.Popen(
            ["cmd", "/c", str(tep_cmd)],
            creationflags=flags,
            close_fds=True,
        )
        return "ok"

    raise LoiCapNhat("Bản phát hành mới chưa có tệp cài đặt Windows phù hợp.")
