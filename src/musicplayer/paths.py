import os
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AppPaths:
    data_dir: Path
    music_dir: Path

    @property
    def db_path(self) -> Path:
        return self.data_dir / "db.sqlite3"

    @property
    def covers_dir(self) -> Path:
        return self.data_dir / "covers"

    @property
    def config_path(self) -> Path:
        return self.data_dir / "config.json"

    @property
    def ytdlp_dir(self) -> Path:
        return self.data_dir / "ytdlp"

    @property
    def log_path(self) -> Path:
        return self.data_dir / "logs" / "app.log"


TEN_APP = "Mousike"
TEN_CU = "MusicPlayer"


def _di_tru_thu_muc_cu(appdata: Path) -> None:
    """Doi ten %APPDATA%/MusicPlayer thanh %APPDATA%/Mousike.

    Khong co buoc nay thi ai dang chay che do cai dat se mo app len thay thu
    vien TRONG - du lieu van con nguyen, chi la app khong nhin vao do nua.

    Co ca hai thu muc thi khong dong vao ban cu: ban moi la ban dang dung, va
    doi ten de len no la mat du lieu that.

    Nuot loi khi doi ten that bai: mot thu muc dang bi khoa khong duoc phep
    lam app khong mo duoc. Luc do app dung thu muc moi rong, con du lieu cu
    van nam yen cho lan sau.
    """
    cu, moi = appdata / TEN_CU, appdata / TEN_APP
    if moi.exists() or not cu.is_dir():
        return
    try:
        cu.rename(moi)
    except OSError:
        pass


def thu_muc_app() -> Path:
    """Thu muc chua exe khi da dong bang, goc du an khi chay tu ma nguon.

    KHONG dung Path("."): nguoi dung bam dup file exe tu File Explorer, hay mo
    bang shortcut co "Start in" khac, thi thu muc hien hanh tro ve dau khong ai
    biet - va data/ cung music/ mat theo, im lang, roi ve %APPDATA%.
    """
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent.parent


def thu_muc_kem() -> Path:
    """Thu muc chua tai nguyen kem theo: ffmpeg, deno, extension.

    Khac thu_muc_app: PyInstaller 6 do tai nguyen vao _internal/ chu khong dat
    canh exe. sys._MEIPASS chi toi do.
    """
    noi_bo = getattr(sys, "_MEIPASS", None)
    return Path(noi_bo) if noi_bo else thu_muc_app()


def duong_ffmpeg() -> Path:
    return thu_muc_kem() / "ffmpeg"


def duong_deno() -> Path | None:
    """Ban deno kem theo, hoac None de yt-dlp tu tim tren PATH."""
    tep = thu_muc_kem() / "deno.exe"
    return tep if tep.exists() else None


def resolve_paths(base: Path) -> AppPaths:
    portable_data = base / "data"
    if portable_data.is_dir():
        paths = AppPaths(data_dir=portable_data, music_dir=base / "music")
    else:
        appdata = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
        _di_tru_thu_muc_cu(appdata)
        data_dir = appdata / TEN_APP
        paths = AppPaths(data_dir=data_dir, music_dir=data_dir / "music")

    for folder in (paths.data_dir, paths.music_dir, paths.covers_dir, paths.log_path.parent):
        folder.mkdir(parents=True, exist_ok=True)
    return paths


def ap_dung_music_dir(paths: AppPaths, duong: str) -> AppPaths:
    """Cho config de len music_dir mac dinh.

    KHONG import config.py o day: config.py da import file nay, them chieu
    nguoc lai la vong import. Nguoi goi tu doc config roi truyen chuoi vao.

    Chuoi rong nghia la dung mac dinh. Duong dan rac thi giu nguyen - mot dong
    config hong khong bao gio duoc lam app khong mo duoc.
    """
    if not duong:
        return paths
    try:
        moi = Path(duong)
        moi.mkdir(parents=True, exist_ok=True)
    except (OSError, ValueError):
        return paths
    return AppPaths(data_dir=paths.data_dir, music_dir=moi)
