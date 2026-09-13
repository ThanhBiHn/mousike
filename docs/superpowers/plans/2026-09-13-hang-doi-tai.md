# Kế hoạch 3a: Hàng đợi tải

> **Dành cho worker tự động:** SUB-SKILL BẮT BUỘC: dùng superpowers:subagent-driven-development (khuyến nghị) hoặc superpowers:executing-plans để làm theo từng task. Các bước dùng cú pháp checkbox (`- [ ]`) để theo dõi.

**Mục tiêu:** Xếp một loạt bài vào hàng đợi rồi để đó — app tự tải từng bài, thử lại khi hỏng tạm thời, bỏ qua khi hỏng vô phương, và nhớ hàng đợi qua các lần tắt mở.

**Kiến trúc:** `QueueStore` giữ bảng `download_queue` và không biết Qt. `DownloadManager` sống ở luồng chính, là nơi duy nhất ghi vào database, và phân việc cho tối đa hai `TaiWorker` ở luồng riêng. Worker chỉ nhận giá trị thuần và chỉ phát tín hiệu.

**Tech Stack:** Python 3.14, PySide6 6.11.2, SQLite, logging, pytest, pytest-qt

**Spec:** `docs/superpowers/specs/2026-09-13-hang-doi-tai-design.md`

## Ràng buộc toàn cục

- Python 3.14.x. Gọi bằng `./.venv/Scripts/python.exe` — `python` không có trên PATH máy này.
- Chạy test bằng `./.venv/Scripts/python.exe -m pytest`. Test widget cần `QT_QPA_PLATFORM=offscreen`.
- **Worker không được chạm database.** Kết nối SQLite ràng vào luồng tạo ra nó; dự án đã dính `sqlite3.ProgrammingError` vì lỗi này ở 2b-1. Chỉ luồng chính ghi database.
- **Worker không được chạm widget.** Vi phạm thì Qt sập hoặc hỏng ngầm tuỳ hôm.
- **Giao diện chỉ gọi `Playback` và `DownloadManager`**, không tự đấu dây lại các khối dưới.
- **Widget phát tín hiệu, tầng nối mới quyết định gọi xuống đâu.** Đúng khuôn `PlayerBar` và `TrayIcon`.
- **Khoá YouTube API không bao giờ được xuống file log.**
- **Guard test phải đọc cú pháp bằng `ast`, không quét chữ.** Dự án đã ba lần dính báo động giả vì grep khớp chữ nằm trong docstring giải thích chính quy tắc đó.
- Tín hiệu mang số mili giây phải khai báo `Signal("qlonglong")`. `Signal(int)` và `Signal("qint64")` đều bị PySide6 từ chối.
- Lớp vừa cần `Signal` vừa kế thừa lớp Qt không phải `QObject`: **`QObject` phải đứng trước**.
- Bảng màu chỉ khai báo ở `theme.py`.
- **Cảnh báo về heredoc:** `cat <<'EOF'` trong bash nuốt mất một dấu gạch ngược khi gặp `\\`. Với file có dấu gạch ngược hoặc nháy, dùng công cụ ghi file.

## Cấu trúc file

| File | Trách nhiệm |
|---|---|
| `src/musicplayer/logging_setup.py` | Cấu hình log, lọc thông tin nhạy cảm |
| `src/musicplayer/queue_store.py` | Bảng `download_queue`. Python thuần. |
| `src/musicplayer/downloader.py` | `DownloadManager`, `TaiWorker` |
| `src/musicplayer/ui/download_panel.py` | `DownloadPanel` |
| `src/musicplayer/library.py` | Sửa: `KetQuaDon`, `cleanup_orphans` |
| `src/musicplayer/ui/main_window.py` | Sửa: mục sidebar thứ ba |
| `src/musicplayer/ui/search_dialog.py` | Sửa: xếp hàng thay vì tự tải |
| `src/musicplayer/cli.py` | Sửa: khởi tạo log và `DownloadManager` |

---

### Task 1: Ghi log và QueueStore

**Files:**
- Create: `src/musicplayer/logging_setup.py`
- Create: `src/musicplayer/queue_store.py`
- Test: `tests/test_logging.py`
- Test: `tests/test_queue_store.py`

**Interfaces:**
- Consumes: `musicplayer.paths.AppPaths`
- Produces: `cai_dat_log(paths, muc=logging.INFO) -> None` và `loc_nhay_cam(text: str) -> str` trong `logging_setup.py`; `TrangThai` (StrEnum: `CHO="pending"`, `DANG_TAI="downloading"`, `THAT_BAI="failed"`, `XONG="done"`), dataclass `MucHangDoi(id, video_id, title_hint, status, error_code, error_message, attempts, created_at)`, và lớp `QueueStore(paths: AppPaths)` với `them(video_id, title_hint) -> int | None`, `lay_cho_xu_ly(so_luong) -> list[MucHangDoi]`, `danh_dau_xong(muc_id)`, `danh_dau_that_bai(muc_id, ma_loi, thong_bao)`, `tra_ve_cho(muc_id, tang_attempts=True)`, `tat_ca() -> list[MucHangDoi]`, `thu_lai(muc_id)`, `xoa(muc_id)`, `don_dang_tai_mo_coi() -> int`, `dong()`

- [ ] **Bước 1: Viết test ghi log**

Tạo `tests/test_logging.py`:

```python
import logging

from musicplayer.logging_setup import cai_dat_log, loc_nhay_cam
from musicplayer.paths import resolve_paths

KHOA_THAT = "AIza" + "0" * 35


def test_loc_khoa_api_dang_AIza():
    assert KHOA_THAT not in loc_nhay_cam(f"dang goi voi key={KHOA_THAT}")
    assert "***" in loc_nhay_cam(f"key={KHOA_THAT}")


def test_loc_khoa_api_trong_json():
    chuoi = '{"youtube_api_key": "' + KHOA_THAT + '", "js_runtimes": ["node"]}'
    da_loc = loc_nhay_cam(chuoi)
    assert KHOA_THAT not in da_loc
    assert "js_runtimes" in da_loc


def test_khong_dong_toi_chuoi_vo_hai():
    chuoi = "Dang tai NOI NAY CO ANH bang client tv"
    assert loc_nhay_cam(chuoi) == chuoi


def test_ghi_log_ra_dung_file(tmp_path):
    (tmp_path / "data").mkdir()
    paths = resolve_paths(tmp_path)
    cai_dat_log(paths)
    logging.getLogger("musicplayer.thu").info("dong thu nghiem")
    logging.shutdown()
    assert paths.log_path.exists()
    assert "dong thu nghiem" in paths.log_path.read_text(encoding="utf-8")


def test_khoa_api_khong_bao_gio_xuong_file_log(tmp_path):
    """Ro ri vao day la ro ri vao mot file nam mai tren dia."""
    (tmp_path / "data").mkdir()
    paths = resolve_paths(tmp_path)
    cai_dat_log(paths)
    logging.getLogger("musicplayer.thu").info("goi API voi key=%s", KHOA_THAT)
    logging.shutdown()
    noi_dung = paths.log_path.read_text(encoding="utf-8")
    assert KHOA_THAT not in noi_dung
    assert "***" in noi_dung


def test_goi_hai_lan_khong_nhan_doi_dong(tmp_path):
    (tmp_path / "data").mkdir()
    paths = resolve_paths(tmp_path)
    cai_dat_log(paths)
    cai_dat_log(paths)
    logging.getLogger("musicplayer.thu").info("chi mot lan")
    logging.shutdown()
    noi_dung = paths.log_path.read_text(encoding="utf-8")
    assert noi_dung.count("chi mot lan") == 1
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_logging.py -v`
Mong đợi: FAIL với `ModuleNotFoundError: No module named 'musicplayer.logging_setup'`

- [ ] **Bước 3: Viết logging_setup.py**

Tạo `src/musicplayer/logging_setup.py`:

