import argparse
import sys
from pathlib import Path

from musicplayer.config import load_config
from musicplayer.library import Library, NewTrack
from musicplayer.paths import resolve_paths
from musicplayer.youtube_source import (
    DownloadFailed,
    SearchResult,
    YouTubeSource,
    filter_results,
)


def format_result_line(index: int, result: SearchResult) -> str:
    minutes, seconds = divmod(result.duration_sec, 60)
    return (
        f"{index}. {result.title} — {result.channel} "
        f"[{minutes}:{seconds:02d}] {result.view_count:,} luot xem"
    )


def command_add(source: YouTubeSource, library: Library, config: dict, query: str) -> int:
    results = filter_results(source.search(query), config["filter_search_results"])
    if not results:
        print("Khong tim thay ket qua nao.")
        return 1

    for index, result in enumerate(results, start=1):
        print(format_result_line(index, result))

    choice = input("Chon bai (Enter de huy): ").strip()
    if not choice.isdigit() or not 1 <= int(choice) <= len(results):
        print("Da huy.")
        return 1

    chosen = results[int(choice) - 1]
    if library.exists(chosen.video_id):
        print("Bai nay da co trong thu vien.")
        return 0

    print(f"Dang tai {chosen.title} ...")
    try:
        downloaded = source.download(
            chosen.video_id,
            library.paths.music_dir,
            library.paths.covers_dir,
            config["player_clients"],
        )
    except DownloadFailed as exc:
        print(f"Tai that bai [{exc.error_code}]: {exc.message}")
        return 1

    library.add(
        NewTrack(
            video_id=downloaded.video_id,
            title=downloaded.title,
            artist=downloaded.artist,
            duration_sec=downloaded.duration_sec,
            file_path=str(downloaded.file_path.relative_to(library.paths.music_dir)),
            cover_path=downloaded.cover_path.name if downloaded.cover_path else None,
            source="search",
        )
    )
    print(f"Da them: {downloaded.artist} — {downloaded.title}")
    return 0


def command_list(library: Library) -> int:
    tracks = library.all_tracks()
    if not tracks:
        print("Thu vien trong.")
        return 0
    for track in tracks:
        minutes, seconds = divmod(track.duration_sec, 60)
        print(f"{track.id}. {track.artist} — {track.title} [{minutes}:{seconds:02d}]")
    return 0


def command_find(library: Library, query: str) -> int:
    tracks = library.search(query)
    if not tracks:
        print("Khong co bai nao khop.")
        return 1
    for track in tracks:
        print(f"{track.id}. {track.artist} — {track.title}")
    return 0


def main(argv: list[str] | None = None) -> int:
    # Console Windows mac dinh la cp1252, in tieng Viet se no UnicodeEncodeError.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(prog="musicplayer")
    sub = parser.add_subparsers(dest="command", required=True)
    add_parser = sub.add_parser("add", help="Tim va tai mot bai hat")
    add_parser.add_argument("query", nargs="+")
    sub.add_parser("list", help="Liet ke thu vien")
    find_parser = sub.add_parser("find", help="Tim trong thu vien")
    find_parser.add_argument("query", nargs="+")

    args = parser.parse_args(argv)
    paths = resolve_paths(Path("."))
    config = load_config(paths)
    library = Library(paths)

    if args.command == "list":
        return command_list(library)
    if args.command == "find":
        return command_find(library, " ".join(args.query))

    if not config["youtube_api_key"]:
        print(f"Chua co khoa API. Dien vao {paths.config_path}")
        return 1
    source = YouTubeSource(
        config["youtube_api_key"], Path("ffmpeg"), config.get("js_runtimes")
    )
    return command_add(source, library, config, " ".join(args.query))


if __name__ == "__main__":
    sys.exit(main())
