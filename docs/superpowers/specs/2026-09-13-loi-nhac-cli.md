# Kế hoạch 1: Lõi tải nhạc chạy bằng dòng lệnh

> **Dành cho worker tự động:** SUB-SKILL BẮT BUỘC: dùng superpowers:subagent-driven-development (khuyến nghị) hoặc superpowers:executing-plans để làm theo từng task. Các bước dùng cú pháp checkbox (`- [ ]`) để theo dõi.

**Mục tiêu:** Gõ một lệnh với tên bài hát, chọn từ danh sách kết quả, và có file nhạc kèm metadata sạch trong thư viện.

**Kiến trúc:** Ba module độc lập không phụ thuộc lẫn nhau — `metadata` xử lý chuỗi thuần, `library` quản lý SQLite và thư mục nhạc, `youtube_source` bọc yt-dlp và YouTube Data API. Một CLI mỏng nối chúng lại. Giao diện Qt và trình phát để ở kế hoạch 2, nên kế hoạch này không đụng tới PySide6.

**Tech Stack:** Python 3.14, yt-dlp, yt-dlp-getpot-wpc, google-api-python-client, ffmpeg, SQLite, pytest

**Spec:** `docs/superpowers/specs/2026-09-13-trinh-phat-nhac-offline-design.md`

## Ràng buộc toàn cục

- Python 3.14.x. Không dùng 3.10 (hết vòng đời tháng 10/2026) và không dùng 3.15 (còn rc).
- yt-dlp từ bản 2026.08.19 trở lên. Ghim mọi gói khác, riêng yt-dlp để trôi.
- ffmpeg: bản essentials của gyan.dev, đặt tại `ffmpeg/ffmpeg.exe` trong thư mục dự án. Không phụ thuộc PATH hệ thống.
- Khoá YouTube Data API đọc từ `data/config.json`. Không hardcode, không commit.
- Mọi đường dẫn nhạc lưu trong database ở dạng tương đối so với thư mục nhạc.
- Tên file nhạc luôn có dạng `<Tên bài> [<video_id>].m4a` để dựng lại database được khi cần.
- Chế độ portable: có thư mục `data` cạnh điểm vào thì dùng nó, không có thì dùng `%APPDATA%/MusicPlayer`.

## Cấu trúc file

| File | Trách nhiệm |
|---|---|
| `scripts/check_env.py` | Kiểm chứng môi trường, chạy một lần |
| `src/musicplayer/paths.py` | Xác định chế độ portable, trả về các đường dẫn |
| `src/musicplayer/metadata.py` | Chuẩn hoá tiêu đề, bỏ dấu tiếng Việt |
| `src/musicplayer/library.py` | SQLite và thư mục nhạc |
| `src/musicplayer/youtube_source.py` | yt-dlp và Data API |
| `src/musicplayer/cli.py` | Nối các phần, điểm vào |
| `tests/` | pytest |

---

### Task 1: Kiểm chứng môi trường

Task này không theo TDD vì nó là một phép thử, không phải tính năng. Nó tồn tại để trả lời hai câu hỏi rủi ro nhất trước khi viết bất cứ dòng code nào: trình duyệt nào trên máy này sinh được PO Token, và một bài nhạc thật có tải được không.

**Files:**
- Create: `scripts/check_env.py`
- Create: `requirements.txt`

**Interfaces:**
- Consumes: không có
- Produces: không có. Đầu ra là kết quả in ra màn hình.

- [ ] **Bước 1: Tạo môi trường ảo và cài thư viện**

```bash
python -m venv .venv
.venv\Scripts\activate
```

`requirements.txt`:

```
yt-dlp>=2026.8.19
yt-dlp-getpot-wpc
google-api-python-client==2.*
pytest==8.*
```

```bash
pip install -r requirements.txt
```

- [ ] **Bước 2: Tải ffmpeg**

Tải `ffmpeg-release-essentials.7z` từ https://www.gyan.dev/ffmpeg/builds/, giải nén, chép `bin/ffmpeg.exe` vào `ffmpeg/ffmpeg.exe` trong thư mục dự án.

- [ ] **Bước 3: Viết script kiểm chứng**

