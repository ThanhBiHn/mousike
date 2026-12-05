import re
import shutil
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from musicplayer.metadata import strip_accents
from musicplayer.paths import AppPaths

# Ten file nhac luon co dang "<Ten bai> [<video_id>].m4a" - Ke hoach 1 bat nhu
# vay dung de dung lai database duoc khi can.
#
# Dung 11 ky tu chu khong phai {5,}: video ID cua YouTube luon dai dung 11.
# Noi long hon se nhan nham "[remix]" hay "[live2024]" la video ID.
_VIDEO_ID_TRONG_TEN = re.compile(r"\[([A-Za-z0-9_\-]{11})\]\s*$")

DUOI_NHAC = {".m4a", ".mp3", ".flac", ".wav", ".opus", ".webm", ".ogg"}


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

CREATE TABLE IF NOT EXISTS playlists (
    id INTEGER PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS playlist_tracks (
    playlist_id INTEGER NOT NULL,
    track_id INTEGER NOT NULL,
    position INTEGER NOT NULL,
    PRIMARY KEY (playlist_id, track_id)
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
    play_count: int = 0


@dataclass
class Playlist:
    id: int
    name: str
    created_at: str
    so_bai: int = 0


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
        if "play_count" not in cot:
            self._conn.execute(
                "ALTER TABLE tracks ADD COLUMN play_count INTEGER NOT NULL DEFAULT 0"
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
            play_count=int(row["play_count"]) if "play_count" in row.keys() else 0,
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
        self._conn.execute("DELETE FROM playlist_tracks WHERE track_id = ?", (track_id,))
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
            "UPDATE tracks SET last_played_at = ?, play_count = play_count + 1 WHERE id = ?",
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

    # --- Danh sach phat tuy chinh (Playlist) -------------------------------

    def tao_playlist(self, name: str) -> Playlist:
        ten = name.strip()
        if not ten:
            raise ValueError("Ten playlist khong duoc de trong")
        now = datetime.now(timezone.utc).isoformat()
        try:
            cursor = self._conn.execute(
                "INSERT INTO playlists (name, created_at) VALUES (?, ?)",
                (ten, now),
            )
            self._conn.commit()
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"Playlist '{ten}' da ton tai") from exc
        return Playlist(id=cursor.lastrowid, name=ten, created_at=now, so_bai=0)

    def danh_sach_playlist(self) -> list[Playlist]:
        rows = self._conn.execute(
            """SELECT p.id, p.name, p.created_at, COUNT(pt.track_id) AS so_bai
               FROM playlists p
               LEFT JOIN playlist_tracks pt ON pt.playlist_id = p.id
               GROUP BY p.id
               ORDER BY p.created_at ASC, p.id ASC"""
        ).fetchall()
        return [
            Playlist(
                id=r["id"],
                name=r["name"],
                created_at=r["created_at"],
                so_bai=r["so_bai"],
            )
            for r in rows
        ]

    def doi_ten_playlist(self, playlist_id: int, ten_moi: str) -> None:
        ten = ten_moi.strip()
        if not ten:
            raise ValueError("Ten playlist khong duoc de trong")
        try:
            self._conn.execute(
                "UPDATE playlists SET name = ? WHERE id = ?", (ten, playlist_id)
            )
            self._conn.commit()
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"Playlist '{ten}' da ton tai") from exc

    def xoa_playlist(self, playlist_id: int) -> None:
        self._conn.execute(
            "DELETE FROM playlist_tracks WHERE playlist_id = ?", (playlist_id,)
        )
        self._conn.execute("DELETE FROM playlists WHERE id = ?", (playlist_id,))
        self._conn.commit()

    def them_vao_playlist(self, playlist_id: int, track_ids: list[int]) -> int:
        if not track_ids:
            return 0
        row = self._conn.execute(
            "SELECT COALESCE(MAX(position), -1) AS max_pos FROM playlist_tracks WHERE playlist_id = ?",
            (playlist_id,),
        ).fetchone()
        pos = int(row["max_pos"]) + 1
        so = 0
        for tid in track_ids:
            cur = self._conn.execute(
                """INSERT OR IGNORE INTO playlist_tracks (playlist_id, track_id, position)
                   VALUES (?, ?, ?)""",
                (playlist_id, tid, pos),
            )
            if cur.rowcount:
                pos += 1
                so += 1
        self._conn.commit()
        return so

    def xoa_khoi_playlist(self, playlist_id: int, track_ids: list[int]) -> int:
        if not track_ids:
            return 0
        so = 0
        for tid in track_ids:
            cur = self._conn.execute(
                "DELETE FROM playlist_tracks WHERE playlist_id = ? AND track_id = ?",
                (playlist_id, tid),
            )
            so += cur.rowcount
        self._conn.commit()
        return so

    def bai_trong_playlist(self, playlist_id: int) -> list[Track]:
        rows = self._conn.execute(
            """SELECT t.*
               FROM tracks t
               JOIN playlist_tracks pt ON pt.track_id = t.id
               WHERE pt.playlist_id = ?
               ORDER BY pt.position ASC""",
            (playlist_id,),
        ).fetchall()
        return [self._to_track(row) for row in rows]

    # --- Smart Playlists, Thong ke & Xuat Playlist -------------------------

    def smart_nghe_nhieu_nhat(self, limit: int = 50) -> list[Track]:
        rows = self._conn.execute(
            """SELECT * FROM tracks
               WHERE play_count > 0
               ORDER BY play_count DESC, last_played_at DESC
               LIMIT ?""",
            (int(limit),),
        ).fetchall()
        return [self._to_track(row) for row in rows]

    def smart_moi_them(self, so_ngay: int = 30) -> list[Track]:
        moc = (
            datetime.now(timezone.utc) - timedelta(days=max(1, int(so_ngay)))
        ).isoformat()
        rows = self._conn.execute(
            """SELECT * FROM tracks
               WHERE added_at >= ?
               ORDER BY added_at DESC""",
            (moc,),
        ).fetchall()
        return [self._to_track(row) for row in rows]

    def smart_chua_nghe(self) -> list[Track]:
        rows = self._conn.execute(
            """SELECT * FROM tracks
               WHERE play_count = 0 AND last_played_at IS NULL
               ORDER BY added_at DESC"""
        ).fetchall()
        return [self._to_track(row) for row in rows]

    def thong_ke_thu_vien(self) -> dict:
        tong = self._conn.execute(
            """SELECT COUNT(*) AS tong_bai,
                      COALESCE(SUM(duration_sec), 0) AS tong_giay,
                      COALESCE(SUM(play_count), 0) AS tong_luot,
                      COALESCE(SUM(is_favorite), 0) AS so_yeu_thich
               FROM tracks"""
        ).fetchone()
        top_bai_rows = self._conn.execute(
            """SELECT * FROM tracks
               WHERE play_count > 0
               ORDER BY play_count DESC, last_played_at DESC
               LIMIT 5"""
        ).fetchall()
        top_ns_rows = self._conn.execute(
            """SELECT artist,
                      COALESCE(SUM(play_count), 0) AS tong_luot,
                      COUNT(*) AS so_bai
               FROM tracks
               GROUP BY artist
               ORDER BY tong_luot DESC, so_bai DESC
               LIMIT 5"""
        ).fetchall()
        return {
            "tong_bai": int(tong["tong_bai"]),
            "tong_thoi_luong_giay": int(tong["tong_giay"]),
            "tong_luot_phat": int(tong["tong_luot"]),
            "so_yeu_thich": int(tong["so_yeu_thich"]),
            "top_bai": [self._to_track(r) for r in top_bai_rows],
            "top_nghe_si": [
                (r["artist"], int(r["tong_luot"]), int(r["so_bai"]))
                for r in top_ns_rows
            ],
        }

    def xuat_playlist_m3u(self, tracks: list[Track], tep_dich: Path) -> int:
        """Xuat danh sach bai hat ra file .m3u dung duong dan tuyet doi."""
        dich = Path(tep_dich)
        dich.parent.mkdir(parents=True, exist_ok=True)
        cac_dong = ["#EXTM3U"]
        so_bai = 0
        for track in tracks:
            tep_nguon = (self.paths.music_dir / track.file_path).resolve()
            if not tep_nguon.is_file():
                continue
            cac_dong.append(
                f"#EXTINF:{int(track.duration_sec)},{track.artist} - {track.title}"
            )
            cac_dong.append(str(tep_nguon))
            so_bai += 1
        dich.write_text("\n".join(cac_dong) + "\n", encoding="utf-8")
        return so_bai

    def xuat_playlist_ra_thu_muc(
        self, tracks: list[Track], thu_muc_dich: Path
    ) -> tuple[int, Path]:
        """Chep file nhac va tao playlist.m3u tuong doi de mang di hoac cam USB."""
        thu_muc = Path(thu_muc_dich)
        thu_muc.mkdir(parents=True, exist_ok=True)
        cac_dong = ["#EXTM3U"]
        so_bai = 0
        for i, track in enumerate(tracks, start=1):
            tep_nguon = (self.paths.music_dir / track.file_path).resolve()
            if not tep_nguon.is_file():
                continue
            ten_file = f"{i:02d} - {tep_nguon.name}"
            shutil.copy2(tep_nguon, thu_muc / ten_file)
            cac_dong.append(
                f"#EXTINF:{int(track.duration_sec)},{track.artist} - {track.title}"
            )
            cac_dong.append(ten_file)
            so_bai += 1
        tep_m3u = thu_muc / "playlist.m3u"
        tep_m3u.write_text("\n".join(cac_dong) + "\n", encoding="utf-8")
        return so_bai, tep_m3u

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
                self._conn.execute(
                    "DELETE FROM playlist_tracks WHERE track_id = ?", (track.id,)
                )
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
