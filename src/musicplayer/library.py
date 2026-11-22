import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from musicplayer.metadata import strip_accents
from musicplayer.paths import AppPaths

# Ten file nhac luon co dang "<Ten bai> [<video_id>].m4a" - Ke hoach 1 bat nhu
# vay dung de dung lai database duoc khi can.
#
# Dung 11 ky tu chu khong phai {5,}: video ID cua YouTube luon dai dung 11.
# Noi long hon se nhan nham "[remix]" hay "[live2024]" la video ID.
_VIDEO_ID_TRONG_TEN = re.compile(r"\[([A-Za-z0-9_\-]{11})\]\s*$")

DUOI_NHAC = {".m4a", ".mp3", ".opus", ".webm", ".ogg"}


def video_id_tu_ten_file(ten: str) -> str | None:
    khop = _VIDEO_ID_TRONG_TEN.search(Path(ten).stem)
    return khop.group(1) if khop else None

SCHEMA = """
CREATE TABLE IF NOT EXISTS tracks (
    id INTEGER PRIMARY KEY,
    video_id TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    artist TEXT NOT NULL,
    title_norm TEXT NOT NULL,
    artist_norm TEXT NOT NULL,
    duration_sec INTEGER NOT NULL,
    file_path TEXT NOT NULL,
    cover_path TEXT,
    source TEXT NOT NULL,
    added_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_title_norm ON tracks(title_norm);

CREATE TABLE IF NOT EXISTS app_state (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    current_track_id INTEGER,
    position_ms INTEGER NOT NULL DEFAULT 0,
    volume INTEGER NOT NULL DEFAULT 70,
    repeat_mode TEXT NOT NULL DEFAULT 'off',
    shuffle INTEGER NOT NULL DEFAULT 0,
    window_geometry TEXT
);
"""


@dataclass
class NewTrack:
    video_id: str
    title: str
    artist: str
    duration_sec: int
    file_path: str
    cover_path: str | None
    source: str


@dataclass
class Track(NewTrack):
    id: int
    added_at: str
    last_played_at: str | None = None
    is_favorite: bool = False


@dataclass
class KetQuaDon:
    ban_ghi_da_xoa: list[int]
    file_mo_coi: list[Path]


@dataclass
class AppState:
    current_track_id: int | None = None
    position_ms: int = 0
    volume: int = 70
    repeat_mode: str = "off"
    shuffle: bool = False
    window_geometry: str | None = None