```python
import shutil
import subprocess
import sys
from pathlib import Path

FFMPEG = Path(__file__).parent.parent / "ffmpeg" / "ffmpeg.exe"
TEST_VIDEO = "https://www.youtube.com/watch?v=BaW_jenozKc"

BROWSERS = {
    "chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "brave": r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
    "edge": r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
}


def check_python():
    major, minor = sys.version_info[:2]
    ok = (major, minor) >= (3, 11)
    print(f"Python {major}.{minor}: {'OK' if ok else 'QUA CU'}")
    return ok


def check_ffmpeg():
    ok = FFMPEG.exists()
    print(f"ffmpeg tai {FFMPEG}: {'OK' if ok else 'KHONG TIM THAY'}")
    return ok


def check_browsers():
    found = {name: path for name, path in BROWSERS.items() if Path(path).exists()}
    for name in BROWSERS:
        print(f"{name}: {'co' if name in found else 'khong co'}")
    return found


def check_pot_provider():
    result = subprocess.run(
        [sys.executable, "-m", "yt_dlp", "-v", "--simulate", TEST_VIDEO],
        capture_output=True,
        text=True,
    )
    log = result.stdout + result.stderr
    has_provider = "PO Token Providers" in log and "wpc" in log
    print(f"Provider wpc duoc nap: {'OK' if has_provider else 'KHONG'}")
    if "Unable to fetch" in log or "PO Token" in log and not has_provider:
        print("  Canh bao: co nhac toi PO Token trong log, doc ky log ben duoi")
    return has_provider, log


def check_download():
    out = Path("tmp_check")
    out.mkdir(exist_ok=True)
    result = subprocess.run(
        [
            sys.executable, "-m", "yt_dlp",
            "-f", "bestaudio[ext=m4a]/bestaudio",
            "--extract-audio", "--audio-format", "m4a",
            "--ffmpeg-location", str(FFMPEG.parent),
            "-o", str(out / "%(id)s.%(ext)s"),
            TEST_VIDEO,
        ],
        capture_output=True,
        text=True,
    )
    files = list(out.glob("*.m4a"))
    ok = result.returncode == 0 and files
    print(f"Tai thu mot bai: {'OK' if ok else 'THAT BAI'}")
    if not ok:
        print(result.stderr[-2000:])
    else:
        print(f"  File: {files[0]} ({files[0].stat().st_size} bytes)")
    shutil.rmtree(out, ignore_errors=True)
    return bool(ok)


if __name__ == "__main__":
    print("=== Kiem chung moi truong ===")
    results = [check_python(), check_ffmpeg()]
    check_browsers()
    provider_ok, log = check_pot_provider()
    results.append(provider_ok)
    results.append(check_download())
    print("\n=== Ket qua ===")
    print("SAN SANG" if all(results) else "CON VAN DE, xem cac dong ben tren")
```

- [ ] **Bước 4: Chạy và đọc kết quả**

Chạy: `python scripts/check_env.py`

Kết quả mong đợi: dòng cuối in `SAN SANG`.

Nếu dòng tải thất bại, đọc phần lỗi in ra. Ba khả năng thường gặp: bản yt-dlp quá cũ (chạy `pip install -U yt-dlp`), không có Chrome nên provider không sinh được token (cài Chrome), hoặc IP bị đánh dấu (thử lại sau hoặc đổi mạng).

- [ ] **Bước 5: Thử Brave và Edge nếu không muốn cài Chrome**

Nếu bước 4 báo không có provider và bạn chỉ có Brave, chạy lại với biến môi trường trỏ vào file thực thi của Brave:

```bash
set WPC_BROWSER_PATH=C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe
python scripts/check_env.py
```

Ghi lại kết quả vào `docs/superpowers/notes/moi-truong.md`: trình duyệt nào chạy được, phiên bản yt-dlp đang dùng, ngày kiểm chứng. Nếu cả Brave lẫn Edge đều không chạy, cài Chrome và coi đó là phụ thuộc bắt buộc.

- [ ] **Bước 6: Commit**

```bash
git add requirements.txt scripts/check_env.py docs/superpowers/notes/moi-truong.md
git commit -m "chore: script kiem chung moi truong tai nhac"
```

---

### Task 2: Đường dẫn và chế độ portable

**Files:**
- Create: `src/musicplayer/paths.py`
- Test: `tests/test_paths.py`

