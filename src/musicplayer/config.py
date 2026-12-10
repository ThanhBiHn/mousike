import json
import secrets

from musicplayer.paths import AppPaths

DEFAULT_CROSSFADE_SEC = 3

DEFAULTS = {
    "youtube_api_key": "",
    "audio_eq_db": [0] * 10,
    "audio_gapless": True,
    "audio_crossfade_sec": DEFAULT_CROSSFADE_SEC,
    "audio_adaptive_crossfade": True,
    "audio_beatmatch_crossfade": False,
    "audio_replaygain": False,
    "filter_search_results": True,
    "player_clients": ["default", "web_safari", "tv", "web_embedded"],
    # yt-dlp da bo ho tro trich xuat YouTube khi khong co JS runtime, va mac dinh
    # chi bat deno. De o day de doi duoc ma khong phai build lai, giong player_clients.
    "js_runtimes": ["node", "deno", "bun"],
    # Rong nghia la dung mac dinh: <goc>/music khi portable, %APPDATA%/Mousike/
    # music khi cai dat. Doi duoc o man hinh Cai dat.
    "music_dir": "",
    # RegisterHotKey chiem phim media doc quyen toan may: khi app nay chay,
    # bam play/pause se khong toi duoc Spotify hay trinh duyet nua. Dat false
    # roi mo lai app la tra phim ve cho cac app khac.
    "global_media_keys": True,
    "da_bao_thu_gon_khay": False,
    # Token cho LocalServer. Sinh lan dau chay, lay qua muc khay "Sao chep token".
    "server_token": "",
    "local_server_enabled": True,
    "clipboard_watch_enabled": True,
    # Doc playlist rieng tu bang cookie dang nhap Chrome. Mac dinh tat: bat len
    # nghia la yt-dlp doc cookie cua tai khoan Google ngay tren may nay.
    "playlist_dung_chrome_cookie": False,
    # Hien thanh dieu khien noi nho gon o goc duoi-phai khi thu gon cua so.
    "mini_overlay_enabled": True,
    # Che do hien thi thu vien: False = danh sach, True = luoi anh bia.
    "che_do_luoi": False,
    # Giao dien theo ytm-rs: che do mau (he_thong/toi/sang), mau nhan va trang thai sidebar.
    "che_do_mau": "he_thong",
    "mau_nhan": "coral",
    "kieu_nen": "mesh_dong",
    "tab_dang_phat": "sap_phat",
    "sidebar_thu_gon": False,
    # Khoa cu giu lai de tuong thich nguoc khi doc config cu.
    "theme": "obsidian",
    "mau_nhan_tu_dong": True,
    # Xao tron ngau nhien danh sach bai hat moi khi mo lai app.
    "xao_tron_khi_mo": True,
    # Token GitHub tuy chon (chi can neu kho GitHub de che do rieng tu khi tu cap nhat).
    "github_token": "",
}


def load_config(paths: AppPaths) -> dict:
    config = dict(DEFAULTS)
    if paths.config_path.exists():
        config.update(json.loads(paths.config_path.read_text(encoding="utf-8")))
    else:
        paths.config_path.write_text(
            json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8"
        )
    return config


def save_config(paths: AppPaths, config: dict) -> None:
    paths.config_path.write_text(
        json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def lay_token(paths: AppPaths) -> str:
    """Tra ve token cua LocalServer, sinh lan dau neu chua co.

    Token la cua that de chi extension cua nguoi dung moi day duoc bai vao
    hang doi: moi trang web trong trinh duyet deu goi duoc localhost, nen
    kiem Origin mot minh la khong du.
    """
    config = load_config(paths)
    token = config.get("server_token") or ""
    if not token:
        token = secrets.token_urlsafe(32)
        config["server_token"] = token
        save_config(paths, config)
    return token


def ghi_khoa(paths: AppPaths, khoa: str, gia_tri) -> dict:
    """Doc lai config tu dia, sua mot khoa, ghi xuong. Tra ve config moi.

    KHONG ghi de bang mot dict dang giu trong bo nho. Dict do nap tu luc nao
    khong biet, va tu do toi gio da co nguoi khac ghi vao config - lay_token
    sinh server_token la mot. Ghi de bang ban cu la xoa sach token, va loi lo
    ra tan lan mo app sau voi thong bao "Token sai" chang chi vao dau ca.
    """
    config = load_config(paths)
    config[khoa] = gia_tri
    save_config(paths, config)
    return config
