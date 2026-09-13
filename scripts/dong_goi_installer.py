"""Dung dist/MousikeSetup.exe tu ban da dong goi trong dist/Mousike.

Chay scripts/build.py truoc. Script nay KHONG tu goi build.py: no dong goi
dung ban dist dang nam do - ban ma check_build.py vua kiem xong.

Viec chinh khong phai goi ISCC ma la LOC: dist/Mousike la ban portable, co
data/ va music/ nam canh exe. data/config.json chua khoa YouTube API va token
cua tien ich Chrome. Dong goi nham hai thu muc do la phat tan ca hai, va app
cai vao may moi lai chay o che do portable trong thu muc chuong trinh - noi
no khong duoc phep ghi.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

GOC = Path(__file__).parent.parent
NGUON = GOC / "dist" / "Mousike"
TRUNG_GIAN = GOC / "build" / "installer-staging"
ISS = GOC / "installer" / "mousike.iss"
ICON = GOC / "build" / "mousike.ico"
RA = GOC / "dist"

# Nhung thu KHONG duoc co trong ban cai.
THU_MUC_LOAI = ("data", "music")
FILE_LOAI = ("Tao loi tat.bat",)

NOI_CO_ISCC = (
    Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Inno Setup 6" / "ISCC.exe",
    Path(r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe"),
    Path(r"C:\Program Files\Inno Setup 6\ISCC.exe"),
)


def tim_iscc() -> Path:
    for duong in NOI_CO_ISCC:
        if duong.is_file():
            return duong
    tren_path = shutil.which("ISCC")
    if tren_path:
        return Path(tren_path)
    raise SystemExit(
        "Khong tim thay ISCC.exe. Cai Inno Setup:\n"
        "    winget install JRSoftware.InnoSetup"
    )


def kiem_nguon() -> None:
    if not (NGUON / "Mousike.exe").is_file():
        raise SystemExit(
            f"Khong thay {NGUON / 'Mousike.exe'}.\n"
            "Chay truoc: .venv\\Scripts\\python.exe scripts/build.py"
        )
    if not ICON.is_file():
        raise SystemExit(
            f"Khong thay {ICON}.\n"
            "Chay truoc: .venv\\Scripts\\python.exe scripts/sinh_icon.py"
        )


def chep_loc() -> None:
    """Chep dist/Mousike sang thu muc trung gian, tru data/, music/ va file .bat.

    Dung robocopy /MIR chu khong phai shutil.copytree: /MIR xoa luon nhung gi
    con sot lai tu lan dung truoc, nen khong bao gio dong goi nham mot file da
    bi go khoi ban build.
    """
    lenh = [
        "robocopy",
        str(NGUON),
        str(TRUNG_GIAN),
        "/MIR",
        "/XD",
        *THU_MUC_LOAI,
        "/XF",
        *FILE_LOAI,
        "/NFL",
        "/NDL",
        "/NJH",
        "/NJS",
        "/NP",
    ]
    ket_qua = subprocess.run(lenh)
    # robocopy tra 0-7 la thanh cong (0 = khong co gi doi, 1 = da chep...),
    # tu 8 tro len moi la loi that. Kiem == 0 la hieu sai va se bao loi gia.
    if ket_qua.returncode >= 8:
        raise SystemExit(f"robocopy that bai, ma {ket_qua.returncode}")


def kiem_trung_gian() -> None:
    """Chot chan cuoi cung truoc khi nen.

    Loc sai thi khoa API va token di thang vao file cai dat roi di ra ngoai.
    Kiem lai bang mat thuong o day re hon nhieu so voi phat hien sau khi da gui
    file cho ai do.
    """
    thieu = [t for t in ("Mousike.exe", "_internal") if not (TRUNG_GIAN / t).exists()]
    if thieu:
        raise SystemExit(f"Thu muc trung gian thieu: {', '.join(thieu)}")

    thua = [t for t in THU_MUC_LOAI + FILE_LOAI if (TRUNG_GIAN / t).exists()]
    if thua:
        raise SystemExit(
            "Thu muc trung gian con nhung thu phai loai: " + ", ".join(thua)
        )


def goi_iscc(iscc: Path, phien_ban: str) -> None:
    lenh = [
        str(iscc),
        f"/DPhienBan={phien_ban}",
        f"/DThuMucNguon={TRUNG_GIAN}",
        f"/DThuMucRa={RA}",
        f"/DFileIcon={ICON}",
        str(ISS),
    ]
    ket_qua = subprocess.run(lenh)
    if ket_qua.returncode != 0:
        raise SystemExit(f"ISCC that bai, ma {ket_qua.returncode}")


def main() -> int:
    phien_ban = sys.argv[1] if len(sys.argv) > 1 else "1.0.0"
    iscc = tim_iscc()
    print(f"ISCC: {iscc}")

    kiem_nguon()
    print(f"Chep loc {NGUON} -> {TRUNG_GIAN} (bo {', '.join(THU_MUC_LOAI)})")
    chep_loc()
    kiem_trung_gian()

    goi_iscc(iscc, phien_ban)

    ban_cai = RA / "MousikeSetup.exe"
    mb = ban_cai.stat().st_size / 1024 / 1024
    print(f"\nXong: {ban_cai} ({mb:.0f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
