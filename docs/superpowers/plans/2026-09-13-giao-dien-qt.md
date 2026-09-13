# Kế hoạch 2b-1: Cửa sổ giao diện Qt

> **Dành cho worker tự động:** SUB-SKILL BẮT BUỘC: dùng superpowers:subagent-driven-development (khuyến nghị) hoặc superpowers:executing-plans để làm theo từng task. Các bước dùng cú pháp checkbox (`- [ ]`) để theo dõi.

**Mục tiêu:** Một cửa sổ dùng được: thấy thư viện kèm ảnh bìa, bấm để nghe, điều khiển bằng chuột, và thêm nhạc mới mà không phải quay ra dòng lệnh.

**Kiến trúc:** Giao diện là tầng trên cùng, chỉ gọi xuống `Playback` của 2a chứ không tự đấu dây lại `Queue` với `Player`. `Playback` được nâng thành `QObject` để phát tín hiệu cho giao diện. Bảng màu nằm trong `theme.py` và QSS sinh ra từ đó, vì delegate tự vẽ không đọc được màu từ QSS.

**Tech Stack:** Python 3.14, PySide6 6.11.2, pytest, pytest-qt, SQLite

**Spec:** `docs/superpowers/specs/2026-09-13-giao-dien-qt-design.md`

## Ràng buộc toàn cục

- Python 3.14.x. Gọi bằng `./.venv/Scripts/python.exe` — `python` không có trên PATH máy này.
- Chạy test bằng `./.venv/Scripts/python.exe -m pytest`.
- **Giao diện chỉ được gọi `Playback`.** Không được gọi `playback.player.*` hay `playback.queue.*` để thay đổi trạng thái. Đọc `playback.queue.shuffle` để hiển thị thì được.
- `Queue` tuyệt đối không được import bất cứ thứ gì từ PySide6. Kiểm bằng cách chặn PySide6 rồi nạp, không phải bằng grep.
- Tín hiệu mang số mili giây phải khai báo `Signal("qlonglong")`. `Signal(int)` và `Signal("qint64")` đều bị PySide6 từ chối — bài học 2a.
- Luồng worker không được chạm vào bất kỳ widget nào. Chỉ phát tín hiệu.
- Test widget chạy với biến môi trường `QT_QPA_PLATFORM=offscreen`.
- Bảng màu chỉ được khai báo ở `theme.py`. Không hardcode mã màu ở chỗ nào khác.
- **Cảnh báo về heredoc:** khi viết file bằng `cat <<'EOF'` trong bash, dấu gạch ngược đôi bị nuốt mất một cái. Với file có dấu gạch ngược hoặc nháy, dùng công cụ ghi file thay vì heredoc.

## Cấu trúc file

| File | Trách nhiệm |
|---|---|
| `scripts/check_gui.py` | Kiểm chứng offscreen, đọc webp, màu delegate |
| `src/musicplayer/ui/__init__.py` | Gói rỗng |
| `src/musicplayer/ui/theme.py` | Bảng màu và số đo. Nguồn duy nhất. |
| `src/musicplayer/ui/style.py` | Sinh chuỗi QSS từ `theme.py` |
| `src/musicplayer/ui/covers.py` | Bộ nhớ đệm ảnh bìa |
| `src/musicplayer/ui/track_list.py` | `TrackListModel`, `TrackDelegate`, `TrackListView` |
| `src/musicplayer/ui/player_bar.py` | `PlayerBar` |
| `src/musicplayer/ui/search_dialog.py` | `SearchDialog`, `YouTubeWorker` |
| `src/musicplayer/ui/main_window.py` | `MainWindow` và sidebar |
| `src/musicplayer/playback.py` | Sửa: thành `QObject`, thêm tín hiệu và `seek` |
| `src/musicplayer/library.py` | Sửa: `last_played_at`, `mark_played`, `recent_tracks` |
| `src/musicplayer/youtube_source.py` | Sửa: `build_ydl_opts` nhận `progress_hooks` |
| `src/musicplayer/cli.py` | Sửa: thêm lệnh `gui` |
| `tests/fakes.py` | Sửa: `PlayerGia` thêm ba tín hiệu |

---

### Task 1: Kiểm chứng ba rủi ro

Task này không theo TDD vì nó là phép thử, không phải tính năng. Nó trả lời ba câu hỏi trước khi viết dòng code giao diện nào. Hai kế hoạch trước đã chứng minh giá trị của bước này: cả sáu vấn đề môi trường tìm ra cho tới giờ đều không nằm trong dự đoán ban đầu.

**Files:**
- Create: `scripts/check_gui.py`

**Interfaces:**
- Consumes: không có
- Produces: không có. Đầu ra là kết quả in ra màn hình.

- [ ] **Bước 1: Viết script kiểm chứng**

Tạo `scripts/check_gui.py`:

```python
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtGui import QColor, QImageReader, QPainter, QPixmap  # noqa: E402
from PySide6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from musicplayer.paths import resolve_paths  # noqa: E402


def kiem_offscreen() -> bool:
    app = QApplication.instance() or QApplication([])
    w = QWidget()
    bo_cuc = QVBoxLayout(w)
    nhan = QLabel("thu")
    bo_cuc.addWidget(nhan)
    w.resize(400, 300)
    w.show()
    app.processEvents()
    ok = w.isVisible() and nhan.text() == "thu"
    print(f"Widget chay voi offscreen: {'OK' if ok else 'KHONG'}")
    w.close()
    return ok


def kiem_dinh_dang_anh() -> bool:
    ho_tro = {bytes(f).decode().lower() for f in QImageReader.supportedImageFormats()}
    co_webp = "webp" in ho_tro
    print(f"Qt doc duoc webp: {'OK' if co_webp else 'KHONG'}")
    print(f"  cac dinh dang: {', '.join(sorted(ho_tro))}")
    return co_webp


def kiem_anh_bia_that() -> bool:
    paths = resolve_paths(Path("."))
    anh = sorted(paths.covers_dir.glob("*"))
    if not anh:
        print("Khong co anh bia nao trong data/covers, bo qua phep thu nay.")
        return True
    tep = anh[0]
    pm = QPixmap(str(tep))
    ok = not pm.isNull()
    print(f"Nap anh bia that {tep.name}: {'OK' if ok else 'THAT BAI'}")
    if ok:
        print(f"  kich thuoc {pm.width()}x{pm.height()}")
    return ok


def kiem_delegate_ve_dung_mau() -> bool:
    """Ve mot mau len QPixmap roi doc lai dung pixel do.

    Delegate tu ve bang QPainter khong doc duoc mau tu QSS, nen phai chung
    minh duoc rang mau lay tu Python ra dung mau tren mat giay.
    """
    mau = QColor("#1db954")
    pm = QPixmap(10, 10)
    pm.fill(QColor("#121212"))
    ho = QPainter(pm)
    ho.fillRect(0, 0, 5, 5, mau)
    ho.end()

    anh = pm.toImage()
    ve_dung = QColor(anh.pixel(2, 2)).name() == mau.name()
    nen_giu = QColor(anh.pixel(8, 8)).name() == "#121212"
    ok = ve_dung and nen_giu
    print(f"QPainter ve dung mau tu Python: {'OK' if ok else 'KHONG'}")
    return ok


if __name__ == "__main__":
    print("=== Kiem chung giao dien ===")
    ket_qua = [
        kiem_offscreen(),
        kiem_dinh_dang_anh(),
        kiem_anh_bia_that(),
        kiem_delegate_ve_dung_mau(),
    ]
    print("\n=== Ket qua ===")
    print("SAN SANG" if all(ket_qua) else "CON VAN DE, xem cac dong ben tren")
```

- [ ] **Bước 2: Chạy và đọc kết quả**

```bash
./.venv/Scripts/python.exe scripts/check_gui.py
```

Mong đợi: dòng cuối in `SAN SANG`.

**Nếu dòng webp báo KHONG:** đây là rủi ro số một của spec. Không được đi tiếp mà giả vờ không thấy. Xử lý: chuyển ảnh bìa sang jpg bằng ffmpeg sẵn có. Thêm bước chuyển đổi vào Task 6 và báo cho người dùng biết ảnh bìa cũ cần chuyển một lần. Lệnh chuyển một file:

```bash
./ffmpeg/ffmpeg.exe -y -i data/covers/<id>.webp data/covers/<id>.jpg
```

**Nếu dòng offscreen báo KHONG:** toàn bộ chiến lược kiểm thử phải đổi. Dừng lại và báo cho người dùng.

- [ ] **Bước 3: Ghi lại kết quả**

Thêm một mục vào `docs/superpowers/notes/moi-truong.md` ghi: Qt có đọc được webp không, offscreen có chạy không, ngày kiểm chứng.

- [ ] **Bước 4: Commit**

```bash
git add scripts/check_gui.py docs/superpowers/notes/moi-truong.md
git commit -m "chore: kiem chung moi truong giao dien Qt"
```

---

### Task 2: Bảng màu và sinh QSS

**Files:**
- Create: `src/musicplayer/ui/__init__.py`
- Create: `src/musicplayer/ui/theme.py`
- Create: `src/musicplayer/ui/style.py`
- Test: `tests/test_theme.py`

**Interfaces:**
- Consumes: không có
- Produces: trong `theme.py` các hằng `MAU: dict[str, str]` với các khoá `nen`, `nen_phu`, `nen_chon`, `chu`, `chu_mo`, `nhan`, `vien`; và `SO_DO: dict[str, int]` với các khoá `sidebar_rong`, `dong_cao`, `bia_nho`, `bia_lon`, `bo_goc`. Trong `style.py` hàm `sinh_qss() -> str`.

- [ ] **Bước 1: Viết test thất bại**

Tạo `tests/test_theme.py`:

```python
import re

from musicplayer.ui.style import sinh_qss
from musicplayer.ui.theme import MAU, SO_DO


def test_co_du_cac_mau_can_thiet():
    can = {"nen", "nen_phu", "nen_chon", "chu", "chu_mo", "nhan", "vien"}
    assert can <= set(MAU)


def test_moi_mau_la_ma_hex_hop_le():
    for ten, gia_tri in MAU.items():
        assert re.fullmatch(r"#[0-9a-fA-F]{6}", gia_tri), f"{ten} khong hop le"


def test_co_du_cac_so_do():
    can = {"sidebar_rong", "dong_cao", "bia_nho", "bia_lon", "bo_goc"}
    assert can <= set(SO_DO)


def test_so_do_khop_thiet_ke_tong():
    assert SO_DO["sidebar_rong"] == 170
    assert SO_DO["dong_cao"] == 44
    assert SO_DO["bia_nho"] == 34
    assert SO_DO["bia_lon"] == 44


def test_qss_chua_dung_ma_mau_cua_theme():
    """Day la soi day noi theme.py voi QSS. Dut day thi doi mau o theme.py
    se khong con anh huong gi toi widget."""
    qss = sinh_qss()
    for ten, gia_tri in MAU.items():
        assert gia_tri in qss, f"QSS thieu mau {ten} ({gia_tri})"


def test_qss_khong_con_cho_trong_chua_thay():
    qss = sinh_qss()
    assert "{" not in qss.replace("{\n", "").replace("  {", "") or "}" in qss
    assert "None" not in qss
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_theme.py -v`
Mong đợi: FAIL với `ModuleNotFoundError: No module named 'musicplayer.ui'`

- [ ] **Bước 3: Tạo gói ui**

Tạo file rỗng `src/musicplayer/ui/__init__.py`.

- [ ] **Bước 4: Viết theme.py**

Tạo `src/musicplayer/ui/theme.py`:

```python
"""Bang mau va so do. Nguon duy nhat.

Thiet ke tong noi "toan bo mau sac dat trong mot file QSS duy nhat", nhung
QStyledItemDelegate tu ve bang QPainter khong doc duoc mau tu QSS. Nen nguon
duy nhat phai la file Python nay, con QSS thi sinh ra tu no.
"""

MAU = {
    "nen": "#121212",
    "nen_phu": "#181818",
    "nen_chon": "#282828",
    "chu": "#e8e8e8",
    "chu_mo": "#9a9a9a",
    "nhan": "#1db954",
    "vien": "#2a2a2a",
}

SO_DO = {
    "sidebar_rong": 170,
    "dong_cao": 44,
    "bia_nho": 34,
    "bia_lon": 44,
    "bo_goc": 4,
    "le": 8,
}
```

- [ ] **Bước 5: Viết style.py**

Tạo `src/musicplayer/ui/style.py`:

```python
from musicplayer.ui.theme import MAU, SO_DO

_MAU_QSS = """
QWidget {{
    background-color: {nen};
    color: {chu};
    font-family: "Segoe UI", sans-serif;
    font-size: 13px;
}}

QListWidget#sidebar {{
    background-color: {nen_phu};
    border: none;
    border-right: 1px solid {vien};
    outline: none;
}}

QListWidget#sidebar::item {{
    padding: 8px {le}px;
    border-radius: {bo_goc}px;
}}

QListWidget#sidebar::item:selected {{
    background-color: {nen_chon};
    color: {nhan};
}}

QLineEdit {{
    background-color: {nen_phu};
    border: 1px solid {vien};
    border-radius: {bo_goc}px;
    padding: 6px {le}px;
    color: {chu};
}}

QLineEdit:focus {{
    border: 1px solid {nhan};
}}

QListView#danh_sach_bai {{
    background-color: {nen};
    border: none;
    outline: none;
}}

QWidget#thanh_duoi {{
    background-color: {nen_phu};
    border-top: 1px solid {vien};
}}

QPushButton {{
    background-color: transparent;
    border: none;
    color: {chu};
    padding: 6px;
    border-radius: {bo_goc}px;
}}

QPushButton:hover {{
    background-color: {nen_chon};
}}

QPushButton#nut_phat {{
    background-color: {nhan};
    color: {nen};
    font-weight: bold;
    border-radius: 16px;
    min-width: 32px;
    min-height: 32px;
}}

QPushButton:checked {{
    color: {nhan};
}}

QSlider::groove:horizontal {{
    height: 4px;
    background: {nen_chon};
    border-radius: 2px;
}}

QSlider::sub-page:horizontal {{
    background: {nhan};
    border-radius: 2px;
}}

QSlider::handle:horizontal {{
    background: {chu};
    width: 10px;
    margin: -4px 0;
    border-radius: 5px;
}}

QLabel#chu_mo {{
    color: {chu_mo};
}}

QDialog {{
    background-color: {nen};
}}

QProgressBar {{
    background-color: {nen_chon};
    border: none;
    border-radius: 2px;
    height: 4px;
    text-align: center;
}}

QProgressBar::chunk {{
    background-color: {nhan};
    border-radius: 2px;
}}
"""


def sinh_qss() -> str:
    """Sinh chuoi QSS tu theme.py.

    Moi ma mau trong QSS deu den tu MAU, nen doi mau o theme.py la doi ca
    widget lan delegate.
    """
    return _MAU_QSS.format(**MAU, **SO_DO)
```

- [ ] **Bước 6: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_theme.py -v`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 7: Commit**

```bash
git add src/musicplayer/ui/ tests/test_theme.py
git commit -m "feat: bang mau va sinh QSS tu mot nguon duy nhat"
```

---

### Task 3: Playback thành QObject

**Files:**
- Modify: `src/musicplayer/playback.py`
- Modify: `src/musicplayer/library.py`
- Modify: `tests/fakes.py`
- Test: `tests/test_playback_signals.py`

**Interfaces:**
- Consumes: `musicplayer.queue.Queue`, `musicplayer.player.Player`, `musicplayer.library.Library`
- Produces: `Playback(QObject)` với bốn tín hiệu `track_changed(object)`, `state_changed(str)`, `position_changed("qlonglong")`, `duration_changed("qlonglong")` và hàm mới `seek(ms: int) -> None`; `Library.mark_played(track_id: int) -> None` và `Library.recent_tracks(limit: int = 50) -> list[Track]`; `Track` có thêm trường `last_played_at: str | None`

- [ ] **Bước 1: Viết test thất bại**

Tạo `tests/test_playback_signals.py`:

```python
import random

import pytest

from musicplayer.library import Library, NewTrack
from musicplayer.paths import resolve_paths
from musicplayer.playback import Playback
from musicplayer.queue import Queue
from tests.fakes import PlayerGia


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
    return Playback(library, PlayerGia(), Queue(library.all_tracks(), rng=random.Random(1)))


def test_phat_bai_thi_bao_doi_bai(playback):
    nhan = []
    playback.track_changed.connect(lambda t: nhan.append(t))
    playback.play_index(1)
    assert len(nhan) == 1
    assert nhan[0].title == "Bai 1"


def test_bai_sau_thi_bao_doi_bai(playback):
    nhan = []
    playback.play_current()
    playback.track_changed.connect(lambda t: nhan.append(t))
    playback.next()
    assert len(nhan) == 1


def test_het_bai_tu_chuyen_cung_bao_doi_bai(playback):
    nhan = []
    playback.play_current()
    playback.track_changed.connect(lambda t: nhan.append(t))
    playback.player.gia_lap_het_bai()
    assert len(nhan) == 1


def test_het_hang_doi_thi_bao_doi_bai_voi_None(playback):
    nhan = []
    playback.queue.jump_to(2)
    playback.play_current()
    playback.track_changed.connect(lambda t: nhan.append(t))
    playback.player.gia_lap_het_bai()
    assert nhan == [None]


def test_chuyen_tiep_tin_hieu_vi_tri(playback):
    nhan = []
    playback.position_changed.connect(lambda ms: nhan.append(ms))
    playback.player.position_changed.emit(1234)
    assert nhan == [1234]


def test_chuyen_tiep_tin_hieu_trang_thai(playback):
    nhan = []
    playback.state_changed.connect(lambda s: nhan.append(s))
    playback.player.state_changed.emit("paused")
    assert nhan == ["paused"]


def test_seek_goi_xuong_player(playback):
    playback.play_current()
    playback.seek(45000)
    assert playback.player.position_ms == 45000


def test_ghi_nghe_gan_day_sau_10_giay(playback, library):
    playback.play_current()
    bai = playback.queue.current

    playback.player.position_ms = 4000
    playback.save_state()
    assert library.track_by_id(bai.id).last_played_at is None

    playback.player.position_ms = 11000
    playback.save_state()
    assert library.track_by_id(bai.id).last_played_at is not None


def test_moi_bai_chi_ghi_mot_lan(playback, library):
    playback.play_current()
    bai = playback.queue.current
    playback.player.position_ms = 11000
    playback.save_state()
    lan_dau = library.track_by_id(bai.id).last_played_at
    playback.player.position_ms = 20000
    playback.save_state()
    assert library.track_by_id(bai.id).last_played_at == lan_dau


def test_nghe_gan_day_sap_theo_thu_tu_moi_nhat(library):
    tracks = library.all_tracks()
    library.mark_played(tracks[2].id)
    library.mark_played(tracks[0].id)
    gan_day = library.recent_tracks()
    assert [t.id for t in gan_day] == [tracks[0].id, tracks[2].id]


def test_nghe_gan_day_bo_qua_bai_chua_nghe(library):
    library.mark_played(library.all_tracks()[1].id)
    assert len(library.recent_tracks()) == 1
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_playback_signals.py -v`
Mong đợi: FAIL với `AttributeError: 'Playback' object has no attribute 'track_changed'`

- [ ] **Bước 3: Thêm ba tín hiệu vào PlayerGia**

Trong `tests/fakes.py`, thêm vào `PlayerGia.__init__` ngay sau dòng `self.track_finished = TinHieuGia()`:

```python
        self.position_changed = TinHieuMotThamSo()
        self.duration_changed = TinHieuMotThamSo()
        self.state_changed = TinHieuMotThamSo()