```python
import logging
import re
from logging.handlers import RotatingFileHandler

from musicplayer.paths import AppPaths

TEN_LOGGER_GOC = "musicplayer"

# Khoa Google API co dang AIza theo sau 35 ky tu.
_KHOA_API = re.compile(r"AIza[0-9A-Za-z_\-]{35}")
# Va truong hop khoa nam trong JSON hoac dict da in ra chuoi.
_TRUONG_KHOA = re.compile(
    r"(['\"]?youtube_api_key['\"]?\s*[:=]\s*['\"])([^'\"]*)(['\"])"
)


def loc_nhay_cam(text: str) -> str:
    """Xoa khoa API khoi chuoi truoc khi ghi log.

    Thiet ke tong yeu cau ghi "lenh yt-dlp day du", ma config chua khoa
    YouTube API. Ro ri vao log la ro ri vao mot file nam mai tren dia.
    """
    text = _TRUONG_KHOA.sub(r"\g<1>***\g<3>", text)
    return _KHOA_API.sub("***", text)


class _BoLoc(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = loc_nhay_cam(str(record.getMessage()))
        record.args = ()
        return True


def cai_dat_log(paths: AppPaths, muc: int = logging.INFO) -> None:
    """Cai dat ghi log ra logs/app.log. Goi nhieu lan cung khong nhan doi dong."""
    logger = logging.getLogger(TEN_LOGGER_GOC)
    logger.setLevel(muc)

    duong_dan = str(paths.log_path)
    for cu in list(logger.handlers):
        if getattr(cu, "baseFilename", None) == duong_dan:
            return

    paths.log_path.parent.mkdir(parents=True, exist_ok=True)
    tay_cam = RotatingFileHandler(
        duong_dan, maxBytes=1_000_000, backupCount=3, encoding="utf-8"
    )
    tay_cam.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    )
    tay_cam.addFilter(_BoLoc())
    logger.addHandler(tay_cam)
```

- [ ] **Bước 4: Chạy test ghi log**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_logging.py -v`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 5: Viết test QueueStore**

Tạo `tests/test_queue_store.py`:

```python
import pytest

from musicplayer.paths import resolve_paths
from musicplayer.queue_store import MucHangDoi, QueueStore, TrangThai


@pytest.fixture
def kho(tmp_path):
    (tmp_path / "data").mkdir()
    k = QueueStore(resolve_paths(tmp_path))
    yield k
    k.dong()


def test_them_tra_ve_id(kho):
    assert isinstance(kho.them("v1", "Bai mot"), int)


def test_muc_moi_o_trang_thai_cho(kho):
    kho.them("v1", "Bai mot")
    assert kho.tat_ca()[0].status == TrangThai.CHO


def test_khong_them_trung_khi_dang_cho(kho):
    kho.them("v1", "Bai mot")
    assert kho.them("v1", "Bai mot") is None
    assert len(kho.tat_ca()) == 1


def test_them_lai_duoc_sau_khi_that_bai(kho):
    """Ban ghi that bai khong bao gio tu xoa, nen mot bai tung hong roi sau
    tai lai se can hai dong."""
    muc_id = kho.them("v1", "Bai mot")
    kho.danh_dau_that_bai(muc_id, "bot_check", "bi chan")
    assert kho.them("v1", "Bai mot") is not None
    assert len(kho.tat_ca()) == 2


def test_lay_cho_xu_ly_danh_dau_dang_tai_ngay(kho):
    """Neu khong danh dau ngay, vong lap dieu phoi goi hai lan se giao cung
    mot bai cho ca hai worker."""
    kho.them("v1", "Bai mot")
    lay = kho.lay_cho_xu_ly(2)
    assert len(lay) == 1
    assert kho.tat_ca()[0].status == TrangThai.DANG_TAI
    assert kho.lay_cho_xu_ly(2) == []


def test_lay_cho_xu_ly_ton_trong_so_luong(kho):
    for i in range(5):
        kho.them(f"v{i}", f"Bai {i}")
    assert len(kho.lay_cho_xu_ly(2)) == 2


def test_lay_theo_thu_tu_xep_hang(kho):
    for i in range(3):
        kho.them(f"v{i}", f"Bai {i}")
    assert [m.video_id for m in kho.lay_cho_xu_ly(3)] == ["v0", "v1", "v2"]


def test_danh_dau_xong(kho):
    muc_id = kho.them("v1", "Bai mot")
    kho.danh_dau_xong(muc_id)
    assert kho.tat_ca()[0].status == TrangThai.XONG


def test_danh_dau_that_bai_giu_ma_loi(kho):
    muc_id = kho.them("v1", "Bai mot")
    kho.danh_dau_that_bai(muc_id, "bot_check", "Sign in to confirm")
    m = kho.tat_ca()[0]
    assert m.status == TrangThai.THAT_BAI
    assert m.error_code == "bot_check"
    assert "Sign in" in m.error_message


def test_tra_ve_cho_tang_attempts(kho):
    muc_id = kho.them("v1", "Bai mot")
    kho.lay_cho_xu_ly(1)
    kho.tra_ve_cho(muc_id)
    m = kho.tat_ca()[0]
    assert m.status == TrangThai.CHO
    assert m.attempts == 1


def test_tra_ve_cho_khong_tang_khi_bao_khong(kho):
    """429 khong tinh la mot lan thu: do khong phai loi cua bai hat ma la ca
    hang doi bi chan."""
    muc_id = kho.them("v1", "Bai mot")
    kho.lay_cho_xu_ly(1)
    kho.tra_ve_cho(muc_id, tang_attempts=False)
    assert kho.tat_ca()[0].attempts == 0


def test_thu_lai_dat_lai_attempts_va_trang_thai(kho):
    muc_id = kho.them("v1", "Bai mot")
    kho.tra_ve_cho(muc_id)
    kho.tra_ve_cho(muc_id)
    kho.danh_dau_that_bai(muc_id, "bot_check", "bi chan")
    kho.thu_lai(muc_id)
    m = kho.tat_ca()[0]
    assert m.status == TrangThai.CHO
    assert m.attempts == 0
    assert m.error_code is None


def test_xoa_mot_muc(kho):
    muc_id = kho.them("v1", "Bai mot")
    kho.xoa(muc_id)
    assert kho.tat_ca() == []


def test_don_dang_tai_mo_coi(kho):
    """App tat dot ngot de lai ban ghi mac ket o downloading, khong ai xu ly."""
    kho.them("v1", "Bai mot")
    kho.them("v2", "Bai hai")
    kho.lay_cho_xu_ly(2)
    assert kho.don_dang_tai_mo_coi() == 2
    assert all(m.status == TrangThai.CHO for m in kho.tat_ca())


def test_don_mo_coi_khong_dung_toi_muc_khac(kho):
    xong = kho.them("v1", "Bai mot")
    kho.danh_dau_xong(xong)
    hong = kho.them("v2", "Bai hai")
    kho.danh_dau_that_bai(hong, "drm", "co DRM")
    assert kho.don_dang_tai_mo_coi() == 0
    trang_thai = {m.video_id: m.status for m in kho.tat_ca()}
    assert trang_thai["v1"] == TrangThai.XONG
    assert trang_thai["v2"] == TrangThai.THAT_BAI


def test_song_qua_lan_mo_lai(tmp_path):
    """Hang doi phai song qua cac lan mo app."""
    (tmp_path / "data").mkdir()
    paths = resolve_paths(tmp_path)
    k1 = QueueStore(paths)
    k1.them("v1", "Bai mot")
    k1.dong()

    k2 = QueueStore(paths)
    assert len(k2.tat_ca()) == 1
    k2.dong()


def test_queue_store_khong_dinh_Qt():
    """Cung khuon voi Queue cua 2a: tang thuan khong biet Qt."""
    import ast
    import inspect

    import musicplayer.queue_store as m

    cay = ast.parse(inspect.getsource(m))
    nhap = set()
    for n in ast.walk(cay):
        if isinstance(n, ast.Import):
            nhap |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module:
            nhap.add(n.module.split(".")[0])
    assert "PySide6" not in nhap
    assert isinstance(MucHangDoi, type)
```

- [ ] **Bước 6: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_queue_store.py -v`
Mong đợi: FAIL với `ModuleNotFoundError: No module named 'musicplayer.queue_store'`

- [ ] **Bước 7: Viết queue_store.py**

Tạo `src/musicplayer/queue_store.py`:

```python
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
            (video_id, TrangThai.CHO, TrangThai.DANG_TAI),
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

    def xoa(self, muc_id: int) -> None:
        self._conn.execute("DELETE FROM download_queue WHERE id = ?", (muc_id,))
        self._conn.commit()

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
```

