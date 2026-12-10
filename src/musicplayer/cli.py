import argparse
import logging
import sys
import threading

from musicplayer.config import load_config
from musicplayer.library import Library, NewTrack
from musicplayer.paths import (
    ap_dung_music_dir,
    duong_deno,
    duong_ffmpeg,
    resolve_paths,
    thu_muc_app,
)
from musicplayer.youtube_source import (
    DownloadFailed,
    SearchResult,
    SearchFailed,
    YouTubeSource,
    filter_results,
)


def format_result_line(index: int, result: SearchResult) -> str:
    minutes, seconds = divmod(result.duration_sec, 60)
    return (
        f"{index}. {result.title} — {result.channel} "
        f"[{minutes}:{seconds:02d}] {result.view_count:,} luot xem"
    )


def _mm_ss(ms: int) -> str:
    tong_giay = max(0, ms) // 1000
    return f"{tong_giay // 60}:{tong_giay % 60:02d}"


def format_status_line(playback) -> str:
    track = playback.queue.current
    if track is None:
        return "Hang doi trong."

    nhan_trang_thai = {
        "playing": "dang phat",
        "paused": "tam dung",
        "stopped": "da dung",
    }.get(playback.player.state, playback.player.state)

    che_do = []
    if playback.queue.shuffle:
        che_do.append("ngau nhien")
    if str(playback.queue.repeat) != "off":
        che_do.append(f"lap {playback.queue.repeat}")
    duoi = f" [{', '.join(che_do)}]" if che_do else ""

    return (
        f"{track.artist} - {track.title} | "
        f"{_mm_ss(playback.player.position_ms)}/{_mm_ss(playback.player.duration_ms)} | "
        f"{nhan_trang_thai} | am luong {playback.volume}{duoi}"
    )


def command_add(source: YouTubeSource, library: Library, config: dict, query: str) -> int:
    try:
        results = filter_results(source.search(query), config["filter_search_results"])
    except SearchFailed as error:
        print(error)
        return 1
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


def command_play(library: Library, query: str | None) -> int:
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication

    from musicplayer.keyboard import doc_phim
    from musicplayer.playback import Playback
    from musicplayer.player import Player
    from musicplayer.queue import Queue, RepeatMode

    tracks = library.search(query) if query else library.all_tracks()
    if not tracks:
        print("Khong co bai nao de phat.")
        return 1

    app = QApplication.instance() or QApplication([])
    playback = Playback(library, Player(), Queue(tracks))
    playback.player.configure_audio(load_config(library.paths))
    playback.player.error.connect(lambda message: print(f"\n{message}", file=sys.stderr))
    playback.restore_state()

    print(
        "cach=dung/tiep  n=bai sau  p=bai truoc  "
        "s=ngau nhien  r=lap  +/-=am luong  q=thoat"
    )
    playback.play_current()

    vong_lap_lap = [RepeatMode.OFF, RepeatMode.ALL, RepeatMode.ONE]

    def xu_ly_phim():
        phim = doc_phim()
        if phim is None:
            return
        if phim == "q":
            playback.save_state()
            print()
            app.quit()
        elif phim == " ":
            playback.toggle_pause()
        elif phim == "n":
            playback.next()
        elif phim == "p":
            playback.previous()
        elif phim == "s":
            playback.set_shuffle(not playback.queue.shuffle)
        elif phim == "r":
            ke_tiep = vong_lap_lap[
                (vong_lap_lap.index(playback.queue.repeat) + 1) % len(vong_lap_lap)
            ]
            playback.set_repeat(ke_tiep)
        elif phim in "+=":
            playback.set_volume(playback.volume + 10)
        elif phim in "-_":
            playback.set_volume(playback.volume - 10)

    def ve_man_hinh():
        dong = format_status_line(playback)
        print("\r" + dong.ljust(100)[:100], end="", flush=True)

    # Doc phim bang QTimer ngay trong vong lap su kien Qt. Khong dung luong
    # rieng, khong them phu thuoc. Goi input() hay cach doc phim chan se lam
    # gian doan phat am thanh vi vong lap Qt khong chay.
    dong_ho_phim = QTimer()
    dong_ho_phim.timeout.connect(xu_ly_phim)
    dong_ho_phim.start(50)

    dong_ho_man_hinh = QTimer()
    dong_ho_man_hinh.timeout.connect(ve_man_hinh)
    dong_ho_man_hinh.start(500)

    dong_ho_luu = QTimer()
    dong_ho_luu.timeout.connect(playback.save_state)
    dong_ho_luu.start(playback.save_interval_sec * 1000)

    app.exec()
    playback.save_state()
    playback.player.stop()
    return 0