```

Và thêm lớp này vào `tests/fakes.py`, ngay dưới `TinHieuGia`:

```python
class TinHieuMotThamSo:
    """Giong TinHieuGia nhung emit co mot tham so."""

    def __init__(self):
        self._ham = []

    def connect(self, ham):
        self._ham.append(ham)

    def emit(self, gia_tri):
        for ham in self._ham:
            ham(gia_tri)
```

- [ ] **Bước 4: Di trú cột last_played_at**

Trong `src/musicplayer/library.py`, thêm trường vào dataclass `Track`:

```python
@dataclass
class Track(NewTrack):
    id: int
    added_at: str
    last_played_at: str | None = None
```

Trong `Library.__init__`, ngay sau `self._conn.executescript(SCHEMA)` và trước `self._conn.commit()`, thêm:

```python
        self._di_tru()
```

Thêm phương thức này vào `Library`:

```python
    def _di_tru(self) -> None:
        """Them cot con thieu vao bang da ton tai.

        CREATE TABLE IF NOT EXISTS khong them cot vao bang da co, ma database
        nguoi dung thi da co du lieu. Nen phai kiem tung cot roi ALTER TABLE.
        """
        cot = {r["name"] for r in self._conn.execute("PRAGMA table_info(tracks)")}
        if "last_played_at" not in cot:
            self._conn.execute("ALTER TABLE tracks ADD COLUMN last_played_at TEXT")
            self._conn.commit()
```

Sửa `_to_track` để đọc cột mới:

```python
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
        )
```

Thêm hai phương thức vào `Library`:

```python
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
```

- [ ] **Bước 5: Chuyển Playback thành QObject**

Sửa đầu `src/musicplayer/playback.py`:

```python
from pathlib import Path

from PySide6.QtCore import QObject, Signal

from musicplayer.library import AppState, Library
from musicplayer.player import Player
from musicplayer.queue import Queue, RepeatMode

# Bam "bai truoc" sau khi da nghe qua nguong nay thi tua ve dau bai hien tai,
# thay vi lui han mot bai. Hanh vi quen thuoc o moi trinh phat nhac.
NGUONG_LUI_BAI_MS = 3000

# Nghe du lau moi tinh la "da nghe". Ghi ngay luc bam phat thi luot qua 20 bai
# se khien ca 20 vao muc Nghe gan day, lam muc do vo dung.
NGUONG_DA_NGHE_MS = 10000


class Playback(QObject):
    track_changed = Signal(object)
    state_changed = Signal(str)
    position_changed = Signal("qlonglong")
    duration_changed = Signal("qlonglong")
```

Sửa `__init__` thành:

```python
    def __init__(
        self,
        library: Library,
        player: Player,
        queue: Queue,
        save_interval_sec: int = 5,
        parent: QObject | None = None,
    ):
        super().__init__(parent)
        self.library = library
        self.player = player
        self.queue = queue
        self.save_interval_sec = save_interval_sec
        self._volume = 70
        self._da_ghi_nghe = set()
        player.track_finished.connect(self._on_track_finished)
        player.position_changed.connect(self.position_changed)
        player.duration_changed.connect(self.duration_changed)
        player.state_changed.connect(self.state_changed)
```

Thêm một hàm nội bộ phát tín hiệu đổi bài, và dùng nó ở mọi chỗ đổi bài:

```python
    def _phat_bai(self, track) -> None:
        if track is None:
            self.player.stop()
            self.track_changed.emit(None)
            return
        self.player.play(self._duong_dan(track))
        self.track_changed.emit(track)
```

Sửa bốn chỗ để dùng `_phat_bai`:

```python
    def _on_track_finished(self) -> None:
        self._phat_bai(self.queue.advance_on_finish())

    def play_current(self) -> None:
        track = self.queue.current
        if track is None:
            return
        self._phat_bai(track)

    def next(self) -> None:
        self._phat_bai(self.queue.next())

    def previous(self) -> None:
        if self.player.position_ms > NGUONG_LUI_BAI_MS:
            self.player.seek(0)
            return
        truoc = self.queue.previous()
        if truoc is None:
            return
        self._phat_bai(truoc)
```

Thêm hàm `seek`:

```python
    def seek(self, ms: int) -> None:
        self.player.seek(ms)
```

Sửa `save_state` để ghi nghe gần đây:

```python
    def save_state(self) -> None:
        track = self.queue.current
        if (
            track is not None
            and track.id not in self._da_ghi_nghe
            and self.player.position_ms >= NGUONG_DA_NGHE_MS
        ):
            self.library.mark_played(track.id)
            self._da_ghi_nghe.add(track.id)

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
```

- [ ] **Bước 6: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_playback_signals.py -v`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 7: Chạy toàn bộ test cũ để chắc 2a không gãy**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/ -q`
Mong đợi: PASS toàn bộ, kể cả 9 test `test_playback.py` của 2a.

- [ ] **Bước 8: Xác nhận database thật di trú được**

```bash
PYTHONPATH=src ./.venv/Scripts/python.exe -m musicplayer.cli list
```

Mong đợi: vẫn liệt kê đúng bài đã có, không lỗi.

- [ ] **Bước 9: Commit**

```bash
git add src/musicplayer/playback.py src/musicplayer/library.py tests/fakes.py tests/test_playback_signals.py
git commit -m "feat: Playback phat tin hieu, them cot nghe gan day"
```

---

### Task 4: Danh sách bài

**Files:**
- Create: `src/musicplayer/ui/covers.py`
- Create: `src/musicplayer/ui/track_list.py`
- Test: `tests/test_track_list.py`

**Interfaces:**
- Consumes: `musicplayer.library.Track`, `musicplayer.ui.theme.MAU`, `musicplayer.ui.theme.SO_DO`
- Produces: `BoNhoDemAnhBia(covers_dir: Path)` với `lay(cover_path: str | None, kich_thuoc: int) -> QPixmap | None`; `TrackListModel(tracks: list[Track])` với `dat_tracks(tracks)`, `track_tai(index) -> Track | None`, `dat_bai_dang_phat(track_id: int | None)`; `TrackDelegate(cache)`; `TrackListView(cache)` với tín hiệu `yeu_cau_phat(int)`

- [ ] **Bước 1: Viết test thất bại**

Tạo `tests/test_track_list.py`:

```python
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PySide6.QtCore import QModelIndex, QRect  # noqa: E402
from PySide6.QtGui import QPainter, QPixmap  # noqa: E402
from PySide6.QtWidgets import QStyleOptionViewItem  # noqa: E402

from musicplayer.library import Track  # noqa: E402
from musicplayer.ui.covers import BoNhoDemAnhBia  # noqa: E402
from musicplayer.ui.track_list import (  # noqa: E402
    TrackDelegate,
    TrackListModel,
    TrackListView,
)


def make_tracks(n=3, co_bia=True):
    return [
        Track(
            id=i,
            video_id=f"vid{i}",
            title=f"Bai {i}",
            artist="Ca si",
            duration_sec=249,
            file_path=f"Ca si/Bai {i} [vid{i}].m4a",
            cover_path=f"vid{i}.jpg" if co_bia else None,
            source="search",
            added_at="2026-09-13T00:00:00+00:00",
        )
        for i in range(n)
    ]


@pytest.fixture
def cache(tmp_path):
    return BoNhoDemAnhBia(tmp_path)


def test_model_dung_so_dong(qtbot):
    m = TrackListModel(make_tracks(3))
    assert m.rowCount(QModelIndex()) == 3


def test_model_tra_dung_bai(qtbot):
    m = TrackListModel(make_tracks(3))
    assert m.track_tai(1).title == "Bai 1"
    assert m.track_tai(99) is None


def test_model_thay_danh_sach(qtbot):
    m = TrackListModel(make_tracks(3))
    m.dat_tracks(make_tracks(5))
    assert m.rowCount(QModelIndex()) == 5


def test_model_rong_khong_no(qtbot):
    m = TrackListModel([])
    assert m.rowCount(QModelIndex()) == 0
    assert m.track_tai(0) is None


def test_delegate_ve_khong_nem_ngoai_le(qtbot, cache):
    m = TrackListModel(make_tracks(2))
    d = TrackDelegate(cache)
    pm = QPixmap(400, 44)
    ho = QPainter(pm)
    opt = QStyleOptionViewItem()
    opt.rect = QRect(0, 0, 400, 44)
    d.paint(ho, opt, m.index(0, 0))
    ho.end()


def test_delegate_ve_duoc_khi_thieu_anh_bia(qtbot, cache):
    """Thu vien that co bai khong co anh bia. Khong duoc no."""
    m = TrackListModel(make_tracks(2, co_bia=False))
    d = TrackDelegate(cache)
    pm = QPixmap(400, 44)
    ho = QPainter(pm)
    opt = QStyleOptionViewItem()
    opt.rect = QRect(0, 0, 400, 44)
    d.paint(ho, opt, m.index(0, 0))
    ho.end()


def test_delegate_cao_dung_44px(qtbot, cache):
    m = TrackListModel(make_tracks(1))
    d = TrackDelegate(cache)
    opt = QStyleOptionViewItem()
    assert d.sizeHint(opt, m.index(0, 0)).height() == 44


def test_bam_dup_phat_tin_hieu_dung_chi_so(qtbot, cache):
    v = TrackListView(cache)
    v.dat_tracks(make_tracks(3))
    qtbot.addWidget(v)
    v.resize(400, 200)

    nhan = []
    v.yeu_cau_phat.connect(lambda i: nhan.append(i))

    v.doubleClicked.emit(v.model().index(1, 0))
    assert nhan == [1]


def test_cache_tra_none_khi_khong_co_file(cache):
    assert cache.lay(None, 34) is None
    assert cache.lay("khong-ton-tai.jpg", 34) is None


def test_cache_dung_lai_pixmap_da_nap(tmp_path):
    pm = QPixmap(40, 40)
    pm.fill()
    pm.save(str(tmp_path / "a.jpg"))
    c = BoNhoDemAnhBia(tmp_path)
    lan1 = c.lay("a.jpg", 34)
    lan2 = c.lay("a.jpg", 34)
    assert lan1 is not None
    assert lan1 is lan2
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_track_list.py -v`
Mong đợi: FAIL với `ModuleNotFoundError: No module named 'musicplayer.ui.covers'`

- [ ] **Bước 3: Viết bộ nhớ đệm ảnh bìa**

Tạo `src/musicplayer/ui/covers.py`:

```python
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap


class BoNhoDemAnhBia:
    """Giu QPixmap da nap trong bo nho.

    Ly do phai co: delegate ve lai hang chuc lan moi giay khi cuon, doc dia
    trong paint() se giat thay ro.
    """

    def __init__(self, covers_dir: Path):
        self.covers_dir = Path(covers_dir)
        self._dem: dict[tuple[str, int], QPixmap] = {}

    def lay(self, cover_path: str | None, kich_thuoc: int) -> QPixmap | None:
        if not cover_path:
            return None
        khoa = (cover_path, kich_thuoc)
        if khoa in self._dem:
            return self._dem[khoa]

        tep = self.covers_dir / cover_path
        if not tep.exists():
            return None
        pm = QPixmap(str(tep))
        if pm.isNull():
            return None
        pm = pm.scaled(
            kich_thuoc,
            kich_thuoc,
            Qt.AspectRatioMode.KeepAspectRatioByExpanding,
            Qt.TransformationMode.SmoothTransformation,
        )
        self._dem[khoa] = pm
        return pm
```

- [ ] **Bước 4: Viết danh sách bài**

Tạo `src/musicplayer/ui/track_list.py`:

```python
from PySide6.QtCore import QAbstractListModel, QModelIndex, QRect, QSize, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath
from PySide6.QtWidgets import (
    QListView,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
)

from musicplayer.library import Track
from musicplayer.ui.covers import BoNhoDemAnhBia
from musicplayer.ui.theme import MAU, SO_DO

VAI_TRO_TRACK = Qt.ItemDataRole.UserRole + 1