- [ ] **Bước 8: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_queue_store.py tests/test_logging.py -v`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 9: Commit**

```bash
git add src/musicplayer/logging_setup.py src/musicplayer/queue_store.py tests/test_logging.py tests/test_queue_store.py
git commit -m "feat: ghi log va bang hang doi tai"
```

---

### Task 2: DownloadManager và TaiWorker

**Files:**
- Create: `src/musicplayer/downloader.py`
- Test: `tests/test_downloader.py`

**Interfaces:**
- Consumes: `musicplayer.queue_store.QueueStore`, `musicplayer.queue_store.TrangThai`, `musicplayer.library.Library`, `musicplayer.library.NewTrack`, `musicplayer.youtube_source.DownloadFailed`, `musicplayer.youtube_source.FATAL_ERRORS`
- Produces: lớp `TaiWorker(QObject)` với tín hiệu `xong(int, object)`, `hong(int, str, str)`, `tien_trinh(int, int)` và slot `tai(muc_id: int, video_id: str)`; lớp `DownloadManager(QObject)` với hằng `SO_SONG_SONG = 2`, `SO_LAN_THU = 3`, `NGHI_KHI_429_GIAY = 300`; tín hiệu `hang_doi_doi()`, `tien_trinh("qlonglong", "qlonglong")`, `tai_xong(object)`, `tam_dung(int)`; và các hàm `them(video_id: str, title_hint: str) -> bool`, `them_tra_id(video_id: str, title_hint: str) -> int | None`, `dang_tam_dung() -> bool`, `thu_lai(muc_id: int) -> None`, `xoa(muc_id: int) -> None`, `dieu_phoi() -> None`, `bat_dau() -> None`, `dung() -> None`

- [ ] **Bước 1: Viết test thất bại**

Tạo `tests/test_downloader.py`:

```python
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

from musicplayer.downloader import DownloadManager, TaiWorker  # noqa: E402
from musicplayer.library import Library, NewTrack  # noqa: E402
from musicplayer.paths import resolve_paths  # noqa: E402
from musicplayer.queue_store import QueueStore, TrangThai  # noqa: E402
from musicplayer.youtube_source import DownloadFailed, DownloadResult  # noqa: E402


class SourceGia:
    """Tai ngay lap tuc, khong mang. loi_theo_video quyet dinh bai nao hong."""

    def __init__(self, loi_theo_video=None):
        self.loi_theo_video = loi_theo_video or {}
        self.da_goi = []

    def download(self, video_id, music_dir, covers_dir, clients, progress_hooks=None):
        self.da_goi.append(video_id)
        loi = self.loi_theo_video.get(video_id)
        if loi is not None:
            raise loi
        return DownloadResult(
            video_id=video_id,
            title=f"Ten {video_id}",
            artist="Ca si",
            duration_sec=200,
            file_path=Path(music_dir) / "Ca si" / f"Ten {video_id} [{video_id}].m4a",
            cover_path=None,
        )


class Bo:
    """Gom paths, library, kho lai mot cho.

    Tra ve tuple roi bat moi test tu giai nen se sinh ra NameError tham lang o
    test nao quen giai nen ma van dung toi kho.
    """

    def __init__(self, paths, library, kho):
        self.paths = paths
        self.library = library
        self.kho = kho


@pytest.fixture
def bo(tmp_path):
    (tmp_path / "data").mkdir()
    paths = resolve_paths(tmp_path)
    library = Library(paths)
    kho = QueueStore(paths)
    yield Bo(paths, library, kho)
    kho.dong()


def tao_manager(bo, source):
    return DownloadManager(bo.library, bo.kho, lambda: source)


def chay_toi_khi_yen(m, qtbot, so_vong=6):
    """Goi dieu phoi nhieu lan de chuoi thu lai chay het."""
    for _ in range(so_vong):
        m.dieu_phoi()
        qtbot.wait(60)


def test_them_tra_True_khi_xep_duoc(bo):
    m = tao_manager(bo, SourceGia())
    assert m.them("v1", "Bai mot") is True


def test_khong_xep_bai_da_co_trong_thu_vien(bo):
    bo.library.add(
        NewTrack("v1", "Bai mot", "Ca si", 200, "Ca si/a.m4a", None, "search")
    )
    m = tao_manager(bo, SourceGia())
    assert m.them("v1", "Bai mot") is False
    assert bo.kho.tat_ca() == []


def test_khong_xep_trung_khi_dang_cho(bo):
    m = tao_manager(bo, SourceGia())
    m.them("v1", "Bai mot")
    assert m.them("v1", "Bai mot") is False


def test_dieu_phoi_chay_toi_da_hai_bai(bo):
    m = tao_manager(bo, SourceGia())
    for i in range(5):
        m.them(f"v{i}", f"Bai {i}")
    m.dieu_phoi()
    dang_tai = [x for x in bo.kho.tat_ca() if x.status == TrangThai.DANG_TAI]
    assert len(dang_tai) == DownloadManager.SO_SONG_SONG


def test_tai_xong_thi_them_vao_thu_vien(bo, qtbot):
    m = tao_manager(bo, SourceGia())
    m.them("v1", "Bai mot")
    m.dieu_phoi()
    qtbot.waitUntil(lambda: bo.library.exists("v1"), timeout=5000)
    assert bo.kho.tat_ca()[0].status == TrangThai.XONG


def test_loi_vo_phuong_thi_that_bai_ngay_khong_thu_lai(bo, qtbot):
    """Gioi han tuoi, chan quoc gia, DRM: thu nua cung vo ich."""
    nguon = SourceGia({"v1": DownloadFailed("v1", "drm", "co DRM")})
    m = tao_manager(bo, nguon)
    m.them("v1", "Bai mot")
    m.dieu_phoi()
    qtbot.waitUntil(
        lambda: bo.kho.tat_ca()[0].status == TrangThai.THAT_BAI, timeout=5000
    )
    assert bo.kho.tat_ca()[0].attempts == 0
    assert len(nguon.da_goi) == 1


def test_loi_thuong_thi_thu_lai_toi_ba_lan(bo, qtbot):
    nguon = SourceGia({"v1": DownloadFailed("v1", "unknown", "hong tam thoi")})
    m = tao_manager(bo, nguon)
    m.them("v1", "Bai mot")
    chay_toi_khi_yen(m, qtbot)
    qtbot.waitUntil(
        lambda: bo.kho.tat_ca()[0].status == TrangThai.THAT_BAI, timeout=5000
    )
    assert len(nguon.da_goi) == DownloadManager.SO_LAN_THU


def test_429_khong_tinh_la_mot_lan_thu(bo, qtbot):
    """429 khong phai loi cua bai hat ma la ca hang doi bi chan."""
    nguon = SourceGia({"v1": DownloadFailed("v1", "rate_limited", "429")})
    m = tao_manager(bo, nguon)
    m.them("v1", "Bai mot")
    m.dieu_phoi()
    qtbot.waitUntil(
        lambda: bo.kho.tat_ca()[0].status == TrangThai.CHO, timeout=5000
    )
    assert bo.kho.tat_ca()[0].attempts == 0


def test_429_thi_tam_dung_ca_hang_doi(bo, qtbot):
    nguon = SourceGia({"v1": DownloadFailed("v1", "rate_limited", "429")})
    m = tao_manager(bo, nguon)
    m.them("v1", "Bai mot")
    m.them("v2", "Bai hai")
    with qtbot.waitSignal(m.tam_dung, timeout=5000) as bat:
        m.dieu_phoi()
    assert bat.args[0] == DownloadManager.NGHI_KHI_429_GIAY
    assert m.dang_tam_dung() is True


def test_dang_tam_dung_thi_khong_giao_viec_moi(bo, qtbot):
    nguon = SourceGia({"v1": DownloadFailed("v1", "rate_limited", "429")})
    m = tao_manager(bo, nguon)
    m.them("v1", "Bai mot")
    m.them("v2", "Bai hai")
    m.dieu_phoi()
    qtbot.waitUntil(lambda: m.dang_tam_dung(), timeout=5000)
    da_goi_truoc = len(nguon.da_goi)
    m.dieu_phoi()
    qtbot.wait(100)
    assert len(nguon.da_goi) == da_goi_truoc


def test_thu_lai_dat_lai_va_chay_duoc_tiep(bo, qtbot):
    nguon = SourceGia({"v1": DownloadFailed("v1", "bot_check", "bi chan")})
    m = tao_manager(bo, nguon)
    muc_id = m.them_tra_id("v1", "Bai mot")
    chay_toi_khi_yen(m, qtbot)
    qtbot.waitUntil(
        lambda: bo.kho.tat_ca()[0].status == TrangThai.THAT_BAI, timeout=5000
    )

    nguon.loi_theo_video = {}
    m.thu_lai(muc_id)
    assert bo.kho.tat_ca()[0].attempts == 0
    m.dieu_phoi()
    qtbot.waitUntil(lambda: bo.library.exists("v1"), timeout=5000)


def test_bao_hang_doi_doi_khi_them(bo, qtbot):
    m = tao_manager(bo, SourceGia())
    with qtbot.waitSignal(m.hang_doi_doi, timeout=1000):
        m.them("v1", "Bai mot")