def command_don(library: Library) -> int:
    ket_qua = library.cleanup_orphans()

    if ket_qua.ban_ghi_da_xoa:
        print(f"Da xoa {len(ket_qua.ban_ghi_da_xoa)} ban ghi tro toi file da mat.")
    else:
        print("Khong co ban ghi nao tro toi file da mat.")

    if not ket_qua.file_mo_coi:
        print("Khong co file nhac nao nam ngoai thu vien.")
        return 0

    print(f"\nTim thay {len(ket_qua.file_mo_coi)} file nhac chua co trong thu vien:")
    for tep in ket_qua.file_mo_coi:
        print(f"  {tep.relative_to(library.paths.music_dir)}")

    tra_loi = input("\nNhap lai vao thu vien? (y/N): ").strip().lower()
    if tra_loi != "y":
        print("Da bo qua. Khong file nao bi dong toi.")
        return 0

    so = library.nhap_lai_file_mo_coi(ket_qua.file_mo_coi)
    print(f"Da nhap lai {so} bai.")
    return 0


def command_gui(library: Library, config: dict) -> int:
    import random

    from PySide6.QtCore import QObject, QTimer, Signal
    from PySide6.QtWidgets import QApplication, QSystemTrayIcon

    from musicplayer.logging_setup import cai_dat_log
    from musicplayer.playback import Playback
    from musicplayer.player import Player
    from musicplayer.queue import Queue
    from musicplayer.ui.main_window import MainWindow

    cai_dat_log(library.paths)

    app = QApplication.instance() or QApplication([])
    # Bat buoc: thieu dong nay thi app chet ngay khi bam X va toan bo phan
    # chay nen thanh vo nghia.
    app.setQuitOnLastWindowClosed(False)

    playback = Playback(
        library, Player(), Queue(library.all_tracks(), rng=random.Random())
    )
    playback.restore_state()

    playback.player.configure_audio(config)
    cua_so = MainWindow(library, playback)
    cua_so.dat_config(config, library.paths)
    cua_so.khoi_phuc_hinh_hoc_da_luu()

    # Luu vi tri nghe dinh ky khi dang phat de tranh mat tien trinh neu tat may
    # dot ngot (tuong tu command_play). Chi ghi luc dang phat de khong ghi de
    # vi tri khoi phuc thanh 0 khi app vua mo va chua bam phat.
    dong_ho_luu = QTimer()
    dong_ho_luu.timeout.connect(
        lambda: playback.save_state() if playback.player.state == "playing" else None
    )
    dong_ho_luu.start(playback.save_interval_sec * 1000)

    # Cac dich vu chay nen duoc khoi tao sau khi cua so da hien len man hinh,
    # tranh block luong giao dien o nhung giay dau mo app.
    kho_hang_doi = None
    tai_ve = None
    khay = None
    overlay = None
    may_chu = None
    theo_doi = None
    phim = None
    da_don = False
    ytdlp_update_xong = threading.Event()

    def don_dep():
        nonlocal da_don
        if da_don:
            return
        da_don = True
        ytdlp_update_xong.set()
        dong_ho_luu.stop()
        playback.save_state()
        playback.player.stop()
        cua_so.trang_tim.dung()
        if tai_ve is not None:
            tai_ve.dung()
        if kho_hang_doi is not None:
            kho_hang_doi.dong()
        if may_chu is not None:
            may_chu.dung()
        if theo_doi is not None:
            theo_doi.dung()
        if phim is not None:
            phim.dung()
        if overlay is not None:
            overlay.close()
        if khay is not None:
            khay.hide()

    def thoat():
        don_dep()
        app.quit()

    # Bam X tren cua so cung di qua dung cho don dep nay, khong co duong rieng.
    cua_so.yeu_cau_thoat.connect(thoat)

    # Hien cua so NGAY truoc khi nap cac dich vu nen (LocalServer, Tray,
    # ClipboardWatcher, Hotkeys, DownloadManager, MiniOverlay).
    cua_so.show()

    def khoi_dong_dich_vu_nen():
        nonlocal kho_hang_doi, tai_ve, khay, overlay, may_chu, theo_doi, phim
        if da_don:
            return

        from musicplayer.config import lay_token
        from musicplayer.downloader import DownloadManager
        from musicplayer.local_server import CauNoi, LocalServer, TapVideoDaCo
        from musicplayer.queue_store import QueueStore
        from musicplayer.ui.clipboard_watcher import ClipboardWatcher
        from musicplayer.ui.hotkeys import MediaHotkeys
        from musicplayer.ui.mini_overlay import MiniOverlay
        from musicplayer.ui.search_page import _tao_source_that
        from musicplayer.ui.tray import TrayIcon

        kho_hang_doi = QueueStore(library.paths)
        tai_ve = DownloadManager(
            library, kho_hang_doi, lambda: _tao_source_that(library)
        )
        cua_so.dat_download_manager(tai_ve)
        tai_ve.bat_dau()

        # Kiem ban yt-dlp moi o luong nen. Ban tai ve chi dung tu lan mo app sau:
        # yt-dlp da nap vao bo nho roi, doi nua chung la cach chac chan nhat de
        # hong kho hieu.
        def kiem_ytdlp():
            try:
                from musicplayer.ytdlp_update import kiem_va_cap_nhat

                moi = kiem_va_cap_nhat(library.paths)
                if moi:
                    logging.getLogger("musicplayer").info(
                        "Da tai yt-dlp %s, se dung tu lan mo sau", moi
                    )
            finally:
                ytdlp_update_xong.set()

        # threading.Thread chu khong phai QThread: cong viec nay chi cham file va
        # mang, khong cham Qt hay SQLite. Gan de len QThread.run la mot cach hack
        # khong dang tin vi run() la ham ao ben C++.
        threading.Thread(target=kiem_ytdlp, daemon=True, name="ytdlp-update").start()

        khay = TrayIcon()
        khay.yeu_cau_phat_dung.connect(playback.toggle_pause)
        khay.yeu_cau_bai_sau.connect(playback.next)
        khay.yeu_cau_bai_truoc.connect(playback.previous)
        khay.yeu_cau_hien_cua_so.connect(cua_so.show)
        khay.yeu_cau_hien_cua_so.connect(cua_so.raise_)
        khay.yeu_cau_hien_cua_so.connect(cua_so.activateWindow)
        khay.yeu_cau_thoat.connect(thoat)
        playback.track_changed.connect(khay.cap_nhat_bai)
        playback.state_changed.connect(khay.cap_nhat_trang_thai)
        khay.cap_nhat_bai(playback.queue.current)
        khay.show()

        overlay = MiniOverlay(cua_so.cache)
        overlay.yeu_cau_phat_dung.connect(playback.toggle_pause)
        overlay.yeu_cau_bai_sau.connect(playback.next)
        overlay.yeu_cau_bai_truoc.connect(playback.previous)
        overlay.yeu_cau_am_luong.connect(playback.set_volume)
        overlay.yeu_cau_am_luong.connect(cua_so.thanh_duoi.dat_am_luong)
        cua_so.thanh_duoi.yeu_cau_am_luong.connect(overlay.dat_am_luong)
        overlay.yeu_cau_hien_cua_so.connect(cua_so.show)
        overlay.yeu_cau_hien_cua_so.connect(cua_so.raise_)
        overlay.yeu_cau_hien_cua_so.connect(cua_so.activateWindow)
        overlay.yeu_cau_doi_yeu_thich.connect(
            lambda tid, yt: cua_so._on_doi_yeu_thich([tid], yt)
        )
        playback.track_changed.connect(overlay.dat_bai)
        playback.state_changed.connect(overlay.dat_trang_thai)
        playback.position_changed.connect(overlay.dat_vi_tri)
        playback.duration_changed.connect(overlay.dat_thoi_luong)
        overlay.dat_bai(playback.queue.current)
        overlay.dat_trang_thai(playback.player.state)
        overlay.dat_am_luong(playback.volume)
        if playback.vi_tri_khoi_phuc_ms > 0:
            overlay.dat_vi_tri(playback.vi_tri_khoi_phuc_ms)

        def hien_overlay_khi_thu_gon() -> None:
            if load_config(library.paths).get("mini_overlay_enabled", True):
                overlay.dat_am_luong(playback.volume)
                overlay.hien_muot()

        cua_so.da_thu_gon.connect(hien_overlay_khi_thu_gon)
        cua_so.da_hien_lai.connect(overlay.an_muot)

        def xep_tu_url(url: str) -> None:
            from musicplayer.url_parse import video_id_tu_url

            video_id = video_id_tu_url(url)
            if video_id is not None:
                tai_ve.them(video_id, video_id)

        token = lay_token(library.paths)

        def sao_chep_token():
            app.clipboard().setText(token)
            if QSystemTrayIcon.supportsMessages():
                khay.showMessage(
                    "Mousike",
                    "Đã sao chép token. Dán vào trang tuỳ chọn của extension.",
                    khay.icon(),
                    4000,
                )

        khay.yeu_cau_sao_chep_token.connect(sao_chep_token)

        if config.get("local_server_enabled", True):
            cau_noi = CauNoi()
            cau_noi.yeu_cau_them.connect(xep_tu_url)
            # Server khong duoc cham database: no chi doc ban chup nay, con ban chup
            # duoc cap nhat tu luong chinh moi khi thu vien doi (tai xong, xoa, don).
            da_co = TapVideoDaCo(library.tat_ca_video_id())
            cap_nhat_da_co = lambda *_: da_co.cap_nhat(library.tat_ca_video_id())
            tai_ve.tai_xong.connect(cap_nhat_da_co)
            cua_so.thu_vien_doi.connect(cap_nhat_da_co)
            may_chu = LocalServer(token, cau_noi, da_co=da_co)
            if not may_chu.bat_dau() and QSystemTrayIcon.supportsMessages():
                khay.showMessage(
                    "Mousike",
                    "Cổng 47823 đang bận, extension sẽ không kết nối được.",
                    khay.icon(),
                    4000,
                )

        if config.get("clipboard_watch_enabled", True):
            theo_doi = ClipboardWatcher(app.clipboard())

            def hoi_tai(video_id: str, url: str) -> None:
                if QSystemTrayIcon.supportsMessages():
                    khay.showMessage(
                        "Thêm vào thư viện?",
                        "Bấm vào đây để tải bài vừa copy.",
                        khay.icon(),
                        ClipboardWatcher.HET_HAN_GIAY * 1000,
                    )

            def khi_bam_thong_bao() -> None:
                video_id = theo_doi.xac_nhan()
                if video_id is not None:
                    tai_ve.them(video_id, video_id)

            theo_doi.yeu_cau_hoi.connect(hoi_tai)
            khay.messageClicked.connect(khi_bam_thong_bao)
            theo_doi.bat_dau()

        def bao_thu_gon():
            if QSystemTrayIcon.supportsMessages():
                khay.showMessage(
                    "Mousike",
                    "App vẫn đang chạy dưới khay hệ thống.",
                    khay.icon(),
                    4000,
                )

        cua_so.can_bao_thu_gon.connect(bao_thu_gon)

        if config.get("global_media_keys", True):
            phim = MediaHotkeys()
            da_dang_ky = phim.bat_dau()
            # Ghi nhat ky: mot app khac chiem phim tu truoc thi RegisterHotKey that
            # bai IM LANG, va nguoi dung chi thay "bam phim media khong an gi" ma
            # khong co manh moi nao de lan ra.
            thieu = [
                t for t in ("phat_dung", "bai_truoc", "bai_sau") if t not in da_dang_ky
            ]
            logging.getLogger("musicplayer.hotkeys").info(
                "Phim media dang ky duoc: %s%s",
                ", ".join(da_dang_ky) or "khong phim nao",
                f" | app khac dang chiem: {', '.join(thieu)}" if thieu else "",
            )
            if da_dang_ky:
                app.installNativeEventFilter(phim)
                phim.phat_dung.connect(playback.toggle_pause)
                phim.bai_sau.connect(playback.next)
                phim.bai_truoc.connect(playback.previous)
        else:
            logging.getLogger("musicplayer.hotkeys").info(
                "Phim media tat trong cau hinh"
            )

    class _CauNoiCapNhat(QObject):
        co_ban_moi = Signal(object)

    cau_noi_cn = _CauNoiCapNhat()
    cau_noi_cn.co_ban_moi.connect(cua_so.hien_co_ban_moi)

    def kiem_cap_nhat_nen():
        if da_don:
            return

        def _chay():
            from musicplayer.app_update import kiem_tra_cap_nhat

            try:
                tk = load_config(library.paths).get("github_token", "")
                moi = kiem_tra_cap_nhat(token=tk)
                if moi is not None:
                    cau_noi_cn.co_ban_moi.emit(moi)
            except Exception:
                pass

        threading.Thread(target=_chay, daemon=True, name="app-update-check").start()

    def nap_truoc_ytdlp_nen():
        if da_don:
            return

        def _chay():
            # Doi kiem_ytdlp xong (toi da 12s) de khong tranh chap thu muc data/ytdlp
            # luc dang giai nen ban moi, roi moi nap san yt_dlp o luong nen.
            ytdlp_update_xong.wait(timeout=12)
            if da_don:
                return
            try:
                from musicplayer.youtube_source import _lay_yt_dlp

                _lay_yt_dlp()
            except Exception:
                pass

        threading.Thread(target=_chay, daemon=True, name="ytdlp-prewarm").start()

    QTimer.singleShot(0, khoi_dong_dich_vu_nen)
    QTimer.singleShot(2500, nap_truoc_ytdlp_nen)
    QTimer.singleShot(3000, kiem_cap_nhat_nen)

    ma = app.exec()
    don_dep()
    return ma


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
    play_parser = sub.add_parser("play", help="Phat nhac")
    play_parser.add_argument("query", nargs="*")
    sub.add_parser("gui", help="Mo giao dien")
    sub.add_parser("don", help="Don ban ghi mo coi va nhap lai file nhac la")

    args = parser.parse_args(argv)
    paths = resolve_paths(thu_muc_app())
    config = load_config(paths)
    # Phai ap dung TRUOC khi dung Library: library.paths la nguon duy nhat giu
    # music_dir luc chay, moi cho khac deu doc lai tu do.
    paths = ap_dung_music_dir(paths, config.get("music_dir", ""))
    library = Library(paths)

    if args.command == "list":
        return command_list(library)
    if args.command == "find":
        return command_find(library, " ".join(args.query))
    if args.command == "play":
        return command_play(library, " ".join(args.query) or None)
    if args.command == "gui":
        return command_gui(library, config)
    if args.command == "don":
        return command_don(library)

    if not config["youtube_api_key"]:
        print(f"Chua co khoa API. Dien vao {paths.config_path}")
        return 1
    source = YouTubeSource(
        config["youtube_api_key"],
        duong_ffmpeg(),
        config.get("js_runtimes"),
        duong_deno(),
    )
    return command_add(source, library, config, " ".join(args.query))


if __name__ == "__main__":
    sys.exit(main())
