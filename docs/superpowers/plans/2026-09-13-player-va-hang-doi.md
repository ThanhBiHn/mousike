# Kế hoạch 2a: Phát nhạc và hàng đợi

> **Dành cho worker tự động:** SUB-SKILL BẮT BUỘC: dùng superpowers:subagent-driven-development (khuyến nghị) hoặc superpowers:executing-plans để làm theo từng task. Các bước dùng cú pháp checkbox (`- [ ]`) để theo dõi.

**Mục tiêu:** Nghe được nhạc đã tải bằng dòng lệnh, điều khiển bằng phím, và nhớ được đang nghe bài nào tới giây thứ mấy khi tắt đi mở lại.

**Kiến trúc:** Bốn khối phụ thuộc một chiều. `Queue` là Python thuần không biết Qt nên test được 100%. `Player` là vỏ mỏng bọc `QMediaPlayer`. `Playback` nối Queue, Player và Library lại — đây là khối mà kế hoạch 2b sẽ dùng lại nguyên vẹn. CLI chỉ là lớp mỏng trên cùng.

**Tech Stack:** Python 3.14, PySide6 6.11.2, pytest, pytest-qt, SQLite

**Spec:** `docs/superpowers/specs/2026-09-13-player-va-hang-doi-design.md`

## Ràng buộc toàn cục

- Python 3.14.x. Gọi bằng `py -3.14` hoặc `./.venv/Scripts/python.exe` — `python` không có trên PATH máy này.
- PySide6 phải là bản phát hành wheel `cp310-abi3` (6.11.2 trở lên) để chạy được trên 3.14.
- `Queue` tuyệt đối không được import bất cứ thứ gì từ PySide6.
- `Player` không được đọc database, không được chạm mạng.
- Âm lượng nhận vào thang 0-100, đổi sang tuyến tính bằng `QtAudio.convertVolume` trước khi đưa cho `QAudioOutput`.
- Mọi đường dẫn nhạc trong database là tương đối so với thư mục nhạc; ghép lại bằng `paths.music_dir / file_path`.
- Bảng `app_state` thêm bằng `CREATE TABLE IF NOT EXISTS`. Database hiện tại đã có dữ liệu, không được dựng lại.
- Chạy test bằng `./.venv/Scripts/python.exe -m pytest`.
- **Cảnh báo về heredoc:** khi viết file bằng `cat <<'EOF'` trong bash, dấu gạch ngược đôi bị nuốt mất một cái. Kế hoạch 1 đã dính lỗi này ở `_ILLEGAL`. Với file có dấu gạch ngược hoặc nháy đơn, dùng công cụ ghi file thay vì heredoc.

## Cấu trúc file

| File | Trách nhiệm |
|---|---|
| `src/musicplayer/queue.py` | Hàng đợi, lặp, ngẫu nhiên. Python thuần. |
| `src/musicplayer/player.py` | Vỏ bọc `QMediaPlayer`. Chỉ phát file. |
| `src/musicplayer/playback.py` | Nối Queue + Player + Library, lưu trạng thái. |
| `src/musicplayer/library.py` | Sửa: thêm `AppState`, `load_state`, `save_state`. |
| `src/musicplayer/cli.py` | Sửa: thêm lệnh `play`. |
| `src/musicplayer/keyboard.py` | Đọc phím không chặn trên Windows. |
| `tests/conftest.py` | Sinh file m4a mẫu bằng ffmpeg. |
| `scripts/check_audio.py` | Kiểm chứng `QMediaPlayer` phát được m4a. |

---

### Task 1: Kiểm chứng phát được nhạc

Task này không theo TDD vì nó là một phép thử, không phải tính năng. Nó trả lời câu hỏi rủi ro nhất trước khi viết dòng code nào: `QMediaPlayer` trên máy này có giải mã được AAC trong m4a không. Kế hoạch 1 đã chứng minh giá trị của bước này — cả ba vấn đề môi trường tìm ra đều không nằm trong dự đoán.

**Files:**
- Create: `scripts/check_audio.py`
- Modify: `requirements.txt`

**Interfaces:**
- Consumes: không có
- Produces: không có. Đầu ra là kết quả in ra màn hình và tiếng nhạc nghe được.

- [ ] **Bước 1: Thêm phụ thuộc**

Thêm hai dòng vào `requirements.txt`:

```
PySide6==6.11.*
pytest-qt==4.*
```

Cài:

```bash
./.venv/Scripts/python.exe -m pip install -r requirements.txt
```

- [ ] **Bước 2: Chạy lại script vá nodriver**

Bước cài ở trên có thể đã cài lại nodriver và làm hỏng PO Token. Chạy:

```bash
./.venv/Scripts/python.exe scripts/fix_nodriver_encoding.py
```

Mong đợi: in `Kiem chung: import nodriver OK`.

- [ ] **Bước 3: Viết script kiểm chứng**

Tạo `scripts/check_audio.py`:

```python
import sys
from pathlib import Path

from PySide6.QtCore import QTimer, QUrl
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import QApplication

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from musicplayer.library import Library
from musicplayer.paths import resolve_paths


def main() -> int:
    paths = resolve_paths(Path("."))
    library = Library(paths)
    tracks = library.all_tracks()
    if not tracks:
        print("Thu vien trong. Chay 'add' de tai mot bai truoc.")
        return 1

    track = tracks[0]
    file_path = paths.music_dir / track.file_path
    print(f"Bai thu: {track.artist} - {track.title}")
    print(f"File   : {file_path}")
    print(f"Ton tai: {file_path.exists()}")
    if not file_path.exists():
        return 1

    app = QApplication(sys.argv)
    player = QMediaPlayer()
    audio = QAudioOutput()
    player.setAudioOutput(audio)
    audio.setVolume(0.5)

    ket_qua = {"loi": None, "thoi_luong": 0, "vi_tri_cuoi": 0}

    def bao_loi(err, chuoi):
        ket_qua["loi"] = f"{err}: {chuoi}"

    def bao_thoi_luong(ms):
        ket_qua["thoi_luong"] = ms

    def bao_vi_tri(ms):
        ket_qua["vi_tri_cuoi"] = ms

    player.errorOccurred.connect(bao_loi)
    player.durationChanged.connect(bao_thoi_luong)
    player.positionChanged.connect(bao_vi_tri)

    player.setSource(QUrl.fromLocalFile(str(file_path)))
    player.play()
    print("\nDang phat 5 giay, nghe thu bang tai...")

    QTimer.singleShot(5000, app.quit)
    app.exec()
    player.stop()

    print(f"\nLoi          : {ket_qua['loi'] or 'khong co'}")
    print(f"Thoi luong   : {ket_qua['thoi_luong']} ms")
    print(f"Vi tri cuoi  : {ket_qua['vi_tri_cuoi']} ms")

    ok = (
        ket_qua["loi"] is None
        and ket_qua["thoi_luong"] > 0
        and ket_qua["vi_tri_cuoi"] > 1000
    )
    print("\n=== Ket qua ===")
    print("PHAT DUOC m4a" if ok else "KHONG PHAT DUOC, doc cac dong tren")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Bước 4: Chạy và nghe bằng tai**

```bash
./.venv/Scripts/python.exe scripts/check_audio.py
```

Mong đợi: nghe thấy tiếng nhạc 5 giây, dòng cuối in `PHAT DUOC m4a`, thời lượng lớn hơn 0 và vị trí cuối lớn hơn 1000 ms.

Nếu không có tiếng nhưng vị trí vẫn chạy: vấn đề ở thiết bị âm thanh, không phải giải mã. Nếu vị trí đứng yên ở 0 và có lỗi: Media Foundation không đọc được file — dừng lại, báo cho người dùng, và cân nhắc đổi tầng âm thanh như mục 7 của spec.

- [ ] **Bước 5: Ghi lại kết quả**

Thêm một mục vào `docs/superpowers/notes/moi-truong.md` ghi: PySide6 phiên bản nào, `QMediaPlayer` phát được m4a hay không, ngày kiểm chứng.

- [ ] **Bước 6: Commit**

```bash
git add requirements.txt scripts/check_audio.py docs/superpowers/notes/moi-truong.md
git commit -m "chore: kiem chung QMediaPlayer phat duoc m4a"
```

---

### Task 2: Hàng đợi

**Files:**
- Create: `src/musicplayer/queue.py`
- Test: `tests/test_queue.py`

**Interfaces:**
- Consumes: `musicplayer.library.Track`
- Produces: `RepeatMode` (StrEnum: `OFF="off"`, `ONE="one"`, `ALL="all"`); lớp `Queue(tracks: list[Track], rng: random.Random | None = None)` với thuộc tính đọc `current: Track | None`, `current_index: int`, `shuffle: bool`, `repeat: RepeatMode`, và các hàm `next() -> Track | None`, `previous() -> Track | None`, `advance_on_finish() -> Track | None`, `jump_to(index: int) -> Track | None`, `set_shuffle(on: bool) -> None`, `set_repeat(mode: RepeatMode) -> None`

- [ ] **Bước 1: Viết test thất bại**

Tạo `tests/test_queue.py`:

```python
import random

import pytest

from musicplayer.library import Track
from musicplayer.queue import Queue, RepeatMode


def make_tracks(n: int) -> list[Track]:
    return [
        Track(
            id=i,
            video_id=f"vid{i}",
            title=f"Bai {i}",
            artist="Ca si",
            duration_sec=200,
            file_path=f"Ca si/Bai {i} [vid{i}].m4a",
            cover_path=None,
            source="search",
            added_at="2026-09-13T00:00:00+00:00",
        )
        for i in range(n)
    ]


@pytest.fixture
def q():
    return Queue(make_tracks(3))


def test_bat_dau_o_bai_dau(q):
    assert q.current_index == 0
    assert q.current.title == "Bai 0"


def test_next_di_toi_bai_ke(q):
    assert q.next().title == "Bai 1"
    assert q.next().title == "Bai 2"


def test_next_o_bai_cuoi_khi_tat_lap(q):
    q.jump_to(2)
    assert q.next() is None


def test_next_o_bai_cuoi_khi_lap_tat_ca(q):
    q.set_repeat(RepeatMode.ALL)
    q.jump_to(2)
    assert q.next().title == "Bai 0"


def test_next_o_bai_cuoi_khi_lap_mot_bai_thi_quay_ve_dau(q):
    # Lap-mot-bai noi ve chuyen TU chuyen bai. Nguoi dung bam "bai sau"
    # la da noi ro ho muon di tiep, nen khong duoc dung chet o day.
    q.set_repeat(RepeatMode.ONE)
    q.jump_to(2)
    assert q.next().title == "Bai 0"


def test_het_bai_khi_lap_mot_bai_thi_phat_lai_chinh_no(q):
    q.set_repeat(RepeatMode.ONE)
    q.jump_to(1)
    assert q.advance_on_finish().title == "Bai 1"
    assert q.current_index == 1


def test_het_bai_khi_tat_lap_thi_di_tiep(q):
    assert q.advance_on_finish().title == "Bai 1"


def test_het_bai_cuoi_khi_tat_lap_thi_dung(q):
    q.jump_to(2)
    assert q.advance_on_finish() is None


def test_het_bai_cuoi_khi_lap_tat_ca_thi_quay_vong(q):
    q.set_repeat(RepeatMode.ALL)
    q.jump_to(2)
    assert q.advance_on_finish().title == "Bai 0"


def test_previous_lui_mot_bai(q):
    q.jump_to(2)
    assert q.previous().title == "Bai 1"


def test_previous_o_bai_dau_khi_tat_lap_thi_giu_nguyen(q):
    assert q.previous().title == "Bai 0"
    assert q.current_index == 0


def test_previous_o_bai_dau_khi_lap_tat_ca_thi_ve_bai_cuoi(q):
    q.set_repeat(RepeatMode.ALL)
    assert q.previous().title == "Bai 2"


def test_hang_doi_rong_khong_no():
    trong = Queue([])
    assert trong.current is None
    assert trong.current_index == -1
    assert trong.next() is None
    assert trong.previous() is None
    assert trong.advance_on_finish() is None
    assert trong.jump_to(0) is None


def test_hang_doi_mot_bai():
    mot = Queue(make_tracks(1))
    assert mot.current.title == "Bai 0"
    assert mot.next() is None
    assert mot.previous().title == "Bai 0"


def test_ngau_nhien_co_dinh_duoc_bang_hat_giong():
    a = Queue(make_tracks(10), rng=random.Random(42))
    b = Queue(make_tracks(10), rng=random.Random(42))
    a.set_shuffle(True)
    b.set_shuffle(True)
    thu_tu_a = [a.next().title for _ in range(9)]
    thu_tu_b = [b.next().title for _ in range(9)]
    assert thu_tu_a == thu_tu_b


def test_ngau_nhien_giu_nguyen_bai_dang_phat():
    q = Queue(make_tracks(10), rng=random.Random(1))
    q.jump_to(5)
    dang_nghe = q.current.title
    q.set_shuffle(True)
    assert q.current.title == dang_nghe