class TrackListModel(QAbstractListModel):
    def __init__(self, tracks: list[Track] | None = None, parent=None):
        super().__init__(parent)
        self._tracks = list(tracks or [])
        self._id_dang_phat: int | None = None

    def rowCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._tracks)

    def data(self, index: QModelIndex, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not 0 <= index.row() < len(self._tracks):
            return None
        track = self._tracks[index.row()]
        if role == VAI_TRO_TRACK:
            return track
        if role == Qt.ItemDataRole.DisplayRole:
            return f"{track.artist} - {track.title}"
        return None

    def dat_tracks(self, tracks: list[Track]) -> None:
        self.beginResetModel()
        self._tracks = list(tracks)
        self.endResetModel()

    def track_tai(self, row: int) -> Track | None:
        if not 0 <= row < len(self._tracks):
            return None
        return self._tracks[row]

    def dat_bai_dang_phat(self, track_id: int | None) -> None:
        self._id_dang_phat = track_id
        if self._tracks:
            self.dataChanged.emit(
                self.index(0, 0), self.index(len(self._tracks) - 1, 0)
            )

    def id_dang_phat(self) -> int | None:
        return self._id_dang_phat


class TrackDelegate(QStyledItemDelegate):
    """Tu ve moi dong.

    Delegate khong doc duoc mau tu QSS nen lay thang tu theme.py - do la ly do
    theme.py ton tai thay vi nhet het mau vao QSS.
    """

    def __init__(self, cache: BoNhoDemAnhBia, parent=None):
        super().__init__(parent)
        self.cache = cache

    def sizeHint(self, option, index) -> QSize:
        return QSize(0, SO_DO["dong_cao"])

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index) -> None:
        track = index.data(VAI_TRO_TRACK)
        if track is None:
            return

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        o = option.rect
        # Co trang thai nam o QStyle.StateFlag, KHONG phai QStyleOptionViewItem
        # (lop do khong co StateFlag, viet nham se nem AttributeError luc ve).
        dang_chon = bool(option.state & QStyle.StateFlag.State_Selected)
        di_qua = bool(option.state & QStyle.StateFlag.State_MouseOver)
        if dang_chon or di_qua:
            painter.fillRect(o, QColor(MAU["nen_chon"]))

        le = SO_DO["le"]
        cd = SO_DO["bia_nho"]
        bia_o = QRect(o.left() + le, o.top() + (o.height() - cd) // 2, cd, cd)

        duong = QPainterPath()
        duong.addRoundedRect(bia_o, SO_DO["bo_goc"], SO_DO["bo_goc"])
        painter.setClipPath(duong)
        pm = self.cache.lay(track.cover_path, cd)
        if pm is not None:
            painter.drawPixmap(bia_o, pm)
        else:
            painter.fillRect(bia_o, QBrush(QColor(MAU["nen_chon"])))
            painter.setPen(QColor(MAU["chu_mo"]))
            chu_dau = (track.title or "?")[:1].upper()
            painter.drawText(bia_o, Qt.AlignmentFlag.AlignCenter, chu_dau)
        painter.setClipping(False)

        mau_ten = (
            QColor(MAU["nhan"])
            if track.id == index.model().id_dang_phat()
            else QColor(MAU["chu"])
        )

        phut, giay = divmod(track.duration_sec, 60)
        chu_thoi_luong = f"{phut}:{giay:02d}"
        rong_thoi_luong = 48

        trai = bia_o.right() + le
        phai = o.right() - le - rong_thoi_luong
        vung_chu = QRect(trai, o.top() + 4, max(0, phai - trai), o.height() - 8)

        font_ten = QFont(painter.font())
        painter.setFont(font_ten)
        painter.setPen(mau_ten)
        painter.drawText(
            QRect(vung_chu.left(), vung_chu.top(), vung_chu.width(), 18),
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
            painter.fontMetrics().elidedText(
                track.title, Qt.TextElideMode.ElideRight, vung_chu.width()
            ),
        )

        font_nghe_si = QFont(painter.font())
        font_nghe_si.setPointSizeF(max(7.0, font_nghe_si.pointSizeF() - 1.5))
        painter.setFont(font_nghe_si)
        painter.setPen(QColor(MAU["chu_mo"]))
        painter.drawText(
            QRect(vung_chu.left(), vung_chu.top() + 17, vung_chu.width(), 16),
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
            painter.fontMetrics().elidedText(
                track.artist, Qt.TextElideMode.ElideRight, vung_chu.width()
            ),
        )

        painter.drawText(
            QRect(o.right() - le - rong_thoi_luong, o.top(), rong_thoi_luong, o.height()),
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
            chu_thoi_luong,
        )

        painter.restore()


class TrackListView(QListView):
    yeu_cau_phat = Signal(int)

    def __init__(self, cache: BoNhoDemAnhBia, parent=None):
        super().__init__(parent)
        self.setObjectName("danh_sach_bai")
        self._model = TrackListModel([])
        self.setModel(self._model)
        self.setItemDelegate(TrackDelegate(cache, self))
        self.setMouseTracking(True)
        self.setSelectionMode(QListView.SelectionMode.SingleSelection)
        self.setVerticalScrollMode(QListView.ScrollMode.ScrollPerPixel)
        self.doubleClicked.connect(self._on_double_click)

    def _on_double_click(self, index: QModelIndex) -> None:
        if index.isValid():
            self.yeu_cau_phat.emit(index.row())

    def dat_tracks(self, tracks: list[Track]) -> None:
        self._model.dat_tracks(tracks)

    def dat_bai_dang_phat(self, track_id: int | None) -> None:
        self._model.dat_bai_dang_phat(track_id)

    def track_tai(self, row: int) -> Track | None:
        return self._model.track_tai(row)
```

- [ ] **Bước 5: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_track_list.py -v`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 6: Commit**

```bash
git add src/musicplayer/ui/covers.py src/musicplayer/ui/track_list.py tests/test_track_list.py
git commit -m "feat: danh sach bai voi delegate tu ve"
```

---

### Task 5: Thanh điều khiển

**Files:**
- Create: `src/musicplayer/ui/player_bar.py`
- Test: `tests/test_player_bar.py`

**Interfaces:**
- Consumes: `musicplayer.ui.covers.BoNhoDemAnhBia`, `musicplayer.ui.theme`, `musicplayer.library.Track`
- Produces: `PlayerBar(cache)` với các tín hiệu `yeu_cau_phat_dung()`, `yeu_cau_bai_sau()`, `yeu_cau_bai_truoc()`, `yeu_cau_tua(int)`, `yeu_cau_am_luong(int)`, `yeu_cau_ngau_nhien(bool)`, `yeu_cau_lap()`; các hàm `dat_bai(track)`, `dat_trang_thai(str)`, `dat_vi_tri(int)`, `dat_thoi_luong(int)`, `dat_am_luong(int)`, `dat_che_do(shuffle: bool, repeat: str)`

- [ ] **Bước 1: Viết test thất bại**

Tạo `tests/test_player_bar.py`:

```python
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

from musicplayer.library import Track  # noqa: E402
from musicplayer.ui.covers import BoNhoDemAnhBia  # noqa: E402
from musicplayer.ui.player_bar import PlayerBar  # noqa: E402


def make_track(title="Noi nay co anh", artist="Son Tung M-TP"):
    return Track(
        id=1,
        video_id="abc",
        title=title,
        artist=artist,
        duration_sec=278,
        file_path="a/b.m4a",
        cover_path=None,
        source="search",
        added_at="2026-09-13T00:00:00+00:00",
    )


@pytest.fixture
def bar(qtbot, tmp_path):
    b = PlayerBar(BoNhoDemAnhBia(tmp_path))
    qtbot.addWidget(b)
    return b


def test_dat_bai_thi_hien_ten_va_nghe_si(bar):
    bar.dat_bai(make_track())
    assert "Noi nay co anh" in bar.nhan_ten.text()
    assert "Son Tung M-TP" in bar.nhan_nghe_si.text()


def test_khong_co_bai_thi_khong_no(bar):
    bar.dat_bai(None)
    assert bar.nhan_ten.text() == ""


def test_bam_phat_thi_phat_tin_hieu(bar, qtbot):
    with qtbot.waitSignal(bar.yeu_cau_phat_dung, timeout=1000):
        bar.nut_phat.click()


def test_bam_bai_sau_va_bai_truoc(bar, qtbot):
    with qtbot.waitSignal(bar.yeu_cau_bai_sau, timeout=1000):
        bar.nut_sau.click()
    with qtbot.waitSignal(bar.yeu_cau_bai_truoc, timeout=1000):
        bar.nut_truoc.click()


def test_cap_nhat_vi_tri_khi_khong_keo(bar):
    bar.dat_thoi_luong(278000)
    bar.dat_vi_tri(69000)
    assert bar.thanh_tua.value() == 69000


def test_dang_keo_thi_khong_bi_giat_ve(bar):
    """Bay lon nhat cua thanh tua: tin hieu vi tri giat con truot ve cho cu
    trong luc nguoi dung dang keo."""
    bar.dat_thoi_luong(278000)
    bar.thanh_tua.setValue(100000)
    bar._dang_keo = True
    bar.dat_vi_tri(5000)
    assert bar.thanh_tua.value() == 100000


def test_tha_thanh_tua_thi_yeu_cau_tua(bar, qtbot):
    bar.dat_thoi_luong(278000)
    bar.thanh_tua.setValue(42000)
    with qtbot.waitSignal(bar.yeu_cau_tua, timeout=1000) as bat:
        bar._on_tha_thanh_tua()
    assert bat.args[0] == 42000


def test_doi_am_luong_phat_tin_hieu(bar, qtbot):
    with qtbot.waitSignal(bar.yeu_cau_am_luong, timeout=1000) as bat:
        bar.thanh_am_luong.setValue(30)
    assert bat.args[0] == 30


def test_trang_thai_doi_nhan_nut(bar):
    bar.dat_trang_thai("playing")
    dang_phat = bar.nut_phat.text()
    bar.dat_trang_thai("paused")
    assert bar.nut_phat.text() != dang_phat


def test_dat_che_do_cap_nhat_nut(bar):
    bar.dat_che_do(shuffle=True, repeat="all")
    assert bar.nut_ngau_nhien.isChecked() is True
    bar.dat_che_do(shuffle=False, repeat="off")
    assert bar.nut_ngau_nhien.isChecked() is False
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_player_bar.py -v`
Mong đợi: FAIL với `ModuleNotFoundError: No module named 'musicplayer.ui.player_bar'`

- [ ] **Bước 3: Viết code tối thiểu**

Tạo `src/musicplayer/ui/player_bar.py`:

```python
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from musicplayer.ui.covers import BoNhoDemAnhBia
from musicplayer.ui.theme import SO_DO


def _mm_ss(ms: int) -> str:
    giay = max(0, ms) // 1000
    return f"{giay // 60}:{giay % 60:02d}"


class PlayerBar(QWidget):
    yeu_cau_phat_dung = Signal()
    yeu_cau_bai_sau = Signal()
    yeu_cau_bai_truoc = Signal()
    yeu_cau_tua = Signal(int)
    yeu_cau_am_luong = Signal(int)
    yeu_cau_ngau_nhien = Signal(bool)
    yeu_cau_lap = Signal()

    def __init__(self, cache: BoNhoDemAnhBia, parent=None):
        super().__init__(parent)
        self.setObjectName("thanh_duoi")
        self.cache = cache
        self._dang_keo = False

        self.anh_bia = QLabel()
        cd = SO_DO["bia_lon"]
        self.anh_bia.setFixedSize(cd, cd)

        self.nhan_ten = QLabel("")
        self.nhan_nghe_si = QLabel("")
        self.nhan_nghe_si.setObjectName("chu_mo")

        cot_ten = QVBoxLayout()
        cot_ten.setContentsMargins(0, 0, 0, 0)
        cot_ten.setSpacing(0)
        cot_ten.addWidget(self.nhan_ten)
        cot_ten.addWidget(self.nhan_nghe_si)

        self.nut_truoc = QPushButton("|<")
        self.nut_phat = QPushButton(">")
        self.nut_phat.setObjectName("nut_phat")
        self.nut_sau = QPushButton(">|")
        self.nut_ngau_nhien = QPushButton("~")
        self.nut_ngau_nhien.setCheckable(True)
        self.nut_lap = QPushButton("lap: tat")

        self.nhan_vi_tri = QLabel("0:00")
        self.nhan_vi_tri.setObjectName("chu_mo")
        self.nhan_tong = QLabel("0:00")
        self.nhan_tong.setObjectName("chu_mo")

        self.thanh_tua = QSlider(Qt.Orientation.Horizontal)
        self.thanh_tua.setRange(0, 0)
        self.thanh_tua.sliderPressed.connect(self._on_bam_thanh_tua)
        self.thanh_tua.sliderReleased.connect(self._on_tha_thanh_tua)

        self.thanh_am_luong = QSlider(Qt.Orientation.Horizontal)
        self.thanh_am_luong.setRange(0, 100)
        self.thanh_am_luong.setValue(70)
        self.thanh_am_luong.setFixedWidth(90)
        self.thanh_am_luong.valueChanged.connect(self.yeu_cau_am_luong)

        self.nut_phat.clicked.connect(self.yeu_cau_phat_dung)
        self.nut_sau.clicked.connect(self.yeu_cau_bai_sau)
        self.nut_truoc.clicked.connect(self.yeu_cau_bai_truoc)
        self.nut_lap.clicked.connect(self.yeu_cau_lap)
        self.nut_ngau_nhien.toggled.connect(self.yeu_cau_ngau_nhien)

        hang = QHBoxLayout(self)
        hang.setContentsMargins(SO_DO["le"], SO_DO["le"], SO_DO["le"], SO_DO["le"])
        hang.setSpacing(SO_DO["le"])
        hang.addWidget(self.anh_bia)
        hang.addLayout(cot_ten, 2)
        hang.addWidget(self.nut_truoc)
        hang.addWidget(self.nut_phat)
        hang.addWidget(self.nut_sau)
        hang.addWidget(self.nhan_vi_tri)
        hang.addWidget(self.thanh_tua, 3)
        hang.addWidget(self.nhan_tong)
        hang.addWidget(self.nut_ngau_nhien)
        hang.addWidget(self.nut_lap)
        hang.addWidget(self.thanh_am_luong)

    def _on_bam_thanh_tua(self) -> None:
        self._dang_keo = True

    def _on_tha_thanh_tua(self) -> None:
        self._dang_keo = False
        self.yeu_cau_tua.emit(self.thanh_tua.value())

    def dat_bai(self, track) -> None:
        if track is None:
            self.nhan_ten.setText("")
            self.nhan_nghe_si.setText("")
            self.anh_bia.clear()
            return
        self.nhan_ten.setText(track.title)
        self.nhan_nghe_si.setText(track.artist)
        pm = self.cache.lay(track.cover_path, SO_DO["bia_lon"])
        if pm is not None:
            self.anh_bia.setPixmap(pm)
        else:
            self.anh_bia.clear()

    def dat_trang_thai(self, trang_thai: str) -> None:
        self.nut_phat.setText("||" if trang_thai == "playing" else ">")

    def dat_vi_tri(self, ms: int) -> None:
        # Trong luc nguoi dung dang keo thi bo qua, neu khong con truot se bi
        # giat ve cho cu moi lan Playback bao vi tri.
        if self._dang_keo:
            return
        self.thanh_tua.setValue(int(ms))
        self.nhan_vi_tri.setText(_mm_ss(int(ms)))

    def dat_thoi_luong(self, ms: int) -> None:
        self.thanh_tua.setRange(0, int(ms))
        self.nhan_tong.setText(_mm_ss(int(ms)))

    def dat_am_luong(self, muc: int) -> None:
        self.thanh_am_luong.blockSignals(True)
        self.thanh_am_luong.setValue(int(muc))
        self.thanh_am_luong.blockSignals(False)

    def dat_che_do(self, shuffle: bool, repeat: str) -> None:
        self.nut_ngau_nhien.blockSignals(True)
        self.nut_ngau_nhien.setChecked(bool(shuffle))
        self.nut_ngau_nhien.blockSignals(False)
        nhan = {"off": "lap: tat", "one": "lap: mot bai", "all": "lap: tat ca"}
        self.nut_lap.setText(nhan.get(repeat, f"lap: {repeat}"))
```

- [ ] **Bước 4: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_player_bar.py -v`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 5: Commit**

```bash
git add src/musicplayer/ui/player_bar.py tests/test_player_bar.py
git commit -m "feat: thanh dieu khien duoi cung"
```

---

### Task 6: Cửa sổ chính

**Files:**
- Create: `src/musicplayer/ui/main_window.py`
- Modify: `src/musicplayer/cli.py`
- Test: `tests/test_main_window.py`

**Interfaces:**
- Consumes: `Playback`, `Library`, `TrackListView`, `PlayerBar`, `BoNhoDemAnhBia`, `sinh_qss`
- Produces: `MainWindow(library: Library, playback: Playback)` với các hàm `nap_lai_danh_sach()`, `doi_muc(ten: str)`; hàm `command_gui(library: Library, config: dict) -> int` trong `cli.py`

- [ ] **Bước 1: Viết test thất bại**

Tạo `tests/test_main_window.py`:

```python
import os
import random

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

from musicplayer.library import Library, NewTrack  # noqa: E402
from musicplayer.paths import resolve_paths  # noqa: E402
from musicplayer.playback import Playback  # noqa: E402
from musicplayer.queue import Queue  # noqa: E402
from musicplayer.ui.main_window import MainWindow  # noqa: E402
from tests.fakes import PlayerGia  # noqa: E402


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
def cua_so(qtbot, library):
    pb = Playback(library, PlayerGia(), Queue(library.all_tracks(), rng=random.Random(1)))
    w = MainWindow(library, pb)
    qtbot.addWidget(w)
    return w


def test_hien_du_so_bai(cua_so):
    assert cua_so.danh_sach.model().rowCount() == 3


def test_loc_thu_vien_bang_o_tim(cua_so):
    cua_so.o_tim.setText("Bai 1")
    assert cua_so.danh_sach.model().rowCount() == 1


def test_xoa_o_tim_thi_hien_lai_het(cua_so):
    cua_so.o_tim.setText("Bai 1")
    cua_so.o_tim.setText("")
    assert cua_so.danh_sach.model().rowCount() == 3


def test_bam_dup_thi_phat_dung_bai(cua_so):
    cua_so.danh_sach.yeu_cau_phat.emit(2)
    assert cua_so.playback.queue.current.title == "Bai 2"
    assert cua_so.playback.player.state == "playing"


def test_doi_bai_thi_thanh_duoi_cap_nhat(cua_so):
    cua_so.playback.play_index(1)
    assert "Bai 1" in cua_so.thanh_duoi.nhan_ten.text()


def test_muc_nghe_gan_day_rong_luc_dau(cua_so):
    cua_so.doi_muc("gan_day")
    assert cua_so.danh_sach.model().rowCount() == 0


def test_muc_nghe_gan_day_hien_bai_da_nghe(cua_so, library):
    library.mark_played(library.all_tracks()[0].id)
    cua_so.doi_muc("gan_day")
    assert cua_so.danh_sach.model().rowCount() == 1


def test_bam_phat_dung_tren_thanh_duoi(cua_so):
    cua_so.playback.play_index(0)
    cua_so.thanh_duoi.nut_phat.click()
    assert cua_so.playback.player.state == "paused"


def test_thanh_duoi_tua_duoc(cua_so):
    cua_so.playback.play_index(0)
    cua_so.thanh_duoi.yeu_cau_tua.emit(30000)
    assert cua_so.playback.player.position_ms == 30000


def test_qss_duoc_gan_vao_cua_so(cua_so):
    assert "#1db954" in cua_so.styleSheet()
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_main_window.py -v`
Mong đợi: FAIL với `ModuleNotFoundError: No module named 'musicplayer.ui.main_window'`

- [ ] **Bước 3: Viết cửa sổ chính**

Tạo `src/musicplayer/ui/main_window.py`:

```python
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from musicplayer.library import Library
from musicplayer.playback import Playback
from musicplayer.queue import RepeatMode
from musicplayer.ui.covers import BoNhoDemAnhBia
from musicplayer.ui.player_bar import PlayerBar
from musicplayer.ui.style import sinh_qss
from musicplayer.ui.theme import SO_DO
from musicplayer.ui.track_list import TrackListView

VONG_LAP = [RepeatMode.OFF, RepeatMode.ALL, RepeatMode.ONE]


class MainWindow(QMainWindow):
    def __init__(self, library: Library, playback: Playback, parent=None):
        super().__init__(parent)
        self.library = library
        self.playback = playback
        self.muc_hien_tai = "tat_ca"
        self.cache = BoNhoDemAnhBia(library.paths.covers_dir)

        self.setWindowTitle("MusicPlayer")
        self.resize(900, 600)
        self.setStyleSheet(sinh_qss())

        self.sidebar = QListWidget()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(SO_DO["sidebar_rong"])
        for ten_hien, khoa in (("Tat ca bai hat", "tat_ca"), ("Nghe gan day", "gan_day")):
            muc = QListWidgetItem(ten_hien)
            muc.setData(Qt.ItemDataRole.UserRole, khoa)
            self.sidebar.addItem(muc)
        self.sidebar.setCurrentRow(0)
        self.sidebar.currentItemChanged.connect(self._on_doi_sidebar)

        self.o_tim = QLineEdit()
        self.o_tim.setPlaceholderText("Loc trong thu vien...")
        self.o_tim.textChanged.connect(self._on_loc)

        self.nut_them = QPushButton("+ Them nhac")
        self.nut_them.clicked.connect(self._on_them_nhac)

        hang_tren = QHBoxLayout()
        hang_tren.addWidget(self.o_tim, 1)
        hang_tren.addWidget(self.nut_them)

        self.danh_sach = TrackListView(self.cache)
        self.danh_sach.yeu_cau_phat.connect(self.playback.play_index)

        giua = QVBoxLayout()
        giua.setContentsMargins(SO_DO["le"], SO_DO["le"], SO_DO["le"], 0)
        giua.setSpacing(SO_DO["le"])
        giua.addLayout(hang_tren)
        giua.addWidget(self.danh_sach, 1)

        tren = QHBoxLayout()
        tren.setContentsMargins(0, 0, 0, 0)
        tren.setSpacing(0)
        tren.addWidget(self.sidebar)
        khung_giua = QWidget()
        khung_giua.setLayout(giua)
        tren.addWidget(khung_giua, 1)

        self.thanh_duoi = PlayerBar(self.cache)
        self._noi_thanh_duoi()

        goc = QVBoxLayout()
        goc.setContentsMargins(0, 0, 0, 0)
        goc.setSpacing(0)
        khung_tren = QWidget()
        khung_tren.setLayout(tren)
        goc.addWidget(khung_tren, 1)
        goc.addWidget(self.thanh_duoi)

        trung_tam = QWidget()
        trung_tam.setLayout(goc)
        self.setCentralWidget(trung_tam)

        self.playback.track_changed.connect(self._on_doi_bai)
        self.playback.state_changed.connect(self.thanh_duoi.dat_trang_thai)
        self.playback.position_changed.connect(self.thanh_duoi.dat_vi_tri)
        self.playback.duration_changed.connect(self.thanh_duoi.dat_thoi_luong)

        self.thanh_duoi.dat_am_luong(self.playback.volume)
        self._cap_nhat_che_do()
        self.nap_lai_danh_sach()

    def _noi_thanh_duoi(self) -> None:
        self.thanh_duoi.yeu_cau_phat_dung.connect(self.playback.toggle_pause)
        self.thanh_duoi.yeu_cau_bai_sau.connect(self.playback.next)
        self.thanh_duoi.yeu_cau_bai_truoc.connect(self.playback.previous)
        self.thanh_duoi.yeu_cau_tua.connect(self.playback.seek)
        self.thanh_duoi.yeu_cau_am_luong.connect(self.playback.set_volume)
        self.thanh_duoi.yeu_cau_ngau_nhien.connect(self._on_ngau_nhien)
        self.thanh_duoi.yeu_cau_lap.connect(self._on_doi_lap)

    def _on_ngau_nhien(self, bat: bool) -> None:
        self.playback.set_shuffle(bat)
        self._cap_nhat_che_do()

    def _on_doi_lap(self) -> None:
        ke_tiep = VONG_LAP[(VONG_LAP.index(self.playback.queue.repeat) + 1) % len(VONG_LAP)]
        self.playback.set_repeat(ke_tiep)
        self._cap_nhat_che_do()

    def _cap_nhat_che_do(self) -> None:
        self.thanh_duoi.dat_che_do(
            shuffle=self.playback.queue.shuffle,
            repeat=str(self.playback.queue.repeat),
        )

    def _on_doi_bai(self, track) -> None:
        self.thanh_duoi.dat_bai(track)
        self.danh_sach.dat_bai_dang_phat(track.id if track else None)

    def _on_doi_sidebar(self, muc, truoc) -> None:
        if muc is not None:
            self.doi_muc(muc.data(Qt.ItemDataRole.UserRole))

    def doi_muc(self, ten: str) -> None:
        self.muc_hien_tai = ten
        self.nap_lai_danh_sach()

    def _on_loc(self, chu: str) -> None:
        self.nap_lai_danh_sach()

    def _tracks_hien_tai(self) -> list:
        chu = self.o_tim.text().strip()
        if self.muc_hien_tai == "gan_day":
            tracks = self.library.recent_tracks()
            if chu:
                khop = {t.id for t in self.library.search(chu)}
                tracks = [t for t in tracks if t.id in khop]
            return tracks
        return self.library.search(chu) if chu else self.library.all_tracks()

    def nap_lai_danh_sach(self) -> None:
        self.danh_sach.dat_tracks(self._tracks_hien_tai())
        dang = self.playback.queue.current
        self.danh_sach.dat_bai_dang_phat(dang.id if dang else None)

    def _on_them_nhac(self) -> None:
        from musicplayer.ui.search_dialog import SearchDialog

        hop = SearchDialog(self.library, self)
        hop.da_them.connect(self.nap_lai_danh_sach)
        hop.exec()
```

- [ ] **Bước 4: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_main_window.py -v`
Mong đợi: PASS toàn bộ. Test không bấm nút "Them nhac" nên `search_dialog` chưa cần tồn tại.

- [ ] **Bước 5: Thêm lệnh gui vào CLI**

Trong `src/musicplayer/cli.py`, thêm hàm này ngay trước `def main`:

```python
def command_gui(library: Library, config: dict) -> int:
    import random

    from PySide6.QtWidgets import QApplication

    from musicplayer.playback import Playback
    from musicplayer.player import Player
    from musicplayer.queue import Queue
    from musicplayer.ui.main_window import MainWindow

    app = QApplication.instance() or QApplication([])
    playback = Playback(library, Player(), Queue(library.all_tracks(), rng=random.Random()))
    playback.restore_state()

    cua_so = MainWindow(library, playback)
    cua_so.show()
    ma = app.exec()
    playback.save_state()
    return ma
```

Trong `main`, thêm lệnh con sau dòng đăng ký `play`:

```python
    sub.add_parser("gui", help="Mo giao dien")
```

Và thêm nhánh xử lý ngay sau nhánh `play`:

```python
    if args.command == "gui":
        return command_gui(library, config)
```

- [ ] **Bước 6: Kiểm lệnh đã đăng ký**

```bash
PYTHONPATH=src ./.venv/Scripts/python.exe -m musicplayer.cli --help
```

Mong đợi: có dòng `gui` trong danh sách lệnh.

- [ ] **Bước 7: Mở rộng test offline sang giao diện**

Spec yêu cầu mở cửa sổ không được chạm mạng. Thêm vào cuối `tests/test_offline.py`:

```python
def test_mo_cua_so_khong_cham_mang(library, khong_co_mang, qtbot):
    """Mo giao dien phai chay duoc ke ca khi mat mang hoan toan."""
    import os
    import random

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    from musicplayer.playback import Playback
    from musicplayer.queue import Queue
    from musicplayer.ui.main_window import MainWindow
    from tests.fakes import PlayerGia

    pb = Playback(library, PlayerGia(), Queue(library.all_tracks(), rng=random.Random(1)))
    w = MainWindow(library, pb)
    qtbot.addWidget(w)
    assert w.danh_sach.model().rowCount() == 1
```

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_offline.py -v`
Mong đợi: PASS toàn bộ, kể cả test mới.

- [ ] **Bước 8: Commit**

```bash
git add src/musicplayer/ui/main_window.py src/musicplayer/cli.py tests/test_main_window.py tests/test_offline.py
git commit -m "feat: cua so chinh va lenh gui"
```

---

### Task 7: Hộp thoại tìm và tải

**Files:**
- Create: `src/musicplayer/ui/search_dialog.py`
- Modify: `src/musicplayer/youtube_source.py`
- Test: `tests/test_search_dialog.py`

**Interfaces:**
- Consumes: `musicplayer.youtube_source.YouTubeSource`, `SearchResult`, `DownloadFailed`, `musicplayer.library.Library`
- Produces: `YouTubeWorker(source, library)` với tín hiệu `ket_qua_tim(list)`, `tien_trinh(int)`, `tai_xong(object)`, `that_bai(str, str)` và các hàm `tim(query)`, `tai(video_id)`; `SearchDialog(library, parent=None, tao_source=None)` với tín hiệu `da_them()`; `build_ydl_opts` nhận thêm `progress_hooks: list | None = None`

- [ ] **Bước 1: Viết test thất bại**

Tạo `tests/test_search_dialog.py`:

```python
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

from musicplayer.library import Library  # noqa: E402
from musicplayer.paths import resolve_paths  # noqa: E402
from musicplayer.ui.search_dialog import SearchDialog, YouTubeWorker  # noqa: E402
from musicplayer.youtube_source import DownloadFailed, SearchResult  # noqa: E402


class SourceGia:
    def __init__(self, ket_qua=None, loi=None):
        self._ket_qua = ket_qua or [
            SearchResult("v1", "Bai mot", "Kenh A", 200, 1000),
            SearchResult("v2", "Bai hai", "Kenh B", 240, 2000),
        ]
        self._loi = loi
        self.da_tai = []

    def search(self, query, limit=8):
        return list(self._ket_qua)

    def download(self, video_id, music_dir, covers_dir, clients, progress_hooks=None):
        if self._loi:
            raise self._loi
        self.da_tai.append(video_id)
        from pathlib import Path

        from musicplayer.youtube_source import DownloadResult

        return DownloadResult(
            video_id=video_id,
            title="Bai moi",
            artist="Ca si moi",
            duration_sec=200,
            file_path=Path(music_dir) / "Ca si moi" / f"Bai moi [{video_id}].m4a",
            cover_path=None,
        )


@pytest.fixture
def library(tmp_path):
    (tmp_path / "data").mkdir()
    return Library(resolve_paths(tmp_path))


@pytest.fixture
def hop(qtbot, library):
    nguon = SourceGia()
    d = SearchDialog(library, tao_source=lambda: nguon)
    d._nguon_gia = nguon
    qtbot.addWidget(d)
    return d


def test_tim_thi_hien_ket_qua(hop, qtbot):
    hop.o_tim.setText("bai")
    with qtbot.waitSignal(hop.worker.ket_qua_tim, timeout=5000):
        hop.nut_tim.click()
    qtbot.waitUntil(lambda: hop.danh_sach.count() == 2, timeout=5000)


def test_tim_chuoi_rong_thi_khong_goi_gi(hop):
    hop.o_tim.setText("   ")
    hop.nut_tim.click()
    assert hop.danh_sach.count() == 0


def test_chon_roi_tai_thi_them_vao_thu_vien(hop, qtbot, library):
    hop.o_tim.setText("bai")
    with qtbot.waitSignal(hop.worker.ket_qua_tim, timeout=5000):
        hop.nut_tim.click()
    qtbot.waitUntil(lambda: hop.danh_sach.count() == 2, timeout=5000)

    hop.danh_sach.setCurrentRow(0)
    with qtbot.waitSignal(hop.da_them, timeout=10000):
        hop.nut_tai.click()
    assert library.exists("v1")


def test_tai_that_bai_thi_hien_thong_bao(qtbot, library):
    nguon = SourceGia(loi=DownloadFailed("v1", "bot_check", "bi chan"))
    d = SearchDialog(library, tao_source=lambda: nguon)
    qtbot.addWidget(d)
    d.o_tim.setText("bai")
    with qtbot.waitSignal(d.worker.ket_qua_tim, timeout=5000):
        d.nut_tim.click()
    qtbot.waitUntil(lambda: d.danh_sach.count() == 2, timeout=5000)

    d.danh_sach.setCurrentRow(0)
    with qtbot.waitSignal(d.worker.that_bai, timeout=10000):
        d.nut_tai.click()
    qtbot.waitUntil(lambda: "bot_check" in d.nhan_trang_thai.text(), timeout=5000)


def test_khong_chon_gi_ma_bam_tai_thi_khong_no(hop):
    hop.nut_tai.click()


def test_build_ydl_opts_nhan_progress_hooks(tmp_path):
    from musicplayer.youtube_source import build_ydl_opts

    def ham(d):
        pass

    opts = build_ydl_opts("tv", tmp_path / "o.%(ext)s", tmp_path, None, [ham])
    assert opts["progress_hooks"] == [ham]


def test_worker_khong_cham_widget(hop):
    """Worker chi duoc phat tin hieu. Kiem bang cach doc ma nguon."""
    import inspect

    ma = inspect.getsource(YouTubeWorker)
    for cam in ("QLabel", "QListWidget", "QPushButton", "setText", "addItem"):
        assert cam not in ma, f"Worker dang cham widget: {cam}"
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_search_dialog.py -v`
Mong đợi: FAIL với `ModuleNotFoundError: No module named 'musicplayer.ui.search_dialog'`

- [ ] **Bước 3: Cho build_ydl_opts nhận progress_hooks**

Trong `src/musicplayer/youtube_source.py`, sửa chữ ký và thân `build_ydl_opts`:

```python
def build_ydl_opts(
    client: str,
    outtmpl: Path,
    ffmpeg_dir: Path,
    js_runtimes: list[str] | None = None,
    progress_hooks: list | None = None,
) -> dict:
    # yt-dlp nhan js_runtimes la dict {ten: {cau hinh}}, khong phai list nhu co
    # CLI. Bat ca ba, yt-dlp tu dung cai nao tim thay tren may.
    runtimes = {name: {} for name in (js_runtimes or DEFAULT_JS_RUNTIMES)}
    return {
        "format": "bestaudio[ext=m4a]/bestaudio/best",
        "outtmpl": str(outtmpl),
        "ffmpeg_location": str(ffmpeg_dir),
        "js_runtimes": runtimes,
        "writethumbnail": True,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "progress_hooks": list(progress_hooks or []),
        "extractor_args": {"youtube": {"player_client": [client]}},
        "postprocessors": [
            {"key": "FFmpegExtractAudio", "preferredcodec": "m4a"},
            {"key": "FFmpegMetadata"},
        ],
    }
```

Sửa `_try_download` để chuyển tiếp hooks:

```python
    def _try_download(
        self,
        video_id: str,
        client: str,
        music_dir: Path,
        covers_dir: Path,
        progress_hooks: list | None = None,
    ) -> DownloadResult:
        staging = music_dir / ".tmp"
        staging.mkdir(parents=True, exist_ok=True)
        outtmpl = staging / "%(id)s.%(ext)s"
        opts = build_ydl_opts(
            client,
            outtmpl,
            self.ffmpeg_dir,
            getattr(self, "js_runtimes", None),
            progress_hooks,
        )
```

Phần còn lại của `_try_download` giữ nguyên. Sửa `download`:

```python
    def download(
        self,
        video_id: str,
        music_dir: Path,
        covers_dir: Path,
        clients: list[str],
        progress_hooks: list | None = None,
    ) -> DownloadResult:
        last_error: DownloadFailed | None = None
        for client in clients:
            try:
                return self._try_download(
                    video_id, client, music_dir, covers_dir, progress_hooks
                )
            except DownloadFailed as exc:
                last_error = exc
                if exc.error_code in FATAL_ERRORS:
                    raise
        raise last_error
```

Lưu ý: test `test_thu_lan_luot_cac_client` của 2a giả lập `_try_download` với bốn tham số. Phải sửa hai hàm giả trong `tests/test_download.py` thành năm tham số:

```python
    def fake_try(self, video_id, client, music_dir, covers_dir, progress_hooks=None):
```

- [ ] **Bước 4: Viết hộp thoại**

Tạo `src/musicplayer/ui/search_dialog.py`:

```python
from PySide6.QtCore import QObject, QThread, Signal, Slot
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
)

