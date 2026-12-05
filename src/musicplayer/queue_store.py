import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum

from musicplayer.paths import AppPaths

SCHEMA = """
CREATE TABLE IF NOT EXISTS download_queue (
    id INTEGER PRIMARY KEY,
    video_id TEXT NOT NULL,
    title_hint TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    error_code TEXT,
    error_message TEXT,
    attempts INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_queue_status ON download_queue(status);
"""


class TrangThai(StrEnum):
    CHO = "pending"
    DANG_TAI = "downloading"
    THAT_BAI = "failed"
    XONG = "done"


@dataclass
class MucHangDoi:
    id: int
    video_id: str
    title_hint: str
    status: str
    error_code: str | None
    error_message: str | None
    attempts: int
    created_at: str


class QueueStore:
    """Bang download_queue. Python thuan, khong biet gi ve Qt.

    Mo ket noi SQLite rieng tren cung file database va tu tao bang cua minh.
    Hai ket noi toi mot file SQLite la hop le, va o day an toan vi ca hai deu
    nam tren luong chinh va deu commit ngay sau moi lan ghi. Doi lai, bang nay
    thuoc tron ve QueueStore thay vi bi che doi giua hai file.

    QueueStore KHONG kiem tra thu vien: viec "bai nay tai roi" la cua Library,
    va DownloadManager - khoi cam ca hai - moi goi library.exists.
    """

    def __init__(self, paths: AppPaths):
        self.paths = paths
        self._conn = sqlite3.connect(paths.db_path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA busy_timeout = 5000")
        self._conn.execute("PRAGMA journal_mode = WAL")
        self._conn.executescript(SCHEMA)
        self._conn.commit()

    def dong(self) -> None:
        self._conn.close()

    def _to_muc(self, row: sqlite3.Row) -> MucHangDoi:
        return MucHangDoi(
            id=row["id"],
            video_id=row["video_id"],
            title_hint=row["title_hint"],
            status=row["status"],
            error_code=row["error_code"],
            error_message=row["error_message"],
            attempts=row["attempts"],
            created_at=row["created_at"],
        )

    def them(self, video_id: str, title_hint: str) -> int | None:
        dang_co = self._conn.execute(
            """SELECT 1 FROM download_queue
               WHERE video_id = ? AND status IN (?, ?)""",
            (video_id, str(TrangThai.CHO), str(TrangThai.DANG_TAI)),
        ).fetchone()
        if dang_co is not None:
            return None

        cursor = self._conn.execute(
            """INSERT INTO download_queue
               (video_id, title_hint, status, attempts, created_at)
               VALUES (?, ?, ?, 0, ?)""",
            (
                video_id,
                title_hint,
                str(TrangThai.CHO),
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        self._conn.commit()
        return cursor.lastrowid

    def them_nhieu(self, muc: list[tuple[str, str]]) -> int:
        """Xep ca loat trong mot giao dich SQLite duy nhat.

        Gom vao executemany + mot lan commit thay vi commit tung bai de tranh
        treo luong giao dien do fsync nhieu lan khi xep ca playlist.
        """
        if not muc:
            return 0
        rows = self._conn.execute(
            """SELECT video_id FROM download_queue
               WHERE status IN (?, ?)""",
            (str(TrangThai.CHO), str(TrangThai.DANG_TAI)),
        ).fetchall()
        dang_co = {r[0] for r in rows}
        now = datetime.now(timezone.utc).isoformat()
        ban_ghi = []
        for video_id, title_hint in muc:
            if video_id in dang_co:
                continue
            dang_co.add(video_id)
            ban_ghi.append((video_id, title_hint, str(TrangThai.CHO), now))
        if not ban_ghi:
            return 0
        self._conn.executemany(
            """INSERT INTO download_queue
               (video_id, title_hint, status, attempts, created_at)
               VALUES (?, ?, ?, 0, ?)""",
            ban_ghi,
        )
        self._conn.commit()
        return len(ban_ghi)

    def lay_cho_xu_ly(self, so_luong: int) -> list[MucHangDoi]:
        """Lay cac muc dang cho va danh dau downloading NGAY.

        Danh dau ngay la bat buoc: neu khong, vong lap dieu phoi goi hai lan
        se giao cung mot bai cho ca hai worker.
        """
        rows = self._conn.execute(
            """SELECT * FROM download_queue
               WHERE status = ?
               ORDER BY id
               LIMIT ?""",
            (str(TrangThai.CHO), so_luong),
        ).fetchall()
        muc = [self._to_muc(r) for r in rows]
        for m in muc:
            self._conn.execute(
                "UPDATE download_queue SET status = ? WHERE id = ?",
                (str(TrangThai.DANG_TAI), m.id),
            )
            m.status = str(TrangThai.DANG_TAI)
        self._conn.commit()
        return muc

    def danh_dau_xong(self, muc_id: int) -> None:
        self._conn.execute(
            "UPDATE download_queue SET status = ?, error_code = NULL,"
            " error_message = NULL WHERE id = ?",
            (str(TrangThai.XONG), muc_id),
        )
        self._conn.commit()

    def danh_dau_that_bai(self, muc_id: int, ma_loi: str, thong_bao: str) -> None:
        self._conn.execute(
            "UPDATE download_queue SET status = ?, error_code = ?,"
            " error_message = ? WHERE id = ?",
            (str(TrangThai.THAT_BAI), ma_loi, thong_bao[:500], muc_id),
        )
        self._conn.commit()

    def tra_ve_cho(self, muc_id: int, tang_attempts: bool = True) -> None:
        if tang_attempts:
            self._conn.execute(
                "UPDATE download_queue SET status = ?, attempts = attempts + 1"
                " WHERE id = ?",
                (str(TrangThai.CHO), muc_id),
            )
        else:
            self._conn.execute(
                "UPDATE download_queue SET status = ? WHERE id = ?",
                (str(TrangThai.CHO), muc_id),
            )
        self._conn.commit()

    def thu_lai(self, muc_id: int) -> None:
        self._conn.execute(
            "UPDATE download_queue SET status = ?, attempts = 0,"
            " error_code = NULL, error_message = NULL WHERE id = ?",
            (str(TrangThai.CHO), muc_id),
        )
        self._conn.commit()

    def thu_lai_tat_ca_loi(self) -> int:
        cursor = self._conn.execute(
            "UPDATE download_queue SET status = ?, attempts = 0,"
            " error_code = NULL, error_message = NULL WHERE status = ?",
            (str(TrangThai.CHO), str(TrangThai.THAT_BAI)),
        )
        self._conn.commit()
        return cursor.rowcount

    def xoa(self, muc_id: int) -> None:
        self._conn.execute("DELETE FROM download_queue WHERE id = ?", (muc_id,))
        self._conn.commit()

    def xoa_da_xong(self) -> int:
        cursor = self._conn.execute(
            "DELETE FROM download_queue WHERE status = ?",
            (str(TrangThai.XONG),),
        )
        self._conn.commit()
        return cursor.rowcount

    def tat_ca(self) -> list[MucHangDoi]:
        rows = self._conn.execute(
            "SELECT * FROM download_queue ORDER BY id"
        ).fetchall()
        return [self._to_muc(r) for r in rows]

    def don_dang_tai_mo_coi(self) -> int:
        """Chay luc khoi dong.

        App tat dot ngot de lai ban ghi mac ket o downloading - khong ai dang
        tai chung ca. Khong don thi chung nam do vinh vien.
        """
        cursor = self._conn.execute(
            "UPDATE download_queue SET status = ? WHERE status = ?",
            (str(TrangThai.CHO), str(TrangThai.DANG_TAI)),
        )
        self._conn.commit()
        return cursor.rowcount