def test_worker_khong_cham_database_hay_widget():
    """Ket noi SQLite rang vao luong tao ra no; cham widget tu luong khac lam
    Qt sap. Doc bang cu phap chu khong quet chu: quet chu se khop ca chu nam
    trong docstring giai thich chinh quy tac do."""
    import ast
    import inspect
    import textwrap

    cay = ast.parse(textwrap.dedent(inspect.getsource(TaiWorker)))
    ten = {n.id for n in ast.walk(cay) if isinstance(n, ast.Name)}
    ten |= {n.attr for n in ast.walk(cay) if isinstance(n, ast.Attribute)}
    for cam in ("Library", "library", "QueueStore", "queue_store", "NewTrack"):
        assert cam not in ten, f"TaiWorker dang cham {cam}"
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_downloader.py -v`
Mong đợi: FAIL với `ModuleNotFoundError: No module named 'musicplayer.downloader'`

- [ ] **Bước 3: Viết downloader.py**

Tạo `src/musicplayer/downloader.py`:

```python
import logging

from PySide6.QtCore import QObject, QThread, QTimer, Signal, Slot

from musicplayer.config import load_config
from musicplayer.library import Library, NewTrack
from musicplayer.queue_store import QueueStore, TrangThai
from musicplayer.youtube_source import FATAL_ERRORS, DownloadFailed

log = logging.getLogger("musicplayer.downloader")


class TaiWorker(QObject):
    """Tai mot bai o luong rieng.

    Hai quy tac cung, lop nay KHONG duoc pham:

    1. Khong cham database. Ket noi SQLite bi rang vao luong tao ra no, dung
       o luong khac se nem ProgrammingError.
    2. Khong cham widget. Vi pham thi Qt sap hoac hong ngam tuy hom.

    Vi ca hai ly do do, lop nay chi nhan gia tri thuan va chi phat tin hieu.
    """

    xong = Signal(int, object)
    hong = Signal(int, str, str)
    tien_trinh = Signal(int, int)

    def __init__(self, source, music_dir, covers_dir, clients, parent=None):
        super().__init__(parent)
        self.source = source
        self.music_dir = music_dir
        self.covers_dir = covers_dir
        self.clients = clients

    @Slot(int, str)
    def tai(self, muc_id: int, video_id: str) -> None:
        def bao_tien_trinh(d: dict) -> None:
            if d.get("status") != "downloading":
                return
            tong = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            da = d.get("downloaded_bytes") or 0
            if tong:
                self.tien_trinh.emit(muc_id, int(da * 100 / tong))

        try:
            ket_qua = self.source.download(
                video_id,
                self.music_dir,
                self.covers_dir,
                self.clients,
                [bao_tien_trinh],
            )
        except DownloadFailed as exc:
            self.hong.emit(muc_id, exc.error_code, exc.message)
            return
        except Exception as exc:
            self.hong.emit(muc_id, "khong_ro", str(exc))
            return
        self.xong.emit(muc_id, ket_qua)


class DownloadManager(QObject):
    """Dieu phoi hang doi tai.

    Song o luong chinh va la NOI DUY NHAT ghi vao QueueStore lan Library.
    Worker xong viec thi phat tin hieu, manager moi ghi.
    """

    SO_SONG_SONG = 2
    SO_LAN_THU = 3
    NGHI_KHI_429_GIAY = 300

    hang_doi_doi = Signal()
    tien_trinh = Signal("qlonglong", "qlonglong")
    tai_xong = Signal(object)
    tam_dung = Signal(int)

    def __init__(self, library: Library, queue_store: QueueStore, tao_source,
                 parent=None):
        super().__init__(parent)
        self.library = library
        self.queue_store = queue_store
        self._tao_source = tao_source
        self._dang_chay: dict[int, tuple[QThread, TaiWorker]] = {}
        self._tam_dung_toi = None

        self._dong_ho = QTimer(self)
        self._dong_ho.timeout.connect(self.dieu_phoi)

    def bat_dau(self) -> None:
        so_don = self.queue_store.don_dang_tai_mo_coi()
        if so_don:
            log.info("Don %d ban ghi mac ket o downloading", so_don)
        self._dong_ho.start(2000)
        self.dieu_phoi()

    def dung(self) -> None:
        self._dong_ho.stop()
        for luong, _ in list(self._dang_chay.values()):
            luong.quit()
            luong.wait(2000)
        self._dang_chay.clear()

    def dang_tam_dung(self) -> bool:
        return self._tam_dung_toi is not None

    def them_tra_id(self, video_id: str, title_hint: str) -> int | None:
        if self.library.exists(video_id):
            log.info("Bo qua %s: da co trong thu vien", video_id)
            return None
        muc_id = self.queue_store.them(video_id, title_hint)
        if muc_id is not None:
            log.info("Xep hang %s (%s)", video_id, title_hint)
            self.hang_doi_doi.emit()
        return muc_id

    def them(self, video_id: str, title_hint: str) -> bool:
        return self.them_tra_id(video_id, title_hint) is not None

    def thu_lai(self, muc_id: int) -> None:
        self.queue_store.thu_lai(muc_id)
        self.hang_doi_doi.emit()

    def xoa(self, muc_id: int) -> None:
        self.queue_store.xoa(muc_id)
        self.hang_doi_doi.emit()

    def _het_tam_dung(self) -> None:
        self._tam_dung_toi = None
        log.info("Het tam dung, chay tiep hang doi")
        self.dieu_phoi()

    def dieu_phoi(self) -> None:
        if self.dang_tam_dung():
            return
        con_cho = self.SO_SONG_SONG - len(self._dang_chay)
        if con_cho <= 0:
            return

        config = load_config(self.library.paths)
        for muc in self.queue_store.lay_cho_xu_ly(con_cho):
            luong = QThread(self)
            worker = TaiWorker(
                self._tao_source(),
                self.library.paths.music_dir,
                self.library.paths.covers_dir,
                config["player_clients"],
            )
            worker.moveToThread(luong)
            worker.xong.connect(self._on_xong)
            worker.hong.connect(self._on_hong)
            worker.tien_trinh.connect(self.tien_trinh)
            # QThread.started phat ra TRONG luong moi, nen lambda noi truc
            # tiep vao no se chay o luong worker chu khong phai luong chinh.
            # Day la ngoai le duy nhat cho quy tac "goi thang thi chay o luong
            # goi" - va no dung chinh vi ly do do.
            luong.started.connect(
                lambda w=worker, m=muc: w.tai(m.id, m.video_id)
            )
            self._dang_chay[muc.id] = (luong, worker)
            log.info("Bat dau tai %s (lan thu %d)", muc.video_id, muc.attempts + 1)
            luong.start()
        self.hang_doi_doi.emit()

    def _don_luong(self, muc_id: int) -> None:
        cap = self._dang_chay.pop(muc_id, None)
        if cap is None:
            return
        luong, _ = cap
        luong.quit()
        luong.wait(2000)

    @Slot(int, object)
    def _on_xong(self, muc_id: int, ket_qua) -> None:
        self._don_luong(muc_id)
        try:
            self.library.add(
                NewTrack(
                    video_id=ket_qua.video_id,
                    title=ket_qua.title,
                    artist=ket_qua.artist,
                    duration_sec=ket_qua.duration_sec,
                    file_path=str(
                        ket_qua.file_path.relative_to(self.library.paths.music_dir)
                    ),
                    cover_path=ket_qua.cover_path.name if ket_qua.cover_path else None,
                    source="queue",
                )
            )
        except ValueError:
            pass  # da co trong thu vien
        self.queue_store.danh_dau_xong(muc_id)
        log.info("Tai xong %s", ket_qua.video_id)
        self.tai_xong.emit(ket_qua)
        self.hang_doi_doi.emit()
        self.dieu_phoi()

    @Slot(int, str, str)
    def _on_hong(self, muc_id: int, ma_loi: str, thong_bao: str) -> None:
        self._don_luong(muc_id)
        log.warning("Tai hong muc %d: %s - %s", muc_id, ma_loi, thong_bao[:200])

        if ma_loi == "rate_limited":
            # 429 khong tinh la mot lan thu: do khong phai loi cua bai hat ma
            # la ca hang doi bi chan. Tinh vao attempts se giet oan dung ba
            # bai xui xeo gap no dau tien.
            self.queue_store.tra_ve_cho(muc_id, tang_attempts=False)
            self._tam_dung_toi = True
            QTimer.singleShot(self.NGHI_KHI_429_GIAY * 1000, self._het_tam_dung)
            self.tam_dung.emit(self.NGHI_KHI_429_GIAY)
            self.hang_doi_doi.emit()
            return

        if ma_loi in FATAL_ERRORS:
            self.queue_store.danh_dau_that_bai(muc_id, ma_loi, thong_bao)
            self.hang_doi_doi.emit()
            return

        muc = next((m for m in self.queue_store.tat_ca() if m.id == muc_id), None)
        da_thu = (muc.attempts if muc else 0) + 1
        if da_thu >= self.SO_LAN_THU:
            self.queue_store.danh_dau_that_bai(muc_id, ma_loi, thong_bao)
        else:
            self.queue_store.tra_ve_cho(muc_id)
        self.hang_doi_doi.emit()
        self.dieu_phoi()
