import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from musicplayer.metadata import strip_accents
from musicplayer.paths import AppPaths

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


class Library:
    def __init__(self, paths: AppPaths):
        self.paths = paths
        self._conn = sqlite3.connect(paths.db_path)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(SCHEMA)
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def exists(self, video_id: str) -> bool:
        row = self._conn.execute(
            "SELECT 1 FROM tracks WHERE video_id = ?", (video_id,)
        ).fetchone()
        return row is not None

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
            "SELECT file_path FROM tracks WHERE id = ?", (track_id,)
        ).fetchone()
        if row is None:
            return
        if delete_file:
            Path(self.paths.music_dir / row["file_path"]).unlink(missing_ok=True)
        self._conn.execute("DELETE FROM tracks WHERE id = ?", (track_id,))
        self._conn.commit()