**Interfaces:**
- Consumes: không có
- Produces: `AppPaths` với các thuộc tính `data_dir: Path`, `music_dir: Path`, `db_path: Path`, `covers_dir: Path`, `config_path: Path`; hàm `resolve_paths(base: Path) -> AppPaths`

- [ ] **Bước 1: Viết test thất bại**

```python
from pathlib import Path
from musicplayer.paths import resolve_paths


def test_portable_khi_co_thu_muc_data(tmp_path):
    (tmp_path / "data").mkdir()
    paths = resolve_paths(tmp_path)
    assert paths.data_dir == tmp_path / "data"
    assert paths.music_dir == tmp_path / "music"
    assert paths.db_path == tmp_path / "data" / "db.sqlite3"


def test_khong_portable_thi_dung_appdata(tmp_path, monkeypatch):
    fake_appdata = tmp_path / "AppData"
    monkeypatch.setenv("APPDATA", str(fake_appdata))
    paths = resolve_paths(tmp_path / "khong_co_data")
    assert paths.data_dir == fake_appdata / "MusicPlayer"


def test_tao_thu_muc_con_khi_thieu(tmp_path):
    (tmp_path / "data").mkdir()
    paths = resolve_paths(tmp_path)
    assert paths.covers_dir.exists()
    assert paths.music_dir.exists()
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `pytest tests/test_paths.py -v`
Mong đợi: FAIL với `ModuleNotFoundError: No module named 'musicplayer.paths'`

- [ ] **Bước 3: Viết code tối thiểu**

```python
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
```

- [ ] **Bước 4: Chạy test để xác nhận đạt**

Chạy: `pytest tests/test_paths.py -v`
Mong đợi: PASS cả ba test

- [ ] **Bước 5: Commit**

```bash
git add src/musicplayer/paths.py tests/test_paths.py
git commit -m "feat: xac dinh duong dan va che do portable"
```

---

### Task 3: Chuẩn hoá metadata

**Files:**
- Create: `src/musicplayer/metadata.py`
- Test: `tests/test_metadata.py`

**Interfaces:**
- Consumes: không có
- Produces: `strip_accents(text: str) -> str`, `normalize_title(raw_title: str, channel: str) -> tuple[str, str]` trả về `(artist, title)`, `safe_filename(text: str) -> str`

- [ ] **Bước 1: Viết test thất bại**

```python
import pytest
from musicplayer.metadata import strip_accents, normalize_title, safe_filename


def test_bo_dau_tieng_viet():
    assert strip_accents("Nơi này có anh") == "noi nay co anh"
    assert strip_accents("Đường tôi chở em về") == "duong toi cho em ve"


@pytest.mark.parametrize(
    "raw,channel,expected",
    [
        (
            "[MV] Nơi này có anh - Sơn Tùng M-TP | Official Music Video",
            "Sơn Tùng M-TP Official",
            ("Sơn Tùng M-TP", "Nơi này có anh"),
        ),
        (
            "buitruonglinh - Đường tôi chở em về (Official Audio)",
            "buitruonglinh",
            ("buitruonglinh", "Đường tôi chở em về"),
        ),
        (
            "Chạy về khóc với anh",
            "ERIK - Topic",
            ("ERIK", "Chạy về khóc với anh"),
        ),
    ],
)
def test_tach_nghe_si_va_ten_bai(raw, channel, expected):
    assert normalize_title(raw, channel) == expected


def test_ten_file_an_toan():
    assert safe_filename('Bài: "test" / hai') == "Bài test  hai"
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `pytest tests/test_metadata.py -v`
Mong đợi: FAIL với `ModuleNotFoundError`

- [ ] **Bước 3: Viết code tối thiểu**