```

- [ ] **Bước 4: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_downloader.py -v`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 5: Commit**

```bash
git add src/musicplayer/downloader.py tests/test_downloader.py
git commit -m "feat: dieu phoi hang doi tai voi thu lai va gioi han song song"
```

---

### Task 3: Mục "Đang tải"

**Files:**
- Create: `src/musicplayer/ui/download_panel.py`
- Modify: `src/musicplayer/ui/main_window.py`
- Test: `tests/test_download_panel.py`

**Interfaces:**
- Consumes: `musicplayer.queue_store.MucHangDoi`, `musicplayer.queue_store.TrangThai`
- Produces: hàm `mo_ta_trang_thai(muc: MucHangDoi, phan_tram: int | None = None) -> str`; lớp `DownloadPanel(QWidget)` với tín hiệu `yeu_cau_thu_lai(int)`, `yeu_cau_xoa(int)`; các hàm `dat_muc(danh_sach: list[MucHangDoi]) -> None`, `dat_tien_trinh(muc_id: int, phan_tram: int) -> None`; các thuộc tính `danh_sach`, `nut_thu_lai`, `nut_xoa`

- [ ] **Bước 1: Viết test thất bại**

Tạo `tests/test_download_panel.py`:

```python
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

from musicplayer.queue_store import MucHangDoi, TrangThai  # noqa: E402
from musicplayer.ui.download_panel import (  # noqa: E402
    DownloadPanel,
    mo_ta_trang_thai,
)


def lam_muc(muc_id=1, status=TrangThai.CHO, ma_loi=None, attempts=0,
            title="Bai mot"):
    return MucHangDoi(
        id=muc_id,
        video_id=f"v{muc_id}",
        title_hint=title,
        status=str(status),
        error_code=ma_loi,
        error_message="chi tiet loi" if ma_loi else None,
        attempts=attempts,
        created_at="2026-09-13T00:00:00+00:00",
    )


@pytest.fixture
def bang(qtbot):
    p = DownloadPanel()
    qtbot.addWidget(p)
    return p


def test_mo_ta_dang_cho():
    assert "chờ" in mo_ta_trang_thai(lam_muc()).lower()


def test_mo_ta_dang_tai_khong_co_phan_tram():
    chu = mo_ta_trang_thai(lam_muc(status=TrangThai.DANG_TAI))
    assert "tải" in chu.lower()


def test_mo_ta_dang_tai_co_phan_tram():
    chu = mo_ta_trang_thai(lam_muc(status=TrangThai.DANG_TAI), phan_tram=45)
    assert "45" in chu


def test_mo_ta_that_bai_hien_ma_loi():
    chu = mo_ta_trang_thai(lam_muc(status=TrangThai.THAT_BAI, ma_loi="bot_check"))
    assert "bot_check" in chu


def test_mo_ta_hien_so_lan_thu_khi_lon_hon_khong():
    chu = mo_ta_trang_thai(lam_muc(attempts=2))
    assert "2" in chu


def test_mo_ta_khong_hien_so_lan_thu_khi_bang_khong():
    chu = mo_ta_trang_thai(lam_muc(attempts=0))
    assert "lần" not in chu.lower()


def test_hien_dung_so_dong(bang):
    bang.dat_muc([lam_muc(1), lam_muc(2), lam_muc(3)])
    assert bang.danh_sach.count() == 3


def test_danh_sach_rong_khong_no(bang):
    bang.dat_muc([])
    assert bang.danh_sach.count() == 0


def test_moi_dong_hien_title_hint(bang):
    bang.dat_muc([lam_muc(1, title="Nơi này có anh")])
    assert "Nơi này có anh" in bang.danh_sach.item(0).text()


def test_bam_thu_lai_phat_tin_hieu_dung_id(bang, qtbot):
    bang.dat_muc([lam_muc(7), lam_muc(8)])
    bang.danh_sach.setCurrentRow(1)
    with qtbot.waitSignal(bang.yeu_cau_thu_lai, timeout=1000) as bat:
        bang.nut_thu_lai.click()
    assert bat.args[0] == 8


def test_bam_xoa_phat_tin_hieu_dung_id(bang, qtbot):
    bang.dat_muc([lam_muc(7)])
    bang.danh_sach.setCurrentRow(0)
    with qtbot.waitSignal(bang.yeu_cau_xoa, timeout=1000) as bat:
        bang.nut_xoa.click()
    assert bat.args[0] == 7


def test_khong_chon_gi_ma_bam_thi_khong_no(bang):
    bang.dat_muc([lam_muc(1)])
    bang.danh_sach.setCurrentRow(-1)
    bang.nut_thu_lai.click()
    bang.nut_xoa.click()


def test_tien_trinh_cap_nhat_dong_dang_tai(bang):
    bang.dat_muc([lam_muc(5, status=TrangThai.DANG_TAI)])
    bang.dat_tien_trinh(5, 62)
    assert "62" in bang.danh_sach.item(0).text()


def test_tien_trinh_cua_muc_khac_khong_dung_toi(bang):
    bang.dat_muc([lam_muc(5, status=TrangThai.DANG_TAI)])
    truoc = bang.danh_sach.item(0).text()
    bang.dat_tien_trinh(999, 62)
    assert bang.danh_sach.item(0).text() == truoc
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_download_panel.py -v`
Mong đợi: FAIL với `ModuleNotFoundError: No module named 'musicplayer.ui.download_panel'`

- [ ] **Bước 3: Viết download_panel.py**

Tạo `src/musicplayer/ui/download_panel.py`:

```python
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from musicplayer.queue_store import MucHangDoi, TrangThai
from musicplayer.ui.theme import SO_DO

VAI_TRO_ID = Qt.ItemDataRole.UserRole + 1


def mo_ta_trang_thai(muc: MucHangDoi, phan_tram: int | None = None) -> str:
    """Doi mot muc hang doi thanh dong chu doc duoc."""
    if muc.status == TrangThai.CHO:
        chinh = "đang chờ"
    elif muc.status == TrangThai.DANG_TAI:
        chinh = f"đang tải {phan_tram}%" if phan_tram is not None else "đang tải"
    elif muc.status == TrangThai.THAT_BAI:
        chinh = f"thất bại: {muc.error_code or 'không rõ'}"
    else:
        chinh = "xong"

    if muc.attempts > 0:
        chinh += f" ({muc.attempts} lần thử)"
    return chinh


class DownloadPanel(QWidget):
    """Muc "Dang tai".

    Ban ghi hang doi KHONG phai Track - no co title_hint, status, error_code,
    attempts, va chua chac co file. Nen dung view rieng, khong dung lai
    TrackListView; ep hang doi vao khuon Track se phai bia ra thoi luong va
    duong dan khong ton tai.
    """

    yeu_cau_thu_lai = Signal(int)
    yeu_cau_xoa = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._muc: list[MucHangDoi] = []
        self._phan_tram: dict[int, int] = {}

        self.danh_sach = QListWidget()
        self.nhan_trong = QLabel("Hàng đợi trống.")
        self.nhan_trong.setObjectName("chu_mo")

        # Nut dat o duoi, tac dong len dong dang chon - khong phai moi dong mot
        # nut. Nut nhung trong tung dong cua QListView rat phien khi ve lai, va
        # cach chon-roi-bam da dung o SearchDialog nen nguoi dung quen roi.
        self.nut_thu_lai = QPushButton("Thử lại")
        self.nut_xoa = QPushButton("Xoá khỏi danh sách")
        self.nut_thu_lai.clicked.connect(self._on_thu_lai)
        self.nut_xoa.clicked.connect(self._on_xoa)

        hang_nut = QHBoxLayout()
        hang_nut.addWidget(self.nut_thu_lai)
        hang_nut.addWidget(self.nut_xoa)
        hang_nut.addStretch(1)

        goc = QVBoxLayout(self)
        goc.setContentsMargins(0, 0, 0, 0)
        goc.setSpacing(SO_DO["le"])
        goc.addWidget(self.nhan_trong)
        goc.addWidget(self.danh_sach, 1)
        goc.addLayout(hang_nut)

    def _id_dang_chon(self) -> int | None:
        muc = self.danh_sach.currentItem()
        if muc is None:
            return None
        return muc.data(VAI_TRO_ID)

    def _on_thu_lai(self) -> None:
        muc_id = self._id_dang_chon()
        if muc_id is not None:
            self.yeu_cau_thu_lai.emit(muc_id)

    def _on_xoa(self) -> None:
        muc_id = self._id_dang_chon()
        if muc_id is not None:
            self.yeu_cau_xoa.emit(muc_id)

    def _chu_cho_muc(self, muc: MucHangDoi) -> str:
        return f"{muc.title_hint} — {mo_ta_trang_thai(muc, self._phan_tram.get(muc.id))}"

    def dat_muc(self, danh_sach: list[MucHangDoi]) -> None:
        self._muc = list(danh_sach)
        self.danh_sach.clear()
        for muc in self._muc:
            dong = QListWidgetItem(self._chu_cho_muc(muc))
            dong.setData(VAI_TRO_ID, muc.id)
            self.danh_sach.addItem(dong)
        self.nhan_trong.setVisible(not self._muc)

    def dat_tien_trinh(self, muc_id: int, phan_tram: int) -> None:
        self._phan_tram[muc_id] = phan_tram
        for hang, muc in enumerate(self._muc):
            if muc.id == muc_id:
                self.danh_sach.item(hang).setText(self._chu_cho_muc(muc))
                return
```

