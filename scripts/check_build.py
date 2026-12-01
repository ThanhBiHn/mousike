"""Kiem thu muc build co du cac manh quan trong.

Khai bao dung trong file spec ma van roi mat la chuyen xay ra duoc. Kiem file
co mat thi khong cai duoc.
"""

import sys
from pathlib import Path

GOC = Path(__file__).parent.parent
RA = GOC / "dist" / "Mousike"


def co_file(mau: str, ten: str) -> bool:
    tim = list(RA.rglob(mau))
    print(f"{ten}: {'OK' if tim else 'THIEU'}")
    if tim:
        print(f"  {tim[0].relative_to(RA)}")
    return bool(tim)


def _mo_dun_da_dong_bang() -> set:
    """Danh sach mo dun Python nam trong goi.

    PyInstaller khong chep file .py ra dia - no dich sang bytecode roi nhet
    vao PYZ.pyz ben trong exe. Di tim file .py trong dist/ la tim nham cho,
    va se luon bao THIEU du goi hoan toan lanh lan.
    """
    import os
    import tempfile

    from PyInstaller.archive.readers import CArchiveReader, ZlibArchiveReader

    kho = CArchiveReader(str(RA / "Mousike.exe"))
    tam = tempfile.NamedTemporaryFile(suffix=".pyz", delete=False)
    try:
        tam.write(kho.extract("PYZ.pyz"))
        tam.close()
        return set(ZlibArchiveReader(tam.name).toc)
    finally:
        os.unlink(tam.name)


def co_mo_dun(mo_dun: set, ten: str, nhan: str) -> bool:
    """Mo dun dich duoc thanh bytecode la bang chung no nap duoc.

    Voi nodriver day cung la bang chung ban va encoding con nguyen: ban chua
    va la cp1252 khong co PEP 263, khong dich noi, va se vang mat o day.
    """
    co = ten in mo_dun
    print(f"{nhan}: {'OK' if co else 'THIEU'}")
    return co


def khong_lot_du_lieu_rieng() -> bool:
    """data/ chua khoa API va token. Lot vao goi la phat tan ra ngoai.

    Chi soi _internal/ - do la phan PyInstaller dong goi. Thu muc data/ canh
    exe la cua nguoi dung va dung ra phai co sau lan chay dau; quet ca no thi
    moi ban da dung mot lan deu bi bao nham.
    """
    noi_bo = RA / "_internal"
    if not noi_bo.is_dir():
        print("Khong lot data rieng: KHONG CO _internal")
        return False
    lot = [t for t in noi_bo.rglob("config.json") if "extension" not in t.parts]
    lot += list(noi_bo.rglob("db.sqlite3"))
    print(f"Khong lot data rieng: {'OK' if not lot else 'CO LOT'}")
    for t in lot:
        print(f"  {t.relative_to(RA)}")
    return not lot


def co_file_canh_exe(ten: str, nhan: str) -> bool:
    """Khac co_file: file nay phai nam CANH exe, khong duoc nam trong _internal."""
    co = (RA / ten).is_file()
    print(f"{nhan} canh exe: {'OK' if co else 'THIEU'}")
    return co


def co_cho_portable() -> bool:
    """data/ va music/ phai nam CANH exe, khong phai trong _internal.

    Thieu data/ thi resolve_paths roi ve %APPDATA% ma khong bao gi.
    """
    du = True
    for ten in ("data", "music"):
        co = (RA / ten).is_dir()
        print(f"Thu muc {ten}/ canh exe: {'OK' if co else 'THIEU'}")
        du = du and co
    return du


def main() -> int:
    if not RA.exists():
        print(f"Chua co thu muc build tai {RA}. Chay scripts/build.py truoc.")
        return 1

    ket_qua = [
        co_file("Mousike.exe", "File thuc thi"),
        co_file("ffmpeg.exe", "ffmpeg"),
        # yt-dlp goi ffprobe voi moi video co chuong. Xem muc 3.2 cua spec.
        co_file("ffprobe.exe", "ffprobe"),
        co_file("deno.exe", "Deno (JS runtime cho yt-dlp)"),
        co_file("manifest.json", "Extension Chrome"),
        # Manh de roi nhat: namespace package, hong im lang neu thieu.
        co_file("getpot_wpc.py", "Plugin PO Token"),
        co_file("yt.solver.core.min.js", "Bo giai ma JS YouTube (yt-dlp-ejs)"),
        co_file("QtMultimedia.pyd", "Qt Multimedia"),
        khong_lot_du_lieu_rieng(),
        co_cho_portable(),
        co_file_canh_exe("Tao loi tat.bat", "File tao loi tat"),
    ]

    mo_dun = _mo_dun_da_dong_bang()
    print()
    print(f"Mo dun trong PYZ: {len(mo_dun)}")
    ket_qua += [
        co_mo_dun(mo_dun, "musicplayer.cli", "Ma nguon app"),
        co_mo_dun(mo_dun, "yt_dlp.YoutubeDL", "yt-dlp"),
        co_mo_dun(mo_dun, "yt_dlp_ejs.yt.solver", "yt-dlp-ejs"),
        co_mo_dun(mo_dun, "nodriver.cdp.network", "nodriver (ban va encoding)"),
    ]

    tong = sum(f.stat().st_size for f in RA.rglob("*") if f.is_file())
    print(f"\nKich thuoc: {tong / 1024 / 1024:.0f} MB")

    print("\n=== Ket qua ===")
    print("DU MANH" if all(ket_qua) else "THIEU MANH, xem cac dong tren")
    return 0 if all(ket_qua) else 1


if __name__ == "__main__":
    sys.exit(main())