def test_ngau_nhien_di_qua_du_moi_bai_khong_lap_lai():
    q = Queue(make_tracks(5), rng=random.Random(7))
    q.set_shuffle(True)
    da_qua = [q.current.title]
    for _ in range(4):
        da_qua.append(q.next().title)
    assert sorted(da_qua) == sorted(f"Bai {i}" for i in range(5))


def test_previous_trong_che_do_ngau_nhien_quay_dung_bai_vua_nghe():
    q = Queue(make_tracks(5), rng=random.Random(3))
    q.set_shuffle(True)
    dau = q.current.title
    sau = q.next().title
    assert sau != dau
    assert q.previous().title == dau


def test_tat_ngau_nhien_thi_ve_thu_tu_goc_va_giu_bai_dang_phat():
    q = Queue(make_tracks(5), rng=random.Random(9))
    q.set_shuffle(True)
    q.next()
    dang_nghe = q.current
    q.set_shuffle(False)
    assert q.current is dang_nghe
    assert q.current_index == dang_nghe.id
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_queue.py -v`
Mong đợi: FAIL với `ModuleNotFoundError: No module named 'musicplayer.queue'`

- [ ] **Bước 3: Viết code tối thiểu**

Tạo `src/musicplayer/queue.py`:

```python
import random
from enum import StrEnum

from musicplayer.library import Track


class RepeatMode(StrEnum):
    OFF = "off"
    ONE = "one"
    ALL = "all"


class Queue:
    """Hang doi phat nhac. Python thuan, khong biet gi ve Qt.

    Ben trong giu _order la mot hoan vi cac chi so cua tracks, va _pos la
    vi tri tren hoan vi do. Che do ngau nhien chi la mot hoan vi khac, nho
    vay previous() luon quay dung ve bai vua nghe.
    """

    def __init__(self, tracks: list[Track], rng: random.Random | None = None):
        self._tracks = list(tracks)
        self._rng = rng or random.Random()
        self._order = list(range(len(self._tracks)))
        self._pos = 0 if self._tracks else -1
        self._shuffle = False
        self._repeat = RepeatMode.OFF

    @property
    def tracks(self) -> list[Track]:
        return list(self._tracks)

    @property
    def current(self) -> Track | None:
        if self._pos < 0 or not self._tracks:
            return None
        return self._tracks[self._order[self._pos]]

    @property
    def current_index(self) -> int:
        if self._pos < 0 or not self._tracks:
            return -1
        return self._order[self._pos]

    @property
    def shuffle(self) -> bool:
        return self._shuffle

    @property
    def repeat(self) -> RepeatMode:
        return self._repeat

    def set_repeat(self, mode: RepeatMode) -> None:
        self._repeat = mode

    def set_shuffle(self, on: bool) -> None:
        if on == self._shuffle:
            return
        dang_nghe = self.current_index
        self._shuffle = on
        if not self._tracks:
            return
        if on:
            self._order = list(range(len(self._tracks)))
            self._rng.shuffle(self._order)
            # Dua bai dang phat ve dau hoan vi de no van la bai hien tai.
            vi_tri = self._order.index(dang_nghe)
            self._order[0], self._order[vi_tri] = self._order[vi_tri], self._order[0]
            self._pos = 0
        else:
            self._order = list(range(len(self._tracks)))
            self._pos = dang_nghe

    def jump_to(self, index: int) -> Track | None:
        if not self._tracks or not 0 <= index < len(self._tracks):
            return None
        self._pos = self._order.index(index)
        return self.current

    def next(self) -> Track | None:
        """Nguoi dung bam bai sau."""
        if not self._tracks:
            return None
        if self._pos + 1 < len(self._order):
            self._pos += 1
            return self.current
        # Da o cuoi. Lap-mot-bai cung quay vong, vi nguoi dung da noi ro
        # ho muon di tiep.
        if self._repeat in (RepeatMode.ALL, RepeatMode.ONE):
            self._pos = 0
            return self.current
        return None

    def previous(self) -> Track | None:
        if not self._tracks:
            return None
        if self._pos - 1 >= 0:
            self._pos -= 1
            return self.current
        if self._repeat == RepeatMode.ALL:
            self._pos = len(self._order) - 1
            return self.current
        return self.current

    def advance_on_finish(self) -> Track | None:
        """Bai hat tu phat het."""
        if not self._tracks:
            return None
        if self._repeat == RepeatMode.ONE:
            return self.current
        if self._pos + 1 < len(self._order):
            self._pos += 1
            return self.current
        if self._repeat == RepeatMode.ALL:
            self._pos = 0
            return self.current
        return None
```

- [ ] **Bước 4: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_queue.py -v`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 5: Kiểm tra Queue không dính Qt**

Chạy:

```bash
grep -i "pyside\|qt" src/musicplayer/queue.py
```

Mong đợi: không có dòng nào. Nếu có thì đã vi phạm ràng buộc toàn cục.

- [ ] **Bước 6: Commit**

```bash
git add src/musicplayer/queue.py tests/test_queue.py
git commit -m "feat: hang doi phat nhac voi lap va ngau nhien"
```

---

### Task 3: Lưu trạng thái vào app_state

**Files:**
- Modify: `src/musicplayer/library.py`
- Test: `tests/test_app_state.py`

**Interfaces:**
- Consumes: `musicplayer.paths.AppPaths`
- Produces: dataclass `AppState(current_track_id: int | None = None, position_ms: int = 0, volume: int = 70, repeat_mode: str = "off", shuffle: bool = False, window_geometry: str | None = None)`; hai phương thức `Library.load_state() -> AppState` và `Library.save_state(state: AppState) -> None`

- [ ] **Bước 1: Viết test thất bại**

Tạo `tests/test_app_state.py`:

```python
import pytest

from musicplayer.library import AppState, Library, NewTrack
from musicplayer.paths import resolve_paths


@pytest.fixture
def library(tmp_path):
    (tmp_path / "data").mkdir()
    return Library(resolve_paths(tmp_path))


def make_track(video_id="abc123"):
    return NewTrack(
        video_id=video_id,
        title="Noi nay co anh",
        artist="Son Tung M-TP",
        duration_sec=249,
        file_path=f"Son Tung M-TP/Noi nay co anh [{video_id}].m4a",
        cover_path=None,
        source="search",
    )


def test_database_trong_tra_ve_mac_dinh(library):
    state = library.load_state()
    assert state.current_track_id is None
    assert state.position_ms == 0
    assert state.volume == 70
    assert state.repeat_mode == "off"
    assert state.shuffle is False


def test_ghi_roi_doc_lai(library):
    track_id = library.add(make_track())
    library.save_state(
        AppState(
            current_track_id=track_id,
            position_ms=45000,
            volume=30,
            repeat_mode="all",
            shuffle=True,
        )
    )
    state = library.load_state()
    assert state.current_track_id == track_id
    assert state.position_ms == 45000
    assert state.volume == 30
    assert state.repeat_mode == "all"
    assert state.shuffle is True


def test_ghi_nhieu_lan_van_chi_co_mot_dong(library):
    library.save_state(AppState(position_ms=1000))
    library.save_state(AppState(position_ms=2000))
    library.save_state(AppState(position_ms=3000))
    assert library.load_state().position_ms == 3000
    rows = library._conn.execute("SELECT COUNT(*) AS n FROM app_state").fetchone()
    assert rows["n"] == 1


def test_bai_da_bi_xoa_thi_bo_qua(library):
    track_id = library.add(make_track())
    library.save_state(AppState(current_track_id=track_id, position_ms=5000))
    library.remove(track_id, delete_file=False)
    state = library.load_state()
    # Khong co khoa ngoai nen ban ghi van con so cu; cho goi phai tu kiem tra.
    assert library.track_by_id(state.current_track_id) is None


def test_lay_bai_theo_id(library):
    track_id = library.add(make_track())
    track = library.track_by_id(track_id)
    assert track is not None
    assert track.video_id == "abc123"
    assert library.track_by_id(9999) is None
    assert library.track_by_id(None) is None
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_app_state.py -v`
Mong đợi: FAIL với `ImportError: cannot import name 'AppState'`

- [ ] **Bước 3: Thêm bảng vào SCHEMA**

Trong `src/musicplayer/library.py`, nối thêm vào cuối chuỗi `SCHEMA` (ngay trước dấu nháy ba đóng), giữ nguyên phần bảng `tracks` đã có:

```sql
CREATE TABLE IF NOT EXISTS app_state (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    current_track_id INTEGER,
    position_ms INTEGER NOT NULL DEFAULT 0,
    volume INTEGER NOT NULL DEFAULT 70,
    repeat_mode TEXT NOT NULL DEFAULT 'off',
    shuffle INTEGER NOT NULL DEFAULT 0,
    window_geometry TEXT
);
```

- [ ] **Bước 4: Thêm dataclass AppState**

Thêm vào `src/musicplayer/library.py`, ngay sau dataclass `Track`:

```python
@dataclass
class AppState:
    current_track_id: int | None = None
    position_ms: int = 0
    volume: int = 70
    repeat_mode: str = "off"
    shuffle: bool = False
    window_geometry: str | None = None
```

- [ ] **Bước 5: Thêm ba phương thức vào Library**

Thêm vào cuối lớp `Library`:

```python
    def track_by_id(self, track_id: int | None) -> Track | None:
        if track_id is None:
            return None
        row = self._conn.execute(
            "SELECT * FROM tracks WHERE id = ?", (track_id,)
        ).fetchone()
        return self._to_track(row) if row else None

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
```

`ON CONFLICT ... DO UPDATE` giữ bảng luôn chỉ có một dòng mà không phải kiểm tra trước xem đã có dòng nào chưa.

- [ ] **Bước 6: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_app_state.py -v`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 7: Xác nhận database cũ không bị hỏng**

Database thật ở `data/db.sqlite3` đang có bài đã tải. Chạy:

```bash
./.venv/Scripts/python.exe -m musicplayer.cli list
```

Mong đợi: vẫn liệt kê đúng các bài đã có, không lỗi. Nhớ đặt `PYTHONPATH=src`.

- [ ] **Bước 8: Commit**

```bash
git add src/musicplayer/library.py tests/test_app_state.py
git commit -m "feat: bang app_state nho bai dang nghe va vi tri"
```

---

### Task 4: Vỏ bọc Player

**Files:**
- Create: `src/musicplayer/player.py`
- Create: `tests/conftest.py`
- Test: `tests/test_player.py`
- Modify: `pyproject.toml`

**Interfaces:**
- Consumes: không có từ các task trước
- Produces: lớp `Player(QObject)` với các tín hiệu `track_finished`, `position_changed(int)`, `duration_changed(int)`, `state_changed(str)`; các hàm `play(file_path: Path) -> None`, `pause() -> None`, `resume() -> None`, `stop() -> None`, `seek(ms: int) -> None`, `set_volume(level: int) -> None`; các thuộc tính đọc `position_ms: int`, `duration_ms: int`, `state: str`

- [ ] **Bước 1: Khai báo marker audio**

Trong `pyproject.toml`, thêm một dòng vào danh sách `markers` đã có:

```toml
markers = [
    "network: test can goi mang that, chay bang: pytest -m network",
    "audio: test can thiet bi am thanh that, bo qua bang: pytest -m 'not audio'",
]
```

- [ ] **Bước 2: Viết conftest sinh file mẫu**

Tạo `tests/conftest.py`. File mẫu do test tự sinh bằng ffmpeg có sẵn trong dự án, không lấy từ thư viện nhạc của người dùng — như vậy test không phụ thuộc vào việc họ đã tải bài nào, chạy nhanh vì chỉ hai giây, và không đưa nhạc có bản quyền vào repo.

```python
import subprocess
from pathlib import Path

import pytest