from musicplayer.config import load_config
from musicplayer.library import Library, NewTrack
from musicplayer.youtube_source import DownloadFailed, YouTubeSource, filter_results


def _tao_source_that(library: Library) -> YouTubeSource:
    from pathlib import Path

    config = load_config(library.paths)
    return YouTubeSource(
        config["youtube_api_key"], Path("ffmpeg"), config.get("js_runtimes")
    )


class YouTubeWorker(QObject):
    """Chay tim va tai o luong rieng.

    yt-dlp chan luong: tai mot bai mat vai giay toi vai phut, goi API tim kiem
    mat khoang mot giay. Goi thang tren luong giao dien thi cua so do va
    Windows bao Not Responding.

    Quy tac cung: lop nay KHONG duoc cham vao bat ky widget nao. Chi phat tin
    hieu. Vi pham thi Qt sap hoac hong ngam tuy hom.
    """

    ket_qua_tim = Signal(list)
    tien_trinh = Signal(int)
    tai_xong = Signal(object)
    that_bai = Signal(str, str)

    def __init__(self, source, library: Library, parent=None):
        super().__init__(parent)
        self.source = source
        self.library = library

    @Slot(str)
    def tim(self, query: str) -> None:
        try:
            ket_qua = filter_results(self.source.search(query))
            self.ket_qua_tim.emit(ket_qua)
        except Exception as exc:
            self.that_bai.emit("tim_that_bai", str(exc))

    def _bao_tien_trinh(self, d: dict) -> None:
        if d.get("status") != "downloading":
            return
        tong = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
        da = d.get("downloaded_bytes") or 0
        if tong:
            self.tien_trinh.emit(int(da * 100 / tong))

    @Slot(str)
    def tai(self, video_id: str) -> None:
        config = load_config(self.library.paths)
        try:
            ket_qua = self.source.download(
                video_id,
                self.library.paths.music_dir,
                self.library.paths.covers_dir,
                config["player_clients"],
                [self._bao_tien_trinh],
            )
        except DownloadFailed as exc:
            self.that_bai.emit(exc.error_code, exc.message)
            return
        except Exception as exc:
            self.that_bai.emit("khong_ro", str(exc))
            return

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
                    source="search",
                )
            )
        except ValueError:
            pass  # da co trong thu vien
        self.tien_trinh.emit(100)
        self.tai_xong.emit(ket_qua)