class Library:
    def __init__(self, paths: AppPaths):
        self.paths = paths
        self._conn = sqlite3.connect(paths.db_path)
        self._conn.row_factory = sqlite3.Row
        # Hai ket noi (Library va QueueStore) cung mo mot file SQLite: WAL +
        # busy_timeout giam nguy co 'database is locked'.
        self._conn.execute("PRAGMA busy_timeout = 5000")
        self._conn.execute("PRAGMA journal_mode = WAL")
        self._conn.executescript(SCHEMA)
        self._di_tru()
        self._conn.commit()

    def _di_tru(self) -> None:
        """Them cot con thieu vao bang da ton tai.

        CREATE TABLE IF NOT EXISTS khong them cot vao bang da co, ma database
        nguoi dung thi da co du lieu. Nen phai kiem tung cot roi ALTER TABLE.
        """
        cot = {r["name"] for r in self._conn.execute("PRAGMA table_info(tracks)")}
        da_sua = False
        if "last_played_at" not in cot:
            self._conn.execute("ALTER TABLE tracks ADD COLUMN last_played_at TEXT")
            da_sua = True
        if "is_favorite" not in cot:
            self._conn.execute(
                "ALTER TABLE tracks ADD COLUMN is_favorite INTEGER NOT NULL DEFAULT 0"
            )
            da_sua = True
        if da_sua:
            self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def exists(self, video_id: str) -> bool:
        row = self._conn.execute(
            "SELECT 1 FROM tracks WHERE video_id = ?", (video_id,)
        ).fetchone()
        return row is not None

    def tat_ca_video_id(self) -> frozenset[str]:
        # Dung cho TapVideoDaCo: luong server khong duoc goi exists() truc tiep.
        rows = self._conn.execute("SELECT video_id FROM tracks").fetchall()
        return frozenset(row[0] for row in rows)

    def add(self, track: NewTrack) -> int:
        if self.exists(track.video_id):
            raise ValueError(f"Bai hat {track.video_id} da co trong thu vien")
        cursor = self._conn.execute(
            """INSERT INTO tracks
               (video_id, title, artist, title_norm, artist_norm,
                duration_sec, file_path, cover_path, source, added_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                track.video_id,
                track.title,
                track.artist,
                strip_accents(track.title),
                strip_accents(track.artist),
                track.duration_sec,
                track.file_path,
                track.cover_path,
                track.source,
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        self._conn.commit()
        return cursor.lastrowid

    def _to_track(self, row: sqlite3.Row) -> Track:
        return Track(
            id=row["id"],
            video_id=row["video_id"],
            title=row["title"],
            artist=row["artist"],
            duration_sec=row["duration_sec"],
            file_path=row["file_path"],
            cover_path=row["cover_path"],
            source=row["source"],
            added_at=row["added_at"],
            last_played_at=row["last_played_at"],
            is_favorite=bool(row["is_favorite"]),
        )

    def search(self, query: str) -> list[Track]:
        key = f"%{strip_accents(query)}%"
        rows = self._conn.execute(
            """SELECT * FROM tracks
               WHERE title_norm LIKE ? OR artist_norm LIKE ?
               ORDER BY added_at DESC""",
            (key, key),
        ).fetchall()
        return [self._to_track(row) for row in rows]

    def all_tracks(self) -> list[Track]:
        rows = self._conn.execute(
            "SELECT * FROM tracks ORDER BY added_at DESC"
        ).fetchall()
        return [self._to_track(row) for row in rows]

    def remove(self, track_id: int, delete_file: bool) -> None:
        row = self._conn.execute(
            "SELECT file_path, cover_path FROM tracks WHERE id = ?", (track_id,)
        ).fetchone()
        if row is None:
            return
        if delete_file:
            tep = Path(self.paths.music_dir / row["file_path"])
            tep.unlink(missing_ok=True)
            # Xoa bai cuoi cua mot nghe si thi con lai mot thu muc rong khong
            # ai dung toi. rmdir chi xoa duoc thu muc rong nen no tu an toan:
            # con bai khac thi nem OSError va ta bo qua.
            try:
                tep.parent.rmdir()
            except OSError:
                pass
        self._conn.execute("DELETE FROM tracks WHERE id = ?", (track_id,))
        self._conn.commit()
        if delete_file and row["cover_path"]:
            # Chi xoa anh bia neu khong con bai nao khac dung chung file do.
            con_dung = self._conn.execute(
                "SELECT 1 FROM tracks WHERE cover_path = ? LIMIT 1",
                (row["cover_path"],),
            ).fetchone()
            if con_dung is None:
                (self.paths.covers_dir / row["cover_path"]).unlink(missing_ok=True)

    def track_by_id(self, track_id: int | None) -> Track | None:
        if track_id is None:
            return None
        row = self._conn.execute(
            "SELECT * FROM tracks WHERE id = ?", (track_id,)
        ).fetchone()
        return self._to_track(row) if row else None

    def mark_played(self, track_id: int) -> None:
        self._conn.execute(
            "UPDATE tracks SET last_played_at = ? WHERE id = ?",
            (datetime.now(timezone.utc).isoformat(), track_id),
        )
        self._conn.commit()

    def recent_tracks(self, limit: int = 50) -> list[Track]:
        rows = self._conn.execute(
            """SELECT * FROM tracks
               WHERE last_played_at IS NOT NULL
               ORDER BY last_played_at DESC
               LIMIT ?""",
            (limit,),
        ).fetchall()
        return [self._to_track(row) for row in rows]

    def dat_yeu_thich(self, track_id: int, yeu_thich: bool) -> None:
        self._conn.execute(
            "UPDATE tracks SET is_favorite = ? WHERE id = ?",
            (1 if yeu_thich else 0, track_id),
        )
        self._conn.commit()

    def favorite_tracks(self) -> list[Track]:
        rows = self._conn.execute(
            """SELECT * FROM tracks
               WHERE is_favorite = 1
               ORDER BY added_at DESC"""
        ).fetchall()
        return [self._to_track(row) for row in rows]

    def cap_nhat_thong_tin(
        self, track_id: int, title: str, artist: str
    ) -> Track | None:
        """Cap nhat ten bai va nghe si, dong thoi tinh lai cot tim khong dau."""
        ten_sach = title.strip()
        nghe_si_sach = artist.strip()
        if not ten_sach:
            raise ValueError("Ten bai hat khong duoc de trong")
        cursor = self._conn.execute(
            """UPDATE tracks
               SET title = ?, artist = ?, title_norm = ?, artist_norm = ?
               WHERE id = ?""",
            (
                ten_sach,
                nghe_si_sach,
                strip_accents(ten_sach),
                strip_accents(nghe_si_sach),
                track_id,
            ),
        )
        self._conn.commit()
        if cursor.rowcount == 0:
            return None
        return self.track_by_id(track_id)

    def cleanup_orphans(self) -> KetQuaDon:
        """Don hai chieu, nhung KHONG BAO GIO xoa file nhac.

        Xoa ban ghi tro toi file da mat thi vo hai - file di roi. Nhung xoa
        file nhac khong co trong database la mat vinh vien, ma biet dau nguoi
        dung tu chep vao. Nen ve thu hai chi bao cao lai de cho goi hoi co
        muon nhap lai khong.
        """
        da_xoa = []
        duong_dan_da_biet = set()
        for track in self.all_tracks():
            tep = self.paths.music_dir / track.file_path
            if tep.exists():
                duong_dan_da_biet.add(tep.resolve())
            else:
                self._conn.execute("DELETE FROM tracks WHERE id = ?", (track.id,))
                da_xoa.append(track.id)
        if da_xoa:
            self._conn.commit()

        mo_coi = []
        if self.paths.music_dir.exists():
            for tep in sorted(self.paths.music_dir.rglob("*")):
                if not tep.is_file() or tep.suffix.lower() not in DUOI_NHAC:
                    continue
                phan = tep.relative_to(self.paths.music_dir).parts
                # music/.tmp la cho yt-dlp tai do, khong phai file mo coi.
                if any(p.startswith(".") for p in phan):
                    continue
                if tep.resolve() not in duong_dan_da_biet:
                    mo_coi.append(tep)

        return KetQuaDon(ban_ghi_da_xoa=da_xoa, file_mo_coi=mo_coi)

    def nhap_lai_file_mo_coi(self, files: list[Path]) -> int:
        """Dung lai ban ghi tu ten file.

        Ke hoach 1 bat ten file co dang "<Ten bai> [<video_id>].m4a" dung de
        lam viec nay. Nghe si lay tu ten thu muc cha.
        """
        so = 0
        for tep in files:
            video_id = video_id_tu_ten_file(tep.name)
            if video_id is None or self.exists(video_id):
                continue
            ten_bai = _VIDEO_ID_TRONG_TEN.sub("", tep.stem).strip()
            self.add(
                NewTrack(
                    video_id=video_id,
                    title=ten_bai or tep.stem,
                    artist=tep.parent.name,
                    duration_sec=0,
                    file_path=str(tep.relative_to(self.paths.music_dir)),
                    cover_path=None,
                    source="nhap_lai",
                )
            )
            so += 1
        return so

    def load_state(self) -> AppState:
        row = self._conn.execute("SELECT * FROM app_state WHERE id = 1").fetchone()
        if row is None:
            return AppState()
        return AppState(
            current_track_id=row["current_track_id"],
            position_ms=row["position_ms"],
            volume=row["volume"],
            repeat_mode=row["repeat_mode"],
            shuffle=bool(row["shuffle"]),
            window_geometry=row["window_geometry"],
        )

    def save_state(self, state: AppState) -> None:
        # ON CONFLICT DO UPDATE giu bang luon chi co mot dong ma khong phai
        # kiem tra truoc xem da co dong nao chua.
        self._conn.execute(
            """INSERT INTO app_state
               (id, current_track_id, position_ms, volume, repeat_mode,
                shuffle, window_geometry)
               VALUES (1, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(id) DO UPDATE SET
                 current_track_id = excluded.current_track_id,
                 position_ms = excluded.position_ms,
                 volume = excluded.volume,
                 repeat_mode = excluded.repeat_mode,
                 shuffle = excluded.shuffle,
                 window_geometry = excluded.window_geometry""",
            (
                state.current_track_id,
                state.position_ms,
                state.volume,
                state.repeat_mode,
                int(state.shuffle),
                state.window_geometry,
            ),
        )
        self._conn.commit()