- [ ] **Bước 4: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_download_panel.py -v`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 5: Thêm mục sidebar thứ ba**

Trong `src/musicplayer/ui/main_window.py`, sửa vòng lặp tạo sidebar để có ba mục:

```python
        for ten_hien, khoa in (
            ("Tất cả bài hát", "tat_ca"),
            ("Nghe gần đây", "gan_day"),
            ("Đang tải", "dang_tai"),
        ):
```

Thêm import ở đầu file:

```python
from musicplayer.ui.download_panel import DownloadPanel
```

Và thêm `QStackedWidget` vào khối import `PySide6.QtWidgets` đã có ở đầu file.

Trong `__init__`, ngay sau dòng tạo `self.danh_sach`, thêm bảng tải và một `QStackedWidget` để đổi qua lại:

```python
        self.bang_tai = DownloadPanel()
        self.chong = QStackedWidget()
        self.chong.addWidget(self.danh_sach)
        self.chong.addWidget(self.bang_tai)
```

Sửa dòng `giua.addWidget(self.danh_sach, 1)` thành:

```python
        giua.addWidget(self.chong, 1)
```

Sửa `doi_muc` để đổi trang:

```python
    def doi_muc(self, ten: str) -> None:
        self.muc_hien_tai = ten
        self.chong.setCurrentWidget(
            self.bang_tai if ten == "dang_tai" else self.danh_sach
        )
        self.o_tim.setEnabled(ten != "dang_tai")
        self.nap_lai_danh_sach()
```

Sửa `nap_lai_danh_sach` để không nạp danh sách bài khi đang xem mục tải:

```python
    def nap_lai_danh_sach(self) -> None:
        if self.muc_hien_tai == "dang_tai":
            return
        self.danh_sach.dat_tracks(self._tracks_hien_tai())
        dang = self.playback.queue.current
        self.danh_sach.dat_bai_dang_phat(dang.id if dang else None)
```

- [ ] **Bước 6: Chạy toàn bộ test**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/ -q`
Mong đợi: PASS toàn bộ. Test cũ của `main_window` vẫn phải xanh vì hai mục đầu không đổi hành vi.

- [ ] **Bước 7: Commit**

```bash
git add src/musicplayer/ui/download_panel.py src/musicplayer/ui/main_window.py tests/test_download_panel.py
git commit -m "feat: muc Dang tai trong sidebar"
```

---

### Task 4: SearchDialog chuyển sang xếp hàng

Task này đặt sau Task 3 có chủ đích: khi bỏ đường tải cũ đi thì phải đã có chỗ mới hiển thị tiến trình, không thì có một quãng app tải nhạc mà không cho người dùng thấy gì.

**Files:**
- Modify: `src/musicplayer/ui/search_dialog.py`
- Modify: `src/musicplayer/ui/main_window.py`
- Modify: `src/musicplayer/cli.py`
- Modify: `tests/test_search_dialog.py`

**Interfaces:**
- Consumes: `DownloadManager.them(video_id, title_hint) -> bool`
- Produces: `SearchDialog(library, parent=None, tao_source=None, xep_hang=None)` — `xep_hang` là hàm nhận `(video_id, title_hint)` trả `bool`; tín hiệu `da_xep_hang()` thay cho `da_them()`; `MainWindow.dat_download_manager(manager) -> None`

- [ ] **Bước 1: Sửa test cho hành vi mới**

Trong `tests/test_search_dialog.py`, thay ba test liên quan tới tải bằng các test sau. Xoá `test_chon_roi_tai_thi_them_vao_thu_vien`, `test_tien_trinh_duoc_cap_nhat`, `test_tai_that_bai_thi_hien_thong_bao`, `test_bai_da_co_thi_bao_chu_khong_tai_lai` và thêm:

```python
def test_chon_roi_bam_thi_xep_hang(qtbot, library):
    da_xep = []
    d = SearchDialog(
        library,
        tao_source=lambda: SourceGia(),
        xep_hang=lambda vid, ten: da_xep.append((vid, ten)) or True,
    )
    qtbot.addWidget(d)
    d.o_tim.setText("bai")
    d.nut_tim.click()
    qtbot.waitUntil(lambda: d.danh_sach.count() == 2, timeout=5000)

    d.danh_sach.setCurrentRow(0)
    with qtbot.waitSignal(d.da_xep_hang, timeout=2000):
        d.nut_tai.click()
    assert da_xep == [("v1", "Bai mot")]
    d.close()


def test_xep_hang_that_bai_thi_bao_ro(qtbot, library):
    d = SearchDialog(
        library,
        tao_source=lambda: SourceGia(),
        xep_hang=lambda vid, ten: False,
    )
    qtbot.addWidget(d)
    d.o_tim.setText("bai")
    d.nut_tim.click()
    qtbot.waitUntil(lambda: d.danh_sach.count() == 2, timeout=5000)

    d.danh_sach.setCurrentRow(0)
    d.nut_tai.click()
    assert "đã có" in d.nhan_trang_thai.text().lower()
    d.close()


def test_khong_chon_gi_ma_bam_thi_khong_no(qtbot, library):
    d = SearchDialog(library, tao_source=lambda: SourceGia(), xep_hang=lambda a, b: True)
    qtbot.addWidget(d)
    d.nut_tai.click()
    d.close()


def test_worker_khong_con_ham_tai():
    """Chi con mot duong tai trong du an: qua DownloadManager.

    Hai duong tai song song nghia la moi loi phai sua hai cho.
    """
    assert not hasattr(YouTubeWorker, "tai")
```

Đồng thời xoá test `test_worker_khong_cham_database` cũ nếu nó tham chiếu tới `tai`, và giữ nguyên `_ten_worker_dung_toi`, `test_worker_khong_cham_widget`.

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_search_dialog.py -v`
Mong đợi: FAIL — `SearchDialog` chưa nhận tham số `xep_hang`.

- [ ] **Bước 3: Sửa search_dialog.py**

Trong `src/musicplayer/ui/search_dialog.py`:

Xoá hoàn toàn phương thức `tai` và `_bao_tien_trinh` khỏi `YouTubeWorker`, cùng các tín hiệu `tien_trinh`, `tai_xong`. `YouTubeWorker` chỉ còn:

```python
class YouTubeWorker(QObject):
    """Chi con tim kiem. Viec tai da chuyen sang DownloadManager.

    Tim van can luong rieng vi goi mang: goi thang tren luong giao dien thi
    cua so do va Windows bao Not Responding.

    Khong cham widget va khong cham database - chi nhan gia tri thuan va chi
    phat tin hieu.
    """

    ket_qua_tim = Signal(list)
    that_bai = Signal(str, str)

    def __init__(self, source, parent=None):
        super().__init__(parent)
        self.source = source

    @Slot(str)
    def tim(self, query: str) -> None:
        try:
            self.ket_qua_tim.emit(filter_results(self.source.search(query)))
        except Exception as exc:
            self.that_bai.emit("tim_that_bai", str(exc))
```

Trong `SearchDialog`, đổi tín hiệu và hàm khởi tạo:

```python
class SearchDialog(QDialog):
    da_xep_hang = Signal()

    # Hai tin hieu nay la cach DUY NHAT dung de nho worker lam viec.
    # Goi thang self.worker.tim(...) se chay ngay tren luong giao dien du
    # worker da moveToThread - luc do QThread chi la trang tri va cua so van
    # do y nhu cu.
    yeu_cau_tim = Signal(str)

    def __init__(self, library: Library, parent=None, tao_source=None,
                 xep_hang=None):
        super().__init__(parent)
        self.library = library
        self._xep_hang = xep_hang
        self.setWindowTitle("Thêm nhạc")
        self.resize(520, 420)