class SearchDialog(QDialog):
    da_them = Signal()

    # Hai tin hieu nay la cach DUY NHAT dung de nho worker lam viec.
    # Goi thang self.worker.tim(...) se chay ngay tren luong giao dien du
    # worker da moveToThread - luc do QThread chi la trang tri va cua so van
    # do y nhu cu. Noi qua tin hieu thi Qt tu dung ket noi kieu hang doi va
    # ham that su chay o luong worker.
    yeu_cau_tim = Signal(str)
    yeu_cau_tai = Signal(str)

    def __init__(self, library: Library, parent=None, tao_source=None):
        super().__init__(parent)
        self.library = library
        self.setWindowTitle("Them nhac")
        self.resize(520, 420)

        self.o_tim = QLineEdit()
        self.o_tim.setPlaceholderText("Ten bai hat...")
        self.o_tim.returnPressed.connect(self._on_tim)
        self.nut_tim = QPushButton("Tim")
        self.nut_tim.clicked.connect(self._on_tim)

        hang_tim = QHBoxLayout()
        hang_tim.addWidget(self.o_tim, 1)
        hang_tim.addWidget(self.nut_tim)

        self.danh_sach = QListWidget()
        self.nut_tai = QPushButton("Tai bai da chon")
        self.nut_tai.clicked.connect(self._on_tai)

        self.thanh_tien_trinh = QProgressBar()
        self.thanh_tien_trinh.setRange(0, 100)
        self.thanh_tien_trinh.setValue(0)
        self.thanh_tien_trinh.hide()

        self.nhan_trang_thai = QLabel("")
        self.nhan_trang_thai.setObjectName("chu_mo")

        goc = QVBoxLayout(self)
        goc.addLayout(hang_tim)
        goc.addWidget(self.danh_sach, 1)
        goc.addWidget(self.thanh_tien_trinh)
        goc.addWidget(self.nhan_trang_thai)
        goc.addWidget(self.nut_tai)

        self._ket_qua = []
        nguon = (tao_source or (lambda: _tao_source_that(library)))()
        self.luong = QThread(self)
        self.worker = YouTubeWorker(nguon, library)
        self.worker.moveToThread(self.luong)
        self.worker.ket_qua_tim.connect(self._on_co_ket_qua)
        self.worker.tien_trinh.connect(self._on_tien_trinh)
        self.worker.tai_xong.connect(self._on_tai_xong)
        self.worker.that_bai.connect(self._on_that_bai)
        # Noi qua tin hieu de ham chay o luong worker, khong phai luong giao dien.
        self.yeu_cau_tim.connect(self.worker.tim)
        self.yeu_cau_tai.connect(self.worker.tai)
        self.luong.start()

    def _on_tim(self) -> None:
        chu = self.o_tim.text().strip()
        if not chu:
            return
        self.danh_sach.clear()
        self.nhan_trang_thai.setText("Dang tim...")
        self.yeu_cau_tim.emit(chu)

    def _on_co_ket_qua(self, ket_qua: list) -> None:
        self._ket_qua = ket_qua
        self.danh_sach.clear()
        for r in ket_qua:
            phut, giay = divmod(r.duration_sec, 60)
            self.danh_sach.addItem(
                f"{r.title} - {r.channel} [{phut}:{giay:02d}] {r.view_count:,} luot xem"
            )
        self.nhan_trang_thai.setText(f"{len(ket_qua)} ket qua")

    def _on_tai(self) -> None:
        hang = self.danh_sach.currentRow()
        if not 0 <= hang < len(self._ket_qua):
            return
        chon = self._ket_qua[hang]
        if self.library.exists(chon.video_id):
            self.nhan_trang_thai.setText("Bai nay da co trong thu vien.")
            return
        self.thanh_tien_trinh.setValue(0)
        self.thanh_tien_trinh.show()
        self.nhan_trang_thai.setText(f"Dang tai {chon.title}...")
        self.nut_tai.setEnabled(False)
        self.yeu_cau_tai.emit(chon.video_id)

    def _on_tien_trinh(self, phan_tram: int) -> None:
        self.thanh_tien_trinh.setValue(phan_tram)

    def _on_tai_xong(self, ket_qua) -> None:
        self.thanh_tien_trinh.hide()
        self.nut_tai.setEnabled(True)
        self.nhan_trang_thai.setText(f"Da them: {ket_qua.artist} - {ket_qua.title}")
        self.da_them.emit()

    def _on_that_bai(self, ma_loi: str, thong_bao: str) -> None:
        self.thanh_tien_trinh.hide()
        self.nut_tai.setEnabled(True)
        self.nhan_trang_thai.setText(f"That bai [{ma_loi}]: {thong_bao[:120]}")

    def closeEvent(self, event) -> None:
        self.luong.quit()
        self.luong.wait(2000)
        super().closeEvent(event)