```python
import re
import unicodedata

_JUNK = re.compile(
    r"(?i)\b(mv|m/v|official|audio|lyrics?|video|hd|full|4k|8k|visuali[sz]er)\b"
)
_CHANNEL_SUFFIX = re.compile(r"(?i)\s*(-\s*topic|official|vevo|music)\s*$")
_ILLEGAL = re.compile(r'[<>:"/\\|?*]')


def strip_accents(text: str) -> str:
    text = text.replace("đ", "d").replace("Đ", "D")
    decomposed = unicodedata.normalize("NFD", text)
    stripped = "".join(c for c in decomposed if unicodedata.category(c) != "Mn")
    return stripped.lower().strip()


def _drop_junk_brackets(text: str) -> str:
    def replace(match: re.Match) -> str:
        return "" if _JUNK.search(match.group(0)) else match.group(0)

    text = re.sub(r"\[[^\]]*\]", replace, text)
    text = re.sub(r"\([^)]*\)", replace, text)
    return text


def _clean_channel(channel: str) -> str:
    cleaned = _CHANNEL_SUFFIX.sub("", channel).strip()
    return cleaned or channel.strip()


def normalize_title(raw_title: str, channel: str) -> tuple[str, str]:
    text = _drop_junk_brackets(raw_title)
    text = text.split("|")[0]
    text = re.sub(r"\s+", " ", text).strip(" -–—")

    artist_from_channel = _clean_channel(channel)
    channel_key = strip_accents(artist_from_channel)

    parts = [p.strip() for p in re.split(r"\s+[-–—]\s+", text, maxsplit=1)]
    if len(parts) == 2 and all(parts):
        left, right = parts
        if strip_accents(left) == channel_key:
            return left, right
        if strip_accents(right) == channel_key:
            return right, left
        return left, right

    return artist_from_channel, text


def safe_filename(text: str) -> str:
    cleaned = _ILLEGAL.sub("", text)
    return re.sub(r"\s+", " ", cleaned).strip()[:120]
```

- [ ] **Bước 4: Chạy test để xác nhận đạt**

Chạy: `pytest tests/test_metadata.py -v`
Mong đợi: PASS cả năm trường hợp

- [ ] **Bước 5: Commit**

```bash
git add src/musicplayer/metadata.py tests/test_metadata.py
git commit -m "feat: chuan hoa tieu de va bo dau tieng Viet"
```

---

### Task 4: Thư viện nhạc

**Files:**
- Create: `src/musicplayer/library.py`
- Test: `tests/test_library.py`

**Interfaces:**
- Consumes: `musicplayer.paths.AppPaths`, `musicplayer.metadata.strip_accents`
- Produces: lớp `Library(paths: AppPaths)` với `exists(video_id: str) -> bool`, `add(track: NewTrack) -> int`, `search(query: str) -> list[Track]`, `all_tracks() -> list[Track]`, `remove(track_id: int, delete_file: bool) -> None`; dataclass `NewTrack(video_id, title, artist, duration_sec, file_path, cover_path, source)` và `Track` có thêm `id` và `added_at`

- [ ] **Bước 1: Viết test thất bại**

```python
import pytest
from musicplayer.library import Library, NewTrack
from musicplayer.paths import resolve_paths


@pytest.fixture
def library(tmp_path):
    (tmp_path / "data").mkdir()
    return Library(resolve_paths(tmp_path))


def make_track(video_id="abc123", title="Nơi này có anh", artist="Sơn Tùng M-TP"):
    return NewTrack(
        video_id=video_id,
        title=title,
        artist=artist,
        duration_sec=249,
        file_path=f"{artist}/{title} [{video_id}].m4a",
        cover_path=f"{video_id}.jpg",
        source="search",
    )


def test_them_va_kiem_tra_ton_tai(library):
    assert library.exists("abc123") is False
    library.add(make_track())
    assert library.exists("abc123") is True


def test_khong_them_trung_video_id(library):
    library.add(make_track())
    with pytest.raises(ValueError):
        library.add(make_track())


def test_tim_kiem_khong_dau(library):
    library.add(make_track())
    assert len(library.search("noi nay")) == 1
    assert len(library.search("NƠI NÀY")) == 1
    assert len(library.search("son tung")) == 1
    assert len(library.search("khong co bai nay")) == 0


def test_xoa_ban_ghi(library):
    track_id = library.add(make_track())
    library.remove(track_id, delete_file=False)
    assert library.exists("abc123") is False
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `pytest tests/test_library.py -v`
Mong đợi: FAIL với `ModuleNotFoundError`

- [ ] **Bước 3: Viết code tối thiểu**

```python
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
```

- [ ] **Bước 4: Chạy test để xác nhận đạt**

Chạy: `pytest tests/test_library.py -v`
Mong đợi: PASS cả bốn test

- [ ] **Bước 5: Commit**

```bash
git add src/musicplayer/library.py tests/test_library.py
git commit -m "feat: thu vien nhac tren SQLite"
```

---

### Task 5: Tìm kiếm qua YouTube Data API

**Files:**
- Create: `src/musicplayer/youtube_source.py`
- Create: `src/musicplayer/config.py`
- Test: `tests/test_search.py`

**Interfaces:**
- Consumes: `musicplayer.paths.AppPaths`
- Produces: dataclass `SearchResult(video_id, title, channel, duration_sec, view_count)`; `YouTubeSource(api_key: str, ffmpeg_dir: Path)` với `search(query: str, limit: int = 8) -> list[SearchResult]`; hàm `load_config(paths: AppPaths) -> dict`

- [ ] **Bước 1: Viết test thất bại**

Test này không gọi mạng thật — nó bơm sẵn một client giả để kiểm tra phần lọc và chuyển đổi dữ liệu.

```python
from musicplayer.youtube_source import YouTubeSource, parse_duration, filter_results, SearchResult