FFMPEG = Path(__file__).parent.parent / "ffmpeg" / "ffmpeg.exe"
FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="session")
def file_m4a_ngan() -> Path:
    """Mot file m4a hai giay im lang, sinh mot lan roi dung lai."""
    FIXTURES.mkdir(exist_ok=True)
    duong_dan = FIXTURES / "im_lang_2s.m4a"
    if duong_dan.exists():
        return duong_dan
    if not FFMPEG.exists():
        pytest.skip(f"Khong tim thay ffmpeg tai {FFMPEG}")

    ket_qua = subprocess.run(
        [
            str(FFMPEG), "-y",
            "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
            "-t", "2", "-c:a", "aac", "-b:a", "64k",
            str(duong_dan),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if ket_qua.returncode != 0 or not duong_dan.exists():
        pytest.skip(f"ffmpeg khong sinh duoc file mau: {ket_qua.stderr[-500:]}")
    return duong_dan
```

Thêm `tests/fixtures/` vào `.gitignore`.

- [ ] **Bước 3: Viết test thất bại**

Tạo `tests/test_player.py`:

```python
import pytest

from musicplayer.player import Player

pytestmark = pytest.mark.audio


@pytest.fixture
def player(qtbot):
    p = Player()
    yield p
    p.stop()


def test_phat_file_thi_bao_thoi_luong(player, qtbot, file_m4a_ngan):
    with qtbot.waitSignal(player.duration_changed, timeout=5000) as bat:
        player.play(file_m4a_ngan)
    assert bat.args[0] > 1000


def test_vi_tri_tang_dan(player, qtbot, file_m4a_ngan):
    player.play(file_m4a_ngan)
    qtbot.waitUntil(lambda: player.position_ms > 300, timeout=5000)
    assert player.state == "playing"


def test_het_bai_thi_phat_tin_hieu(player, qtbot, file_m4a_ngan):
    with qtbot.waitSignal(player.track_finished, timeout=10000):
        player.play(file_m4a_ngan)


def test_dung_tay_khong_bi_coi_la_het_bai(player, qtbot, file_m4a_ngan):
    """Bay lon nhat: QMediaPlayer bao StoppedState cho ca hai truong hop.

    Nham cho nay se thanh tu nhay bai moi lan bam dung.
    """
    da_bao_het = []
    player.track_finished.connect(lambda: da_bao_het.append(1))
    player.play(file_m4a_ngan)
    qtbot.waitUntil(lambda: player.position_ms > 200, timeout=5000)
    player.stop()
    qtbot.wait(300)
    assert da_bao_het == []
    assert player.state == "stopped"


def test_tam_dung_roi_tiep_tuc(player, qtbot, file_m4a_ngan):
    player.play(file_m4a_ngan)
    qtbot.waitUntil(lambda: player.position_ms > 200, timeout=5000)
    player.pause()
    qtbot.waitUntil(lambda: player.state == "paused", timeout=2000)
    player.resume()
    qtbot.waitUntil(lambda: player.state == "playing", timeout=2000)


def test_am_luong_nhan_thang_0_100(player):
    player.set_volume(0)
    player.set_volume(50)
    player.set_volume(100)


def test_am_luong_ngoai_khoang_bi_kep_lai(player):
    player.set_volume(-10)
    player.set_volume(999)
```

- [ ] **Bước 4: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_player.py -v`
Mong đợi: FAIL với `ModuleNotFoundError: No module named 'musicplayer.player'`

- [ ] **Bước 5: Viết code tối thiểu**

Tạo `src/musicplayer/player.py`:

```python
from pathlib import Path

from PySide6.QtCore import QObject, QUrl, Signal
from PySide6.QtMultimedia import QAudio, QAudioOutput, QMediaPlayer


class Player(QObject):
    """Vo mong boc QMediaPlayer. Chi phat file tu o cung.

    Khong biet hang doi, khong doc database, khong cham mang.
    """

    track_finished = Signal()
    position_changed = Signal(int)
    duration_changed = Signal(int)
    state_changed = Signal(str)

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._player = QMediaPlayer(self)
        self._audio = QAudioOutput(self)
        self._player.setAudioOutput(self._audio)
        self._state = "stopped"

        self._player.positionChanged.connect(self.position_changed)
        self._player.durationChanged.connect(self.duration_changed)
        self._player.mediaStatusChanged.connect(self._on_media_status)
        self._player.playbackStateChanged.connect(self._on_playback_state)

        self.set_volume(70)

    def _on_media_status(self, status: QMediaPlayer.MediaStatus) -> None:
        # Chi day la "het bai" that su. QMediaPlayer bao StoppedState cho ca
        # truong hop nguoi dung bam dung, nen khong duoc dua vao trang thai do.
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            self._set_state("stopped")
            self.track_finished.emit()

    def _on_playback_state(self, state: QMediaPlayer.PlaybackState) -> None:
        if state == QMediaPlayer.PlaybackState.PlayingState:
            self._set_state("playing")
        elif state == QMediaPlayer.PlaybackState.PausedState:
            self._set_state("paused")
        else:
            self._set_state("stopped")

    def _set_state(self, state: str) -> None:
        if state != self._state:
            self._state = state
            self.state_changed.emit(state)

    def play(self, file_path: Path) -> None:
        self._player.setSource(QUrl.fromLocalFile(str(Path(file_path).resolve())))
        self._player.play()

    def pause(self) -> None:
        self._player.pause()

    def resume(self) -> None:
        self._player.play()

    def stop(self) -> None:
        self._player.stop()

    def seek(self, ms: int) -> None:
        self._player.setPosition(max(0, int(ms)))

    def set_volume(self, level: int) -> None:
        muc = max(0, min(100, int(level)))
        # Tai nguoi nghe theo thang lo-ga-rit. Gan thang muc/100 se cho cam giac
        # nhay het co o nua dau thanh truot roi gan nhu khong doi o nua sau.
        self._audio.setVolume(
            QAudio.convertVolume(
                muc / 100.0,
                QAudio.VolumeScale.LogarithmicVolumeScale,
                QAudio.VolumeScale.LinearVolumeScale,
            )
        )

    @property
    def position_ms(self) -> int:
        return self._player.position()

    @property
    def duration_ms(self) -> int:
        return self._player.duration()

    @property
    def state(self) -> str:
        return self._state
```

- [ ] **Bước 6: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_player.py -v`
Mong đợi: PASS toàn bộ.

Chạy thêm để xác nhận bỏ qua được khi không có thiết bị âm thanh:

```bash
./.venv/Scripts/python.exe -m pytest -m "not audio" -q
```

Mong đợi: các test khác vẫn chạy, test_player bị bỏ qua.

- [ ] **Bước 7: Commit**

```bash
git add src/musicplayer/player.py tests/test_player.py tests/conftest.py pyproject.toml .gitignore
git commit -m "feat: vo boc QMediaPlayer"
```

---

### Task 5: Playback nối các phần

**Files:**
- Create: `src/musicplayer/playback.py`
- Test: `tests/test_playback.py`

**Interfaces:**
- Consumes: `musicplayer.queue.Queue`, `musicplayer.queue.RepeatMode`, `musicplayer.library.Library`, `musicplayer.library.AppState`, `musicplayer.player.Player`
- Produces: lớp `Playback(library, player, queue, save_interval_sec: int = 5)` với các hàm `play_index(index: int) -> None`, `play_current() -> None`, `toggle_pause() -> None`, `next() -> None`, `previous() -> None`, `set_volume(level: int) -> None`, `set_repeat(mode) -> None`, `set_shuffle(on: bool) -> None`, `save_state() -> None`, `restore_state() -> None`, và thuộc tính `volume: int`

- [ ] **Bước 1: Viết test thất bại**

Tạo `tests/test_playback.py`. Test dùng `Player` giả cùng giao diện nên không cần Qt và không cần thiết bị âm thanh.

```python
import random

import pytest

from musicplayer.library import AppState, Library, NewTrack
from musicplayer.paths import resolve_paths
from musicplayer.playback import Playback
from musicplayer.queue import Queue, RepeatMode


class TinHieuGia:
    """Bat chuoc Signal cua Qt: co connect va emit, khong can Qt that."""

    def __init__(self):
        self._ham = []

    def connect(self, ham):
        self._ham.append(ham)

    def emit(self):
        for ham in self._ham:
            ham()


class PlayerGia:
    """Cung giao dien voi Player that, nhung khong phat gi ca.

    Co track_finished dung nhu Player that, nho vay Playback khong phai
    biet minh dang noi chuyen voi ban gia hay ban that.
    """

    def __init__(self):
        self.da_phat = []
        self.state = "stopped"
        self.position_ms = 0
        self.duration_ms = 200000
        self.volume = 70
        self.track_finished = TinHieuGia()

    def play(self, file_path):
        self.da_phat.append(file_path)
        self.state = "playing"
        self.position_ms = 0

    def pause(self):
        self.state = "paused"

    def resume(self):
        self.state = "playing"

    def stop(self):
        self.state = "stopped"

    def seek(self, ms):
        self.position_ms = ms

    def set_volume(self, level):
        self.volume = max(0, min(100, level))

    def gia_lap_het_bai(self):
        self.track_finished.emit()


@pytest.fixture
def library(tmp_path):
    (tmp_path / "data").mkdir()
    lib = Library(resolve_paths(tmp_path))
    for i in range(3):
        lib.add(
            NewTrack(
                video_id=f"vid{i}",
                title=f"Bai {i}",
                artist="Ca si",
                duration_sec=200,
                file_path=f"Ca si/Bai {i} [vid{i}].m4a",
                cover_path=None,
                source="search",
            )
        )
    return lib


@pytest.fixture
def playback(library):
    player = PlayerGia()
    queue = Queue(library.all_tracks(), rng=random.Random(1))
    return Playback(library, player, queue)


def test_phat_thi_goi_player_voi_duong_dan_tuyet_doi(playback, library):
    playback.play_current()
    duong_dan = playback.player.da_phat[0]
    assert duong_dan.is_absolute()
    assert str(library.paths.music_dir) in str(duong_dan)


def test_het_bai_thi_tu_chuyen_sang_bai_ke(playback):
    playback.play_current()
    dau = playback.queue.current
    playback.player.gia_lap_het_bai()
    assert playback.queue.current is not dau
    assert len(playback.player.da_phat) == 2


def test_het_bai_cuoi_khi_tat_lap_thi_dung_han(playback):
    playback.queue.jump_to(2)
    playback.play_current()
    playback.player.gia_lap_het_bai()
    assert playback.player.state == "stopped"


def test_bai_truoc_duoi_3_giay_thi_lui_bai(playback):
    playback.queue.jump_to(1)
    playback.play_current()
    playback.player.position_ms = 1500
    playback.previous()
    assert playback.queue.current_index == 0


def test_bai_truoc_qua_3_giay_thi_tua_ve_dau(playback):
    playback.queue.jump_to(1)
    playback.play_current()
    playback.player.position_ms = 9000
    playback.previous()
    assert playback.queue.current_index == 1
    assert playback.player.position_ms == 0


def test_tam_dung_roi_tiep_tuc(playback):
    playback.play_current()
    playback.toggle_pause()
    assert playback.player.state == "paused"
    playback.toggle_pause()
    assert playback.player.state == "playing"


def test_luu_trang_thai(playback, library):
    playback.queue.jump_to(1)
    playback.play_current()
    playback.player.position_ms = 12345
    playback.set_volume(42)
    playback.set_repeat(RepeatMode.ALL)
    playback.save_state()

    state = library.load_state()
    assert state.current_track_id == playback.queue.current.id
    assert state.position_ms == 12345
    assert state.volume == 42
    assert state.repeat_mode == "all"


def test_khoi_phuc_trang_thai_o_che_do_tam_dung(playback, library):
    tracks = library.all_tracks()
    library.save_state(
        AppState(
            current_track_id=tracks[1].id,
            position_ms=30000,
            volume=25,
            repeat_mode="one",
            shuffle=False,
        )
    )
    playback.restore_state()
    assert playback.queue.current.id == tracks[1].id
    assert playback.player.position_ms == 30000
    assert playback.volume == 25
    assert playback.queue.repeat == RepeatMode.ONE
    # Mo app len ma nhac no ngay la hanh vi kho chiu.
    assert playback.player.state != "playing"


def test_khoi_phuc_khi_bai_da_bi_xoa_thi_khong_no(playback, library):
    library.save_state(AppState(current_track_id=9999, position_ms=5000))
    playback.restore_state()
    assert playback.player.state != "playing"
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_playback.py -v`
Mong đợi: FAIL với `ModuleNotFoundError: No module named 'musicplayer.playback'`

- [ ] **Bước 3: Viết code tối thiểu**

Tạo `src/musicplayer/playback.py`:

```python
from pathlib import Path

from musicplayer.library import AppState, Library
from musicplayer.player import Player
from musicplayer.queue import Queue, RepeatMode

# Bam "bai truoc" sau khi da nghe qua nguong nay thi tua ve dau bai hien tai,
# thay vi lui han mot bai. Hanh vi quen thuoc o moi trinh phat nhac.
NGUONG_LUI_BAI_MS = 3000


class Playback:
    """Noi Queue, Player va Library.

    Day la khoi ma ke hoach 2b dung lai nguyen ven: giao dien Qt chi goi
    cac ham o day chu khong tu dau day lai Queue voi Player.
    """

    def __init__(
        self,
        library: Library,
        player: Player,
        queue: Queue,
        save_interval_sec: int = 5,
    ):
        self.library = library
        self.player = player
        self.queue = queue
        self.save_interval_sec = save_interval_sec
        self._volume = 70
        player.track_finished.connect(self._on_track_finished)

    @property
    def volume(self) -> int:
        return self._volume

    def _duong_dan(self, track) -> Path:
        return (self.library.paths.music_dir / track.file_path).resolve()

    def _on_track_finished(self) -> None:
        tiep = self.queue.advance_on_finish()
        if tiep is None:
            self.player.stop()
            return
        self.player.play(self._duong_dan(tiep))

    def play_current(self) -> None:
        track = self.queue.current
        if track is None:
            return
        self.player.play(self._duong_dan(track))

    def play_index(self, index: int) -> None:
        if self.queue.jump_to(index) is None:
            return
        self.play_current()

    def toggle_pause(self) -> None:
        if self.player.state == "playing":
            self.player.pause()
        elif self.player.state == "paused":
            self.player.resume()
        else:
            self.play_current()

    def next(self) -> None:
        tiep = self.queue.next()
        if tiep is None:
            self.player.stop()
            return
        self.player.play(self._duong_dan(tiep))

    def previous(self) -> None:
        if self.player.position_ms > NGUONG_LUI_BAI_MS:
            self.player.seek(0)
            return
        truoc = self.queue.previous()
        if truoc is None:
            return
        self.player.play(self._duong_dan(truoc))

    def set_volume(self, level: int) -> None:
        self._volume = max(0, min(100, int(level)))
        self.player.set_volume(self._volume)

    def set_repeat(self, mode: RepeatMode) -> None:
        self.queue.set_repeat(mode)

    def set_shuffle(self, on: bool) -> None:
        self.queue.set_shuffle(on)

    def save_state(self) -> None:
        track = self.queue.current
        self.library.save_state(
            AppState(
                current_track_id=track.id if track else None,
                position_ms=self.player.position_ms,
                volume=self._volume,
                repeat_mode=str(self.queue.repeat),
                shuffle=self.queue.shuffle,
                window_geometry=self.library.load_state().window_geometry,
            )
        )

    def restore_state(self) -> None:
        state = self.library.load_state()
        self.set_volume(state.volume)
        self.queue.set_repeat(RepeatMode(state.repeat_mode))
        self.queue.set_shuffle(state.shuffle)

        track = self.library.track_by_id(state.current_track_id)
        if track is None:
            return
        for i, t in enumerate(self.queue.tracks):
            if t.id == track.id:
                self.queue.jump_to(i)
                break
        # Khoi phuc o trang thai tam dung, khong tu phat.
        self.player.seek(state.position_ms)
```

- [ ] **Bước 4: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_playback.py -v`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 5: Mở rộng test offline sang Playback**

Spec yêu cầu phát nhạc không được chạm mạng. `tests/test_offline.py` từ Kế hoạch 1 đã chặn socket cho `list` và `find`; thêm vào cuối file đó:

```python
def test_phat_nhac_khong_cham_mang(library, khong_co_mang, tmp_path):
    """Phat nhac phai chay duoc kе ca khi mat mang hoan toan."""
    import random

    from musicplayer.playback import Playback
    from musicplayer.queue import Queue
    from tests.test_playback import PlayerGia

    player = PlayerGia()
    queue = Queue(library.all_tracks(), rng=random.Random(1))
    playback = Playback(library, player, queue)

    playback.play_current()
    assert player.state == "playing"
    playback.player.gia_lap_het_bai()
    playback.save_state()
```

Để `from tests.test_playback import PlayerGia` chạy được, tạo file rỗng `tests/__init__.py`.

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_offline.py -v`
Mong đợi: PASS toàn bộ, kể cả test mới.

- [ ] **Bước 6: Commit**

```bash
git add src/musicplayer/playback.py tests/test_playback.py tests/test_offline.py tests/__init__.py
git commit -m "feat: Playback noi hang doi voi trinh phat"
```

---

### Task 6: Đọc phím không chặn

**Files:**
- Create: `src/musicplayer/keyboard.py`
- Test: `tests/test_keyboard.py`

**Interfaces:**
- Consumes: không có
- Produces: hàm `doc_phim() -> str | None` trả về một ký tự thường nếu có phím đang chờ, `None` nếu không; hằng `CO_TREN_WINDOWS: bool`

- [ ] **Bước 1: Viết test thất bại**

Tạo `tests/test_keyboard.py`:

```python
from musicplayer import keyboard


def test_khong_co_phim_thi_tra_none(monkeypatch):
    monkeypatch.setattr(keyboard, "_kbhit", lambda: False)
    assert keyboard.doc_phim() is None


def test_co_phim_thi_tra_ky_tu_thuong(monkeypatch):
    monkeypatch.setattr(keyboard, "_kbhit", lambda: True)
    monkeypatch.setattr(keyboard, "_getwch", lambda: "N")
    assert keyboard.doc_phim() == "n"


def test_phim_dac_biet_bi_bo_qua(monkeypatch):
    """Phim mui ten gui hai byte, byte dau la 0x00 hoac 0xe0."""
    lan_luot = iter(["\x00", "H"])
    monkeypatch.setattr(keyboard, "_kbhit", lambda: True)
    monkeypatch.setattr(keyboard, "_getwch", lambda: next(lan_luot))
    assert keyboard.doc_phim() is None


def test_khong_co_msvcrt_thi_tra_none(monkeypatch):
    monkeypatch.setattr(keyboard, "CO_TREN_WINDOWS", False)
    assert keyboard.doc_phim() is None
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_keyboard.py -v`
Mong đợi: FAIL với `ModuleNotFoundError: No module named 'musicplayer.keyboard'`

- [ ] **Bước 3: Viết code tối thiểu**

Tạo `src/musicplayer/keyboard.py`:

```python
"""Doc phim khong chan, danh cho Windows.

Tach rieng ra mot module vi hai ly do: ke hoach 2b dung giao dien Qt nen
khong can mang theo, va neu sau nay can da nen tang thi chi sua mot cho.
"""

try:
    import msvcrt

    _kbhit = msvcrt.kbhit
    _getwch = msvcrt.getwch
    CO_TREN_WINDOWS = True
except ImportError:  # pragma: no cover
    _kbhit = None
    _getwch = None
    CO_TREN_WINDOWS = False

# Phim chuc nang va phim mui ten gui hai byte; byte dau la mot trong hai gia
# tri nay, byte sau moi la ma phim. Doc bo ca hai de khong lam lech luong.
_TIEN_TO_PHIM_DAC_BIET = ("\x00", "\xe0")


def doc_phim() -> str | None:
    """Tra ve mot ky tu thuong neu co phim dang cho, None neu khong.

    Khong bao gio chan. Goi tu QTimer trong vong lap su kien Qt.
    """
    if not CO_TREN_WINDOWS:
        return None
    if not _kbhit():
        return None
    ky_tu = _getwch()
    if ky_tu in _TIEN_TO_PHIM_DAC_BIET:
        _getwch()  # nuot not byte thu hai
        return None
    return ky_tu.lower()
```

- [ ] **Bước 4: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_keyboard.py -v`
Mong đợi: PASS cả bốn test.

- [ ] **Bước 5: Commit**

```bash
git add src/musicplayer/keyboard.py tests/test_keyboard.py
git commit -m "feat: doc phim khong chan tren Windows"
```

---

### Task 7: Lệnh play

**Files:**
- Modify: `src/musicplayer/cli.py`
- Test: `tests/test_cli_play.py`

**Interfaces:**
- Consumes: toàn bộ các task trước
- Produces: hàm `format_status_line(playback) -> str`; hàm `command_play(library, config, query: str | None) -> int`; lệnh con `play` trong `main`

- [ ] **Bước 1: Viết test thất bại**

Tạo `tests/test_cli_play.py`. Chỉ test phần định dạng dòng trạng thái, vì phần vòng lặp sự kiện cần Qt thật và đã được chứng minh ở Task 4.

```python
from musicplayer.cli import format_status_line
from musicplayer.queue import RepeatMode


class QueueGia:
    def __init__(self):
        self.current = None
        self.repeat = RepeatMode.OFF
        self.shuffle = False


class PlaybackGia:
    def __init__(self, title, artist, pos_ms, dur_ms, state, volume):
        class T:
            pass

        t = T()
        t.title = title
        t.artist = artist
        self.queue = QueueGia()
        self.queue.current = t

        class P:
            pass

        p = P()
        p.position_ms = pos_ms
        p.duration_ms = dur_ms
        p.state = state
        self.player = p
        self.volume = volume


def test_dong_trang_thai_co_du_thong_tin():
    pb = PlaybackGia("Noi nay co anh", "Son Tung M-TP", 69000, 278000, "playing", 70)
    dong = format_status_line(pb)
    assert "Noi nay co anh" in dong
    assert "1:09" in dong
    assert "4:38" in dong
    assert "70" in dong


def test_dang_tam_dung_thi_hien_ro():
    pb = PlaybackGia("Bai A", "Ca si", 1000, 200000, "paused", 50)
    assert "dung" in format_status_line(pb).lower()


def test_hang_doi_rong_thi_khong_no():
    pb = PlaybackGia("x", "y", 0, 0, "stopped", 70)
    pb.queue.current = None
    assert isinstance(format_status_line(pb), str)
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_cli_play.py -v`
Mong đợi: FAIL với `ImportError: cannot import name 'format_status_line'`

- [ ] **Bước 3: Thêm hàm định dạng vào cli.py**

Thêm vào `src/musicplayer/cli.py`, cạnh `format_result_line` đã có:

```python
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
```

- [ ] **Bước 4: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_cli_play.py -v`
Mong đợi: PASS cả ba test.

- [ ] **Bước 5: Viết hàm command_play**

Thêm vào `src/musicplayer/cli.py`:

```python
def command_play(library: Library, config: dict, query: str | None) -> int:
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
    playback.restore_state()

    print("cach=dung/tiep  n=bai sau  p=bai truoc  s=ngau nhien  r=lap  +/-=am luong  q=thoat")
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
    return 0
```

Lưu ý: `print("\r" + ...)` chứa dấu gạch ngược. Dùng công cụ ghi file, đừng dùng heredoc — xem ràng buộc toàn cục.

- [ ] **Bước 6: Nối vào main**

Trong `main` của `src/musicplayer/cli.py`, thêm lệnh con sau dòng đăng ký `find`:

```python
    play_parser = sub.add_parser("play", help="Phat nhac")
    play_parser.add_argument("query", nargs="*")
```

Và thêm nhánh xử lý ngay sau nhánh `find`, trước phần kiểm tra khoá API:

```python
    if args.command == "play":
        return command_play(library, config, " ".join(args.query) or None)
```

- [ ] **Bước 7: Chạy toàn bộ test**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/ -v`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 8: Commit**

```bash
git add src/musicplayer/cli.py tests/test_cli_play.py
git commit -m "feat: lenh play co dieu khien bang phim"
```

---

### Task 8: Chạy thử đầu cuối

Task này không có test tự động — nó là bước nghe bằng tai, thứ mà không test nào thay thế được.

**Files:** không sửa file nào, trừ khi phát hiện lỗi.

**Interfaces:**
- Consumes: toàn bộ
- Produces: không có

- [ ] **Bước 1: Tải thêm một bài để có hàng đợi thật**

```bash
PYTHONPATH=src ./.venv/Scripts/python.exe -m musicplayer.cli add "<ten mot bai bat ky>"
```

Cần ít nhất hai bài để thử chuyển bài.

- [ ] **Bước 2: Phát và thử từng phím**

```bash
PYTHONPATH=src PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m musicplayer.cli play
```

Kiểm lần lượt:
- Nghe thấy tiếng nhạc
- Dòng trạng thái cập nhật vị trí giây
- Phím cách dừng rồi tiếp được
- `n` sang bài sau, `p` quay lại
- `p` khi đã nghe quá 3 giây thì tua về đầu bài chứ không lùi bài
- `+` và `-` đổi âm lượng nghe rõ khác biệt
- `s` bật ngẫu nhiên, `r` đổi vòng ba chế độ lặp
- `q` thoát sạch, không treo

- [ ] **Bước 3: Xác nhận nhớ được vị trí**

Phát một bài, để chạy khoảng 20 giây, bấm `q`. Chạy lại:

```bash
PYTHONPATH=src ./.venv/Scripts/python.exe -m musicplayer.cli play
```

Mong đợi: đúng bài đó, đúng khoảng giây đó, và đang ở trạng thái tạm dừng chứ không tự phát.

- [ ] **Bước 4: Xác nhận không cần mạng**

Rút mạng hoặc tắt Wi-Fi, chạy lại lệnh `play`. Mong đợi: phát bình thường.

- [ ] **Bước 5: Chạy lại toàn bộ test lần cuối**

```bash
./.venv/Scripts/python.exe -m pytest tests/ -v
./.venv/Scripts/python.exe -m pytest -m "not audio" -q
```

- [ ] **Bước 6: Cập nhật ghi chép**

Ghi vào `docs/superpowers/notes/moi-truong.md` bất cứ điều bất ngờ nào phát hiện được khi chạy thật.

- [ ] **Bước 7: Commit nếu có sửa**

```bash
git add -A
git commit -m "chore: chay thu dau cuoi ke hoach 2a"
```

---

## Sau kế hoạch này

Kế hoạch 2b bổ sung giao diện Qt, khay hệ thống, phím media toàn cục và khôi phục hình học cửa sổ. Giao diện sẽ gọi thẳng `Playback` chứ không tự đấu dây lại `Queue` với `Player` — đó là lý do `Playback` tồn tại.

Kế hoạch 3 bổ sung hàng đợi tải, `LocalServer`, extension Chrome, theo dõi clipboard, cập nhật yt-dlp lúc chạy, và đóng gói portable bằng PyInstaller.
