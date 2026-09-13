"""Build ban portable.

Tu chay ban va nodriver truoc khi build: PyInstaller dong bang tu
site-packages nen ban va di theo, NHUNG chi khi no da duoc ap tu truoc.
Khong trong cho tri nho.
"""

import shutil
import subprocess
import sys
from pathlib import Path

GOC = Path(__file__).parent.parent

CAN_CO = [
    Path("deno.exe"),
    Path("ffmpeg") / "ffmpeg.exe",
    # ffprobe: yt-dlp goi no voi moi video co chuong. Xem muc 3.2 cua spec
    # 2026-09-13-phan-phoi-design.md.
    Path("ffmpeg") / "ffprobe.exe",
    Path("extension") / "manifest.json",
]


def chay(lenh: list[str], ten: str) -> bool:
    print(f"\n=== {ten} ===")
    ket_qua = subprocess.run(lenh, cwd=GOC)
    if ket_qua.returncode != 0:
        print(f"{ten}: THAT BAI (ma {ket_qua.returncode})")
        return False
    return True


def dang_chay() -> list:
    """Ban dong goi dang chay se giu file trong dist/ va lam build hong.

    Loi that PyInstaller nem ra la PermissionError WinError 32 ve
    data/logs/app.log - chang chi vao dau ca. Bat o day de bao cho ro.
    """
    import subprocess

    try:
        ra = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq Mousike.exe", "/NH"],
            capture_output=True,
            text=True,
        ).stdout
    except OSError:
        return []
    return [d for d in ra.splitlines() if "Mousike.exe" in d]


def main() -> int:
    if dang_chay():
        print("Mousike.exe dang chay - dong no lai roi build.")
        print("Khong dong thi PyInstaller bao PermissionError ve app.log.")
        return 1

    thieu = [t for t in CAN_CO if not (GOC / t).exists()]
    if thieu:
        for t in thieu:
            print(f"Thieu: {t}")
        print("\nXem Task 3 cua ke hoach 3c.")
        return 1

    if not chay(
        [sys.executable, str(GOC / "scripts" / "fix_nodriver_encoding.py")],
        "Va nodriver truoc khi build",
    ):
        return 1

    for thu_muc in ("build", "dist"):
        shutil.rmtree(GOC / thu_muc, ignore_errors=True)

    # Sinh icon SAU khi xoa build/, vi no ghi vao do. Phai chay o tien trinh
    # rieng: ve icon can QApplication, ma file .spec cua PyInstaller thi khong
    # co - no duoc exec truoc khi bat ky Qt nao khoi dong.
    if not chay(
        [sys.executable, str(GOC / "scripts" / "sinh_icon.py")],
        "Sinh icon cho exe",
    ):
        return 1

    if not chay(
        [sys.executable, "-m", "PyInstaller", "--noconfirm", "musicplayer.spec"],
        "PyInstaller",
    ):
        return 1

    ra = GOC / "dist" / "Mousike"

    # PyInstaller do datas vao _internal/. File tao loi tat phai nam CANH exe
    # thi nguoi dung moi thay va bam duoc.
    shutil.copy2(GOC / "Tao loi tat.bat", ra / "Tao loi tat.bat")

    # resolve_paths lay su ton tai cua data/ lam dau hieu che do portable.
    # Goi khong co san data/ thi lan chay dau tien am tham roi ve %APPDATA%,
    # va thu muc music/ nguoi dung chep theo ben canh exe thanh vo hinh.
    # Da do that: ban dau khong co buoc nay va no dung y nhu vay.
    for ten in ("data", "music"):
        (ra / ten).mkdir(parents=True, exist_ok=True)
    (ra / "data" / "KHONG-XOA.txt").write_text(
        "Thu muc nay phai ton tai thi app moi chay o che do portable.\n"
        "Xoa di la lan chay sau app quay ve %APPDATA% va mat thu vien.\n",
        encoding="utf-8",
    )

    tong = sum(f.stat().st_size for f in ra.rglob("*") if f.is_file())
    print("\n=== Xong ===")
    print(f"Thu muc: {ra}")
    print(f"Kich thuoc: {tong / 1024 / 1024:.0f} MB")
    print("\nChay scripts/check_build.py de kiem cac manh quan trong.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
