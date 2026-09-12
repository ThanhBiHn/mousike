"""Va loi dong goi cua nodriver 0.50.3.

File nodriver/cdp/network.py chua byte 0xb1 (dau '+/-' ma hoa kieu cp1252)
trong mot dong chu thich, nhung khong khai bao encoding theo PEP 263.
Python 3 mac dinh doc ma nguon la UTF-8 nen file nay khong bao gio import duoc,
keo theo yt-dlp-getpot-wpc khong nap duoc va mat PO Token.

Script chuyen file ve UTF-8 dung nghia. Chay duoc nhieu lan, khong hong them.
Can chay lai sau moi lan pip install / pip upgrade nodriver.
"""

import sys
from pathlib import Path


def find_target() -> Path | None:
    try:
        import nodriver  # noqa: F401
    except SyntaxError as exc:
        if exc.filename:
            return Path(exc.filename)
    except ImportError:
        return None

    import nodriver

    return Path(nodriver.__file__).parent / "cdp" / "network.py"


def patch(path: Path) -> bool:
    raw = path.read_bytes()
    try:
        raw.decode("utf-8")
    except UnicodeDecodeError:
        path.write_bytes(raw.decode("cp1252").encode("utf-8"))
        return True
    return False


def main() -> int:
    target = find_target()
    if target is None or not target.exists():
        print("Khong tim thay nodriver, bo qua.")
        return 0

    if patch(target):
        print(f"Da va: {target}")
    else:
        print(f"Khong can va (da la UTF-8): {target}")

    try:
        import nodriver  # noqa: F401

        print("Kiem chung: import nodriver OK")
        return 0
    except Exception as exc:
        print(f"Kiem chung THAT BAI: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