def test_doc_thoi_luong_iso8601():
    assert parse_duration("PT4M9S") == 249
    assert parse_duration("PT1H2M3S") == 3723
    assert parse_duration("PT45S") == 45


def test_loc_bo_video_qua_dai_va_tieu_de_lap():
    results = [
        SearchResult("a", "Nơi này có anh", "Sơn Tùng", 249, 1000),
        SearchResult("b", "Nơi này có anh 1 hour loop", "Ai đó", 3600, 500),
        SearchResult("c", "Nơi này có anh nightcore", "Ai đó", 200, 50),
        SearchResult("d", "Mix nhạc 2 tiếng", "Ai đó", 7200, 10),
    ]
    kept = filter_results(results)
    assert [r.video_id for r in kept] == ["a"]


def test_tat_bo_loc_thi_giu_nguyen():
    results = [SearchResult("b", "1 hour loop", "Ai đó", 3600, 500)]
    assert filter_results(results, enabled=False) == results
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `pytest tests/test_search.py -v`
Mong đợi: FAIL với `ModuleNotFoundError`

- [ ] **Bước 3: Viết code tối thiểu**

`src/musicplayer/config.py`:

```python
import json

from musicplayer.paths import AppPaths

DEFAULTS = {
    "youtube_api_key": "",
    "filter_search_results": True,
    "player_clients": ["default", "web_safari", "tv", "web_embedded"],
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
```

`src/musicplayer/youtube_source.py`:

```python
import re
from dataclasses import dataclass
from pathlib import Path

from googleapiclient.discovery import build

_DURATION = re.compile(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?")
_SPAM = re.compile(r"(?i)\b(1 ?hour|loop|nightcore|sped ?up|slowed|mix)\b")
MAX_DURATION_SEC = 900


@dataclass(frozen=True)
class SearchResult:
    video_id: str
    title: str
    channel: str
    duration_sec: int
    view_count: int


def parse_duration(iso: str) -> int:
    match = _DURATION.fullmatch(iso)
    if match is None:
        return 0
    hours, minutes, seconds = (int(g) if g else 0 for g in match.groups())
    return hours * 3600 + minutes * 60 + seconds


def filter_results(results: list[SearchResult], enabled: bool = True) -> list[SearchResult]:
    if not enabled:
        return results
    return [
        r
        for r in results
        if r.duration_sec <= MAX_DURATION_SEC and not _SPAM.search(r.title)
    ]


class YouTubeSource:
    def __init__(self, api_key: str, ffmpeg_dir: Path):
        self.api_key = api_key
        self.ffmpeg_dir = ffmpeg_dir
        self._youtube = build("youtube", "v3", developerKey=api_key)

    def search(self, query: str, limit: int = 8) -> list[SearchResult]:
        found = (
            self._youtube.search()
            .list(q=query, part="id", type="video", maxResults=limit)
            .execute()
        )
        video_ids = [item["id"]["videoId"] for item in found.get("items", [])]
        if not video_ids:
            return []

        details = (
            self._youtube.videos()
            .list(id=",".join(video_ids), part="snippet,contentDetails,statistics")
            .execute()
        )
        results = [
            SearchResult(
                video_id=item["id"],
                title=item["snippet"]["title"],
                channel=item["snippet"]["channelTitle"],
                duration_sec=parse_duration(item["contentDetails"]["duration"]),
                view_count=int(item["statistics"].get("viewCount", 0)),
            )
            for item in details.get("items", [])
        ]
        return results
```