```

Đổi nhãn nút và bỏ thanh tiến trình:

```python
        self.danh_sach = QListWidget()
        self.nut_tai = QPushButton("Xếp vào hàng đợi tải")
        self.nut_tai.clicked.connect(self._on_tai)

        self.nhan_trang_thai = QLabel("")
        self.nhan_trang_thai.setObjectName("chu_mo")

        goc = QVBoxLayout(self)
        goc.addLayout(hang_tim)
        goc.addWidget(self.danh_sach, 1)
        goc.addWidget(self.nhan_trang_thai)
        goc.addWidget(self.nut_tai)
```

Bỏ ba dòng nối tín hiệu đã xoá và dòng `self.yeu_cau_tai.connect(...)`, chỉ còn:

```python
        self.worker.ket_qua_tim.connect(self._on_co_ket_qua)
        self.worker.that_bai.connect(self._on_that_bai)
        self.yeu_cau_tim.connect(self.worker.tim)
        self.luong.start()
```

Và `YouTubeWorker` giờ chỉ nhận `source`:

```python
        self.worker = YouTubeWorker(nguon)
```

Thay `_on_tai` bằng:

```python
    def _on_tai(self) -> None:
        hang = self.danh_sach.currentRow()
        if not 0 <= hang < len(self._ket_qua):
            return
        chon = self._ket_qua[hang]
        if self._xep_hang is None or not self._xep_hang(chon.video_id, chon.title):
            self.nhan_trang_thai.setText("Bài này đã có trong thư viện hoặc hàng đợi.")
            return
        self.nhan_trang_thai.setText(f"Đã xếp hàng: {chon.title}")
        self.da_xep_hang.emit()
```

Xoá hai phương thức `_on_tien_trinh` và `_on_tai_xong`, và xoá import `NewTrack` cùng `load_config` nếu không còn dùng.

- [ ] **Bước 4: Nối vào MainWindow**

Trong `src/musicplayer/ui/main_window.py`, thêm phương thức:

```python
    def dat_download_manager(self, manager) -> None:
        self.download_manager = manager
        manager.hang_doi_doi.connect(self.nap_lai_hang_doi)
        manager.tien_trinh.connect(self.bang_tai.dat_tien_trinh)
        self.bang_tai.yeu_cau_thu_lai.connect(manager.thu_lai)
        self.bang_tai.yeu_cau_xoa.connect(manager.xoa)
        manager.tai_xong.connect(lambda _: self.nap_lai_danh_sach())
        self.nap_lai_hang_doi()

    def nap_lai_hang_doi(self) -> None:
        manager = getattr(self, "download_manager", None)
        if manager is None:
            return
        self.bang_tai.dat_muc(manager.queue_store.tat_ca())
```

Sửa `_on_them_nhac` để truyền hàm xếp hàng:

```python
    def _on_them_nhac(self) -> None:
        # Nap muon de cua so mo duoc ke ca khi chua co hop thoai tim kiem.
        from musicplayer.ui.search_dialog import SearchDialog

        manager = getattr(self, "download_manager", None)
        hop = SearchDialog(
            self.library,
            self,
            xep_hang=manager.them if manager is not None else None,
        )
        hop.da_xep_hang.connect(self.nap_lai_hang_doi)
        hop.exec()
```

- [ ] **Bước 5: Nối vào lệnh gui**

Trong `src/musicplayer/cli.py`, hàm `command_gui`, thêm import và khởi tạo. Ngay sau dòng `app.setQuitOnLastWindowClosed(False)`:

```python
    from musicplayer.downloader import DownloadManager
    from musicplayer.logging_setup import cai_dat_log
    from musicplayer.queue_store import QueueStore
    from musicplayer.ui.search_dialog import _tao_source_that

    cai_dat_log(library.paths)
```

Ngay sau dòng `cua_so.khoi_phuc_hinh_hoc_da_luu()`:

```python
    kho_hang_doi = QueueStore(library.paths)
    tai_ve = DownloadManager(
        library, kho_hang_doi, lambda: _tao_source_that(library)
    )
    cua_so.dat_download_manager(tai_ve)
    tai_ve.bat_dau()
```

Trong hàm `thoat`, thêm trước `app.quit()`:

```python
        tai_ve.dung()
        kho_hang_doi.dong()
```

Và sau `app.exec()`, trước `return ma`:

```python
    tai_ve.dung()
    kho_hang_doi.dong()
```

- [ ] **Bước 6: Chạy toàn bộ test**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/ -q`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 7: Commit**

```bash
git add src/musicplayer/ui/search_dialog.py src/musicplayer/ui/main_window.py src/musicplayer/cli.py tests/test_search_dialog.py
git commit -m "feat: SearchDialog xep hang thay vi tu tai"
```

---

### Task 5: cleanup_orphans

**Files:**
- Modify: `src/musicplayer/library.py`
- Test: `tests/test_cleanup.py`

**Interfaces:**
- Consumes: `musicplayer.library.Library`
- Produces: dataclass `KetQuaDon(ban_ghi_da_xoa: list[int], file_mo_coi: list[Path])`; phương thức `Library.cleanup_orphans() -> KetQuaDon`; hàm `video_id_tu_ten_file(ten: str) -> str | None`

- [ ] **Bước 1: Viết test thất bại**

Tạo `tests/test_cleanup.py`:

```python
import pytest

from musicplayer.library import Library, NewTrack, video_id_tu_ten_file
from musicplayer.paths import resolve_paths


@pytest.fixture
def library(tmp_path):
    (tmp_path / "data").mkdir()
    return Library(resolve_paths(tmp_path))


def tao_file(library, duong_dan_tuong_doi: str):
    tep = library.paths.music_dir / duong_dan_tuong_doi
    tep.parent.mkdir(parents=True, exist_ok=True)
    tep.write_bytes(b"gia lam file nhac")
    return tep


def test_doc_video_id_tu_ten_file():
    assert video_id_tu_ten_file("Noi nay co anh [FN7ALfpGxiI].m4a") == "FN7ALfpGxiI"


def test_ten_file_khong_co_video_id():
    assert video_id_tu_ten_file("bai khong ro.m4a") is None
    assert video_id_tu_ten_file("khong [].m4a") is None


def test_xoa_ban_ghi_tro_toi_file_da_mat(library):
    track_id = library.add(
        NewTrack("v1", "Bai mot", "Ca si", 200, "Ca si/Bai mot [v1].m4a", None, "search")
    )
    ket_qua = library.cleanup_orphans()
    assert ket_qua.ban_ghi_da_xoa == [track_id]
    assert library.all_tracks() == []


def test_giu_ban_ghi_co_file_that(library):
    tao_file(library, "Ca si/Bai mot [v1].m4a")
    library.add(
        NewTrack("v1", "Bai mot", "Ca si", 200, "Ca si/Bai mot [v1].m4a", None, "search")
    )
    ket_qua = library.cleanup_orphans()
    assert ket_qua.ban_ghi_da_xoa == []
    assert len(library.all_tracks()) == 1


def test_tim_ra_file_mo_coi(library):
    tep = tao_file(library, "Ca si/Bai la [vLA].m4a")
    ket_qua = library.cleanup_orphans()
    assert ket_qua.file_mo_coi == [tep]


def test_KHONG_BAO_GIO_xoa_file_mo_coi(library):
    """Xoa ban ghi tro toi file da mat thi vo hai, nhung xoa file nhac la mat
    vinh vien - biet dau nguoi dung tu chep vao."""
    tep = tao_file(library, "Ca si/Bai la [vLA].m4a")
    library.cleanup_orphans()
    assert tep.exists()


def test_bo_qua_file_khong_phai_nhac(library):
    tao_file(library, "Ca si/ghi chu.txt")
    assert library.cleanup_orphans().file_mo_coi == []


def test_bo_qua_thu_muc_tam(library):
    """music/.tmp la cho yt-dlp tai do, khong phai file mo coi."""
    tao_file(library, ".tmp/dang-tai.m4a")
    assert library.cleanup_orphans().file_mo_coi == []


def test_thu_muc_nhac_rong_khong_no(library):
    ket_qua = library.cleanup_orphans()
    assert ket_qua.ban_ghi_da_xoa == []
    assert ket_qua.file_mo_coi == []
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_cleanup.py -v`
Mong đợi: FAIL với `ImportError: cannot import name 'video_id_tu_ten_file'`

- [ ] **Bước 3: Viết code**

