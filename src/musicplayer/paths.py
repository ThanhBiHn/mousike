import os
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


def resolve_paths(base: Path) -> AppPaths:
    portable_data = base / "data"
    if portable_data.is_dir():
        paths = AppPaths(data_dir=portable_data, music_dir=base / "music")
    else:
        appdata = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
        data_dir = appdata / "MusicPlayer"
        paths = AppPaths(data_dir=data_dir, music_dir=data_dir / "music")

    for folder in (paths.data_dir, paths.music_dir, paths.covers_dir, paths.log_path.parent):
        folder.mkdir(parents=True, exist_ok=True)
    return paths