- [ ] **Bước 4: Chạy test để xác nhận đạt**

Chạy: `pytest tests/test_search.py -v`
Mong đợi: PASS cả ba test

- [ ] **Bước 5: Kiểm chứng bằng mạng thật**

Dán khoá API vào `data/config.json`, rồi chạy trong Python:

```python
from pathlib import Path
from musicplayer.config import load_config
from musicplayer.paths import resolve_paths
from musicplayer.youtube_source import YouTubeSource, filter_results

paths = resolve_paths(Path("."))
config = load_config(paths)
source = YouTubeSource(config["youtube_api_key"], Path("ffmpeg"))
for r in filter_results(source.search("Nơi này có anh")):
    print(r.video_id, r.duration_sec, r.channel, r.title)
```

Mong đợi: in ra vài dòng kết quả, không có video nào dài quá 15 phút.

- [ ] **Bước 6: Commit**

```bash
git add src/musicplayer/youtube_source.py src/musicplayer/config.py tests/test_search.py
git commit -m "feat: tim kiem qua YouTube Data API"
```

---

### Task 6: Tải nhạc với cơ chế thử nhiều client

**Files:**
- Modify: `src/musicplayer/youtube_source.py`
- Test: `tests/test_download.py`

**Interfaces:**
- Consumes: `SearchResult`, `musicplayer.metadata.normalize_title`, `musicplayer.metadata.safe_filename`
- Produces: dataclass `DownloadResult(video_id, title, artist, duration_sec, file_path, cover_path)`; phương thức `YouTubeSource.download(video_id: str, music_dir: Path, covers_dir: Path, clients: list[str]) -> DownloadResult`; ngoại lệ `DownloadFailed(video_id, error_code, message)`

- [ ] **Bước 1: Viết test thất bại**

```python
import pytest
from musicplayer.youtube_source import (
    YouTubeSource, DownloadFailed, build_ydl_opts, classify_error,
)


def test_tuy_chon_ydl_co_client_va_ffmpeg(tmp_path):
    opts = build_ydl_opts("web_safari", tmp_path / "out.%(ext)s", tmp_path / "ffmpeg")
    assert opts["extractor_args"]["youtube"]["player_client"] == ["web_safari"]
    assert str(tmp_path / "ffmpeg") == opts["ffmpeg_location"]
    assert "bestaudio" in opts["format"]


@pytest.mark.parametrize(
    "message,expected",
    [
        ("HTTP Error 429: Too Many Requests", "rate_limited"),
        ("Sign in to confirm you're not a bot", "bot_check"),
        ("Video unavailable. This video is age-restricted", "age_restricted"),
        ("Requested format is not available", "format_unavailable"),
        ("Cai gi do la lam", "unknown"),
    ],
)
def test_phan_loai_loi(message, expected):
    assert classify_error(message) == expected


def test_thu_lan_luot_cac_client(tmp_path, monkeypatch):
    goi = []

    def fake_try(self, video_id, client, music_dir, covers_dir):
        goi.append(client)
        if client != "tv":
            raise DownloadFailed(video_id, "format_unavailable", "khong co dinh dang")
        return "xong"

    monkeypatch.setattr(YouTubeSource, "_try_download", fake_try)
    source = YouTubeSource.__new__(YouTubeSource)
    source.ffmpeg_dir = tmp_path
    ket_qua = source.download("abc", tmp_path, tmp_path, ["default", "web_safari", "tv"])
    assert ket_qua == "xong"
    assert goi == ["default", "web_safari", "tv"]


def test_bao_loi_khi_moi_client_deu_that_bai(tmp_path, monkeypatch):
    def fake_try(self, video_id, client, music_dir, covers_dir):
        raise DownloadFailed(video_id, "bot_check", "bi chan")

    monkeypatch.setattr(YouTubeSource, "_try_download", fake_try)
    source = YouTubeSource.__new__(YouTubeSource)
    source.ffmpeg_dir = tmp_path
    with pytest.raises(DownloadFailed) as loi:
        source.download("abc", tmp_path, tmp_path, ["default", "tv"])
    assert loi.value.error_code == "bot_check"
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `pytest tests/test_download.py -v`
Mong đợi: FAIL với `ImportError: cannot import name 'DownloadFailed'`

- [ ] **Bước 3: Viết code tối thiểu**

Thêm vào `src/musicplayer/youtube_source.py`:

```python
import shutil

