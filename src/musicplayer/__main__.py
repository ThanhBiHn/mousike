"""Diem vao cua app.

File nay PHAI chen data/ytdlp vao sys.path truoc khi bat ky ai import yt_dlp.

Ly do: youtube_source.py viet "import yt_dlp" o cap module, va cli.py import
youtube_source cung o cap module. Toi luc main() chay thi yt-dlp da nap xong -
chen sys.path o do la qua muon. Nen file nay khong duoc import musicplayer.cli
o cap module, va co test canh dieu do.
"""

import os
import sys
from pathlib import Path

from musicplayer.paths import AppPaths, resolve_paths, thu_muc_app

CO_BAN_DONG_GOI = "--use-bundled-ytdlp"
LENH_MAC_DINH = "gui"


def _bao_ve_luong_ra() -> None:
    """Ban dong bang dung console=False khong co stdout/stderr - chung la None.

    print() vao None nem AttributeError. Mot cau print lac o duong nao do se
    lam app chet ma khong de lai gi. Nhat ky that di qua cai_dat_log vao
    data/logs/app.log chu khong qua hai luong nay.
    """
    for ten in ("stdout", "stderr"):
        if getattr(sys, ten, None) is None:
            setattr(sys, ten, open(os.devnull, "w", encoding="utf-8"))


def chon_duong_ytdlp(paths: AppPaths, dung_ban_dong_goi: bool) -> Path | None:
    """Tra ve data/ytdlp neu nen dung no, None neu dung ban dong goi.

    Co --use-bundled-ytdlp bo qua hoan toan buoc nay. Day la loi thoat khi
    mot ban cap nhat lam hong app: khong co no thi nguoi dung phai tu xoa
    thu muc bang tay ma chang biet tai sao.
    """
    if dung_ban_dong_goi:
        return None

    from musicplayer.ytdlp_update import (
        can_cap_nhat,
        phien_ban_ban_dong_goi,
        phien_ban_da_tai,
    )

    da_tai = phien_ban_da_tai(paths)
    if da_tai is None:
        return None
    # Phai dung phien_ban_ban_dong_goi (quet chu) chu KHONG duoc goi
    # ban_dang_chay(): ham do import yt_dlp, va import xong thi
    # sys.modules['yt_dlp'] da tro vao ban dong goi - chen sys.path sau do
    # khong con tac dung gi. Tu pha dung tinh nang dang xay.
    if not can_cap_nhat(phien_ban_ban_dong_goi() or "", da_tai):
        return None
    return paths.ytdlp_dir


def main(argv: list[str] | None = None) -> int:
    _bao_ve_luong_ra()

    doi_so = list(sys.argv[1:] if argv is None else argv)
    dung_ban_dong_goi = CO_BAN_DONG_GOI in doi_so
    if dung_ban_dong_goi:
        doi_so.remove(CO_BAN_DONG_GOI)
    # Bam dup file exe la cach nguoi dung se mo app, va luc do khong co doi so
    # nao. argparse dat required=True nen no se in usage roi thoat ma 2 - ban
    # console=False khong co stderr de in, thanh ra chet im lang.
    if not doi_so:
        doi_so = [LENH_MAC_DINH]

    paths = resolve_paths(thu_muc_app())
    duong = chon_duong_ytdlp(paths, dung_ban_dong_goi)
    if duong is not None:
        sys.path.insert(0, str(duong))

    # Import SAU khi da chen sys.path. Lay ca mo dun chu khong lay thang ham:
    # test can thay duoc ham nay bang monkeypatch.
    from musicplayer import cli

    return cli.main(doi_so)


if __name__ == "__main__":
    sys.exit(main())