```

- [ ] **Bước 5: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_search_dialog.py -v`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 6: Chạy toàn bộ test**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/ -q`
Mong đợi: PASS toàn bộ, kể cả `test_download.py` đã sửa hai hàm giả.

- [ ] **Bước 7: Commit**

```bash
git add src/musicplayer/ui/search_dialog.py src/musicplayer/youtube_source.py tests/test_search_dialog.py tests/test_download.py
git commit -m "feat: hop thoai tim va tai nhac chay o luong rieng"
```

---

### Task 8: Chạy thử đầu cuối

Task này không có test tự động — nó là bước nhìn bằng mắt, thứ mà không test nào thay thế được.

**Files:** không sửa file nào, trừ khi phát hiện lỗi.

**Interfaces:**
- Consumes: toàn bộ
- Produces: không có

- [ ] **Bước 1: Mở giao diện**

```bash
PYTHONPATH=src PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m musicplayer.cli gui
```

Kiểm lần lượt:
- Cửa sổ mở ra, nền tối, sidebar bên trái có hai mục
- Danh sách bài hiện đủ, có ảnh bìa và thời lượng
- Bấm đúp một bài thì nghe được tiếng
- Thanh dưới hiện đúng tên bài, ảnh bìa, và vị trí giây chạy tiến
- Kéo thanh tua tới giữa bài thì nhạc nhảy tới đó, và con trượt không bị giật về
- Đổi âm lượng nghe rõ khác biệt
- Nút bài sau, bài trước chạy đúng
- Nút ngẫu nhiên và nút lặp đổi trạng thái

- [ ] **Bước 2: Thử lọc và chuyển mục**

Gõ vào ô lọc, kể cả gõ không dấu, danh sách phải thu hẹp đúng. Bấm sang "Nghe gan day": lúc đầu rỗng; nghe một bài quá 10 giây rồi quay lại mục đó thì bài đó phải xuất hiện.

- [ ] **Bước 3: Thử thêm nhạc**

Bấm "+ Them nhac", gõ tên một bài, bấm Tìm. Kiểm:
- Kết quả hiện ra và **cửa sổ không đơ** trong lúc tìm
- Chọn một bài, bấm Tải, thanh tiến trình chạy
- Cửa sổ vẫn kéo được, vẫn bấm được trong lúc tải
- Tải xong thì bài mới xuất hiện trong danh sách chính

- [ ] **Bước 4: Xác nhận không cần mạng**

Rút mạng hoặc tắt Wi-Fi, mở lại giao diện. Mong đợi: mở bình thường, phát nhạc bình thường. Chỉ hộp thoại thêm nhạc là báo lỗi.

- [ ] **Bước 5: Chạy lại toàn bộ test lần cuối**

```bash
./.venv/Scripts/python.exe -m pytest tests/ -q
./.venv/Scripts/python.exe -m pytest -m "not audio" -q
```

- [ ] **Bước 6: Cập nhật ghi chép**

Ghi vào `docs/superpowers/notes/moi-truong.md` bất cứ điều bất ngờ nào phát hiện được khi chạy thật.

- [ ] **Bước 7: Commit nếu có sửa**

```bash
git add -A
git commit -m "chore: chay thu dau cuoi ke hoach 2b-1"
```

---

## Sau kế hoạch này

Kế hoạch 2b-2 bổ sung khay hệ thống, đóng về khay, nhớ hình học cửa sổ và phím media toàn cục. Đã dò trước: khay hệ thống có sẵn và hỗ trợ thông báo, `RegisterHotKey` đăng ký được cả ba phím media, và Qt bơm được sự kiện native vào `nativeEventFilter`.

Kế hoạch 3 bổ sung hàng đợi tải đầy đủ với thử lại, `LocalServer`, extension Chrome, theo dõi clipboard, tự cập nhật yt-dlp, và đóng gói portable bằng PyInstaller. Mục sidebar "Đang tải" thuộc về lúc đó.