Trong `src/musicplayer/library.py`, thêm `import re` lên đầu file, và thêm hằng cùng hàm này ngay dưới `SCHEMA`:

```python
# Ten file nhac luon co dang "<Ten bai> [<video_id>].m4a" - Ke hoach 1 bat nhu
# vay dung de dung lai database duoc khi can.
_VIDEO_ID_TRONG_TEN = re.compile(r"\[([A-Za-z0-9_\-]{5,})\]\s*$")

DUOI_NHAC = {".m4a", ".mp3", ".opus", ".webm", ".ogg"}


def video_id_tu_ten_file(ten: str) -> str | None:
    khop = _VIDEO_ID_TRONG_TEN.search(Path(ten).stem)
    return khop.group(1) if khop else None
```

Thêm dataclass sau `AppState`:

```python
@dataclass
class KetQuaDon:
    ban_ghi_da_xoa: list[int]
    file_mo_coi: list[Path]
```

Thêm phương thức vào cuối lớp `Library`:

```python
    def cleanup_orphans(self) -> KetQuaDon:
        """Don hai chieu, nhung KHONG BAO GIO xoa file nhac.

        Xoa ban ghi tro toi file da mat thi vo hai - file di roi. Nhung xoa
        file nhac khong co trong database la mat vinh vien, ma biet dau nguoi
        dung tu chep vao. Nen ve thu hai chi bao cao lai de app moi hoi co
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
                    "DELETE FROM tracks WHERE id = ?", (track.id,)
                )
                da_xoa.append(track.id)
        if da_xoa:
            self._conn.commit()

        mo_coi = []
        if self.paths.music_dir.exists():
            for tep in sorted(self.paths.music_dir.rglob("*")):
                if not tep.is_file() or tep.suffix.lower() not in DUOI_NHAC:
                    continue
                # music/.tmp la cho yt-dlp tai do, khong phai file mo coi.
                if any(phan.startswith(".") for phan in tep.relative_to(
                    self.paths.music_dir
                ).parts):
                    continue
                if tep.resolve() not in duong_dan_da_biet:
                    mo_coi.append(tep)

        return KetQuaDon(ban_ghi_da_xoa=da_xoa, file_mo_coi=mo_coi)
```

- [ ] **Bước 4: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_cleanup.py -v`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 5: Thêm lệnh CLI để gọi tới nó**

Spec hứa app hiện `file_mo_coi` kèm nút "Nhập lại". Không có bước này thì `cleanup_orphans` là mã chết — không đường nào gọi tới.

Làm bằng lệnh CLI thay vì thêm màn hình mới: nó hợp với `add`, `list`, `find`, `play`, `gui` đã có, và là việc thỉnh thoảng mới làm chứ không phải thao tác hằng ngày.

Thêm vào `tests/test_cleanup.py`:

```python
def test_nhap_lai_dung_video_id_va_ten_tu_ten_file(library):
    tep = tao_file(library, "Sơn Tùng M-TP/Nơi này có anh [FN7ALfpGxiI].m4a")
    so = library.nhap_lai_file_mo_coi([tep])
    assert so == 1
    track = library.all_tracks()[0]
    assert track.video_id == "FN7ALfpGxiI"
    assert track.title == "Nơi này có anh"
    assert track.artist == "Sơn Tùng M-TP"
    assert track.source == "nhap_lai"


def test_nhap_lai_bo_qua_file_khong_co_video_id(library):
    tep = tao_file(library, "Ca si/bai khong ro.m4a")
    assert library.nhap_lai_file_mo_coi([tep]) == 0
    assert library.all_tracks() == []


def test_nhap_lai_khong_gay_khi_bai_da_co(library):
    tep = tao_file(library, "Ca si/Bai mot [v1].m4a")
    library.add(
        NewTrack("v1", "Bai mot", "Ca si", 200, "Ca si/Bai mot [v1].m4a", None, "search")
    )
    assert library.nhap_lai_file_mo_coi([tep]) == 0
```

Thêm vào cuối lớp `Library`:

```python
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
```

Thêm vào `src/musicplayer/cli.py`, ngay trước `def main`:

```python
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
```

Trong `main`, thêm lệnh con sau dòng đăng ký `gui`:

```python
    sub.add_parser("don", help="Don ban ghi mo coi va nhap lai file nhac la")
```

Và nhánh xử lý sau nhánh `gui`:

```python
    if args.command == "don":
        return command_don(library)
```

- [ ] **Bước 6: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_cleanup.py -v`
Mong đợi: PASS toàn bộ.

Kiểm lệnh đã đăng ký:

```bash
PYTHONPATH=src ./.venv/Scripts/python.exe -m musicplayer.cli --help
```

Mong đợi: có dòng `don`.

- [ ] **Bước 7: Commit**

```bash
git add src/musicplayer/library.py src/musicplayer/cli.py tests/test_cleanup.py
git commit -m "feat: cleanup_orphans khong xoa file nhac, kem lenh don"
```

---

### Task 6: Chạy thử đầu cuối

Task này không có test tự động — nó là bước nhìn bằng mắt.

**Files:** không sửa file nào, trừ khi phát hiện lỗi.

**Interfaces:**
- Consumes: toàn bộ
- Produces: không có

- [ ] **Bước 1: Mở rộng test offline**

Thêm vào cuối `tests/test_offline.py`:

```python
def test_mo_muc_dang_tai_khong_cham_mang(library, khong_co_mang, qtbot):
    """Mo muc Dang tai phai chay duoc ke ca khi mat mang hoan toan."""
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    from musicplayer.queue_store import QueueStore
    from musicplayer.ui.download_panel import DownloadPanel

    kho = QueueStore(library.paths)
    kho.them("v1", "Bai mot")
    bang = DownloadPanel()
    qtbot.addWidget(bang)
    bang.dat_muc(kho.tat_ca())
    assert bang.danh_sach.count() == 1
    kho.dong()
```

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_offline.py -v`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 2: Mở app và xếp hàng nhiều bài**

```bash
PYTHONPATH=src PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m musicplayer.cli gui
```

Bấm "+ Thêm nhạc", tìm và xếp **ít nhất bốn bài liên tiếp** mà không đóng hộp thoại. Kiểm:
- Mỗi lần bấm báo "Đã xếp hàng"
- Cửa sổ không đơ

- [ ] **Bước 3: Xem mục Đang tải**

Bấm sang mục "Đang tải". Kiểm:
- Thấy đủ bốn mục
- **Đúng hai mục ở trạng thái "đang tải"** cùng lúc, không phải bốn
- Phần trăm chạy
- Xong thì mục chuyển sang "xong" và bài xuất hiện ở "Tất cả bài hát"

- [ ] **Bước 4: Thử hàng đợi sống qua lần mở lại**

Xếp thêm vài bài rồi **thoát app ngay** qua menu khay khi chúng chưa tải xong. Mở lại app. Kiểm: các bài dở tự tải tiếp, không cần bấm gì.

- [ ] **Bước 5: Thử một bài chắc chắn hỏng**

Xếp một video có giới hạn độ tuổi hoặc chặn quốc gia nếu tìm được. Kiểm: nó thất bại **ngay**, không thử ba lần, và hiện mã lỗi thật ở mục "Đang tải". Bấm "Thử lại" thì nó quay về trạng thái chờ.

- [ ] **Bước 6: Kiểm file log**

```bash
type data\logs\app.log
```

Kiểm: có dòng ghi việc xếp hàng và tải, và **không có chuỗi nào bắt đầu bằng `AIza`**. Tìm nhanh:

```bash
findstr /C:"AIza" data\logs\app.log
```

Mong đợi: không tìm thấy dòng nào.

- [ ] **Bước 7: Chạy lại toàn bộ test lần cuối**

```bash
./.venv/Scripts/python.exe -m pytest tests/ -q
./.venv/Scripts/python.exe -m pytest -m "not audio" -q
```

- [ ] **Bước 8: Cập nhật ghi chép**

Ghi vào `docs/superpowers/notes/moi-truong.md` bất cứ điều bất ngờ nào phát hiện được.

- [ ] **Bước 9: Commit nếu có sửa**

```bash
git add -A
git commit -m "chore: chay thu dau cuoi ke hoach 3a"
```

---

## Sau kế hoạch này

**3b** — `LocalServer` cổng 47823 với xác thực token, extension Chrome (Manifest v3, JavaScript), theo dõi clipboard. Cả ba gọi `DownloadManager.them` của bản này.

**3c** — cập nhật yt-dlp lúc chạy với cờ `--use-bundled-ytdlp` để quay về bản cũ, và đóng gói portable bằng PyInstaller ở chế độ một thư mục.