import yt_dlp

from musicplayer.metadata import normalize_title, safe_filename

_ERROR_PATTERNS = [
    ("rate_limited", re.compile(r"(?i)429|too many requests")),
    ("bot_check", re.compile(r"(?i)not a bot|sign in to confirm")),
    ("age_restricted", re.compile(r"(?i)age.restricted|age.gate")),
    ("drm", re.compile(r"(?i)drm")),
    ("region_blocked", re.compile(r"(?i)not available in your country")),
    ("format_unavailable", re.compile(r"(?i)requested format is not available")),
]


class DownloadFailed(Exception):
    def __init__(self, video_id: str, error_code: str, message: str):
        super().__init__(f"{video_id}: {error_code} - {message}")
        self.video_id = video_id
        self.error_code = error_code
        self.message = message


@dataclass
class DownloadResult:
    video_id: str
    title: str
    artist: str
    duration_sec: int
    file_path: Path
    cover_path: Path | None


def classify_error(message: str) -> str:
    for code, pattern in _ERROR_PATTERNS:
        if pattern.search(message):
            return code
    return "unknown"


def build_ydl_opts(client: str, outtmpl: Path, ffmpeg_dir: Path) -> dict:
    return {
        "format": "bestaudio[ext=m4a]/bestaudio/best",
        "outtmpl": str(outtmpl),
        "ffmpeg_location": str(ffmpeg_dir),
        "writethumbnail": True,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "extractor_args": {"youtube": {"player_client": [client]}},
        "postprocessors": [
            {"key": "FFmpegExtractAudio", "preferredcodec": "m4a"},
            {"key": "FFmpegMetadata"},
        ],
    }
```

Và hai phương thức trong `YouTubeSource`:

```python
    def _try_download(
        self, video_id: str, client: str, music_dir: Path, covers_dir: Path
    ) -> DownloadResult:
        staging = music_dir / ".tmp"
        staging.mkdir(parents=True, exist_ok=True)
        outtmpl = staging / "%(id)s.%(ext)s"
        opts = build_ydl_opts(client, outtmpl, self.ffmpeg_dir)

        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(
                    f"https://www.youtube.com/watch?v={video_id}", download=True
                )
        except Exception as exc:
            shutil.rmtree(staging, ignore_errors=True)
            raise DownloadFailed(video_id, classify_error(str(exc)), str(exc)) from exc

        audio = next(staging.glob(f"{video_id}.m4a"), None)
        if audio is None:
            shutil.rmtree(staging, ignore_errors=True)
            raise DownloadFailed(video_id, "no_output_file", "khong tao ra file m4a")

        artist, title = normalize_title(info.get("title", ""), info.get("uploader", ""))
        artist_dir = music_dir / safe_filename(artist)
        artist_dir.mkdir(parents=True, exist_ok=True)
        final = artist_dir / f"{safe_filename(title)} [{video_id}].m4a"
        shutil.move(str(audio), final)

        cover = None
        for thumb in staging.glob(f"{video_id}.*"):
            if thumb.suffix.lower() in {".jpg", ".webp", ".png"}:
                cover = covers_dir / f"{video_id}{thumb.suffix.lower()}"
                covers_dir.mkdir(parents=True, exist_ok=True)
                shutil.move(str(thumb), cover)
                break
        shutil.rmtree(staging, ignore_errors=True)

        return DownloadResult(
            video_id=video_id,
            title=title,
            artist=artist,
            duration_sec=int(info.get("duration") or 0),
            file_path=final,
            cover_path=cover,
        )

    def download(
        self, video_id: str, music_dir: Path, covers_dir: Path, clients: list[str]
    ) -> DownloadResult:
        last_error: DownloadFailed | None = None
        for client in clients:
            try:
                return self._try_download(video_id, client, music_dir, covers_dir)
            except DownloadFailed as exc:
                last_error = exc
                if exc.error_code in {"age_restricted", "region_blocked", "drm"}:
                    raise
        raise last_error
