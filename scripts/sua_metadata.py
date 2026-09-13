"""Sua lai nghe si va ten bai cho nhung bai da tai truoc khi vá normalize_title.

Ban va o metadata.py chi anh huong bai tai MOI. Bai da nam trong thu vien van
giu nguyen cho sai, va nguoi dung nhin thay no moi lan mo app.

Script nay hoi lai YouTube tieu de va ten kenh that cua tung bai, chay lai
normalize_title, roi sua ban ghi VA doi ten file cho khop (thu muc la ten nghe
si, ten file la ten bai).

Mac dinh chi XEM TRUOC, khong dong vao gi. Them --that de sua that.
"""

import argparse
import sqlite3
import sys
from pathlib import Path

GOC = Path(__file__).parent.parent
sys.path.insert(0, str(GOC / "src"))

from musicplayer.config import load_config  # noqa: E402
from musicplayer.metadata import normalize_title, safe_filename  # noqa: E402
from musicplayer.paths import ap_dung_music_dir, resolve_paths  # noqa: E402


def hoi_youtube(video_id: str, js_runtimes: list) -> tuple[str, str] | None:
    import yt_dlp

    opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "js_runtimes": {ten: {} for ten in js_runtimes},
        "extractor_args": {"youtube": {"player_client": ["default"]}},
    }
    try:
        with yt_dlp.YoutubeDL(opts) as y:
            info = y.extract_info(
                f"https://www.youtube.com/watch?v={video_id}", download=False
            )
        return info.get("title", ""), info.get("uploader", "")
    except Exception as exc:
        print(f"   hoi YouTube that bai: {str(exc)[:120]}")
        return None


def main() -> int:
    bo_cuc = argparse.ArgumentParser(prog="sua_metadata")
    bo_cuc.add_argument(
        "--that", action="store_true", help="Sua that. Khong co co nay thi chi xem truoc."
    )
    doi_so = bo_cuc.parse_args()

    paths = resolve_paths(GOC)
    config = load_config(paths)
    paths = ap_dung_music_dir(paths, config.get("music_dir", ""))
    print(f"Thu muc nhac: {paths.music_dir}")
    print("Che do: SUA THAT" if doi_so.that else "Che do: chi xem truoc")
    print()

    conn = sqlite3.connect(paths.db_path)
    conn.row_factory = sqlite3.Row
    bai = list(
        conn.execute("SELECT id, video_id, artist, title, file_path FROM tracks")
    )

    so_doi = 0
    for r in bai:
        print(f"[{r['id']}] {r['artist']} / {r['title']}")
        ra = hoi_youtube(r["video_id"], config.get("js_runtimes", ["deno"]))
        if ra is None:
            continue
        tieu_de, kenh = ra
        nghe_si_moi, ten_moi = normalize_title(tieu_de, kenh)
        if (nghe_si_moi, ten_moi) == (r["artist"], r["title"]):
            print("   khong doi")
            continue

        duong_moi = Path(safe_filename(nghe_si_moi)) / (
            f"{safe_filename(ten_moi)} [{r['video_id']}].m4a"
        )
        print(f"   tieu de goc : {tieu_de}")
        print(f"   kenh        : {kenh}")
        print(f"   -> nghe si  : {r['artist']}  =>  {nghe_si_moi}")
        print(f"   -> ten bai  : {r['title']}  =>  {ten_moi}")
        print(f"   -> file     : {r['file_path']}  =>  {duong_moi}")
        so_doi += 1

        if not doi_so.that:
            continue

        cu = paths.music_dir / r["file_path"]
        moi = paths.music_dir / duong_moi
        if not cu.exists():
            print("   BO QUA: khong thay file cu")
            continue
        if moi.exists() and moi != cu:
            print("   BO QUA: file dich da ton tai")
            continue
        moi.parent.mkdir(parents=True, exist_ok=True)
        cu.rename(moi)
        # Thu muc nghe si cu rong thi don di, khong de lai vo rong.
        try:
            cu.parent.rmdir()
        except OSError:
            pass
        conn.execute(
            "UPDATE tracks SET artist = ?, title = ?, file_path = ? WHERE id = ?",
            (nghe_si_moi, ten_moi, str(duong_moi), r["id"]),
        )
        conn.commit()
        print("   DA SUA")

    print()
    print(f"Tong: {so_doi}/{len(bai)} bai can sua.")
    if so_doi and not doi_so.that:
        print("Chay lai voi --that de sua that.")
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