```

- [ ] **Bước 4: Chạy test để xác nhận đạt**

Chạy: `pytest tests/test_download.py -v`
Mong đợi: PASS cả bảy trường hợp

- [ ] **Bước 5: Kiểm chứng bằng mạng thật**

```python
from pathlib import Path
from musicplayer.youtube_source import YouTubeSource

source = YouTubeSource.__new__(YouTubeSource)
source.ffmpeg_dir = Path("ffmpeg")
ket_qua = source.download(
    "BaW_jenozKc", Path("music"), Path("data/covers"),
    ["default", "web_safari", "tv"],
)
print(ket_qua)
```

Mong đợi: file m4a xuất hiện trong `music/`, thư mục `music/.tmp` đã được dọn sạch.

- [ ] **Bước 6: Commit**

```bash
git add src/musicplayer/youtube_source.py tests/test_download.py
git commit -m "feat: tai nhac voi co che thu nhieu client"
```

---

### Task 7: Nối lại thành CLI

**Files:**
- Create: `src/musicplayer/cli.py`
- Test: `tests/test_cli.py`

**Interfaces:**
- Consumes: toàn bộ các task trước
- Produces: `main(argv: list[str] | None = None) -> int`; lệnh `add <tên bài>`, `list`, `find <từ khoá>`

- [ ] **Bước 1: Viết test thất bại**

```python
from musicplayer.cli import format_result_line
from musicplayer.youtube_source import SearchResult


def test_dinh_dang_dong_ket_qua():
    result = SearchResult("abc123", "Nơi này có anh", "Sơn Tùng M-TP", 249, 1234567)
    dong = format_result_line(1, result)
    assert dong.startswith("1.")
    assert "4:09" in dong
    assert "Sơn Tùng M-TP" in dong
    assert "1,234,567" in dong
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `pytest tests/test_cli.py -v`
Mong đợi: FAIL với `ModuleNotFoundError`

- [ ] **Bước 3: Viết code tối thiểu**

```python
import argparse
import sys
from pathlib import Path

from musicplayer.config import load_config
from musicplayer.library import Library, NewTrack
from musicplayer.paths import resolve_paths
from musicplayer.youtube_source import (
    DownloadFailed, SearchResult, YouTubeSource, filter_results,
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
    source = YouTubeSource(config["youtube_api_key"], Path("ffmpeg"))
    return command_add(source, library, config, " ".join(args.query))


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Bước 4: Chạy test để xác nhận đạt**

Chạy: `pytest tests/ -v`
Mong đợi: PASS toàn bộ

- [ ] **Bước 5: Chạy thử thật đầu cuối**

```bash
python -m musicplayer.cli add "Nơi này có anh"
python -m musicplayer.cli list
python -m musicplayer.cli find "noi nay"
```

Mong đợi: lệnh đầu hiện danh sách chọn rồi tải về; lệnh hai liệt kê bài vừa thêm; lệnh ba tìm thấy bài đó dù gõ không dấu. Rút mạng rồi chạy lại lệnh hai và ba để xác nhận chúng không cần internet.

- [ ] **Bước 6: Commit**

```bash
git add src/musicplayer/cli.py tests/test_cli.py
git commit -m "feat: CLI tim, tai va liet ke thu vien"
```

---

## Sau kế hoạch này

Kế hoạch 2 bổ sung `Player`, giao diện Qt, bảng `app_state` để nhớ bài đang nghe, khay hệ thống và phím media.

Kế hoạch 3 bổ sung bảng `download_queue` cùng cơ chế thử lại và giới hạn tải song song, `LocalServer`, extension Chrome, theo dõi clipboard, cập nhật yt-dlp lúc chạy, và đóng gói portable bằng PyInstaller.

Ba phần của spec chưa có task nào trong kế hoạch 1, đây là nơi chúng thuộc về: `download_queue` và `app_state` ở kế hoạch 2 và 3 như trên; `Library.cleanup_orphans` đi kèm kế hoạch 3 vì nó chỉ có ý nghĩa khi đã có hàng đợi tải sinh ra file rác.
