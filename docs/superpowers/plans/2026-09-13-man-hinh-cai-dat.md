# Kế hoạch 4b: Màn hình Cài đặt

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Sau bản này không còn lúc nào phải mở `config.json` bằng tay nữa.

**Architecture:** Việc chuyển file tách ra một module thuần không dính Qt nên test được kín — đó là phần duy nhất có thể mất dữ liệu. Trang Cài đặt là một trang trong `QStackedWidget` sẵn có, cùng lối với trang Tìm nhạc ở 4a. `library.paths` là nguồn duy nhất giữ `music_dir` lúc chạy; gán một `AppPaths` mới vào đó là cả app đổi theo.

**Tech Stack:** Python 3.14, PySide6 6.11, pytest + pytest-qt.

**Spec:** `docs/superpowers/specs/2026-09-13-man-hinh-cai-dat-design.md`

## Global Constraints

- Chạy Python bằng `./.venv/Scripts/python.exe`. `python` KHÔNG có trên PATH.
- Shell là PowerShell: nối lệnh bằng `;`, không phải `&&`.
- Tên hàm, biến, comment viết tiếng Việt không dấu. Chuỗi hiện ra cho người dùng viết tiếng Việt CÓ dấu.
- Mọi mã màu phải đến từ `MAU` trong `theme.py`. Có test canh: `test_qss_khong_hardcode_mau_la`.
- Chuỗi QSS trong `style.py` là template `.format()`: **dấu ngoặc nhọn trong comment cũng thành chỗ trống** và làm `sinh_qss()` ném `KeyError`. Đã vấp một lần ở 4a.
- QSS **đè lên** `setFont` và áp `background-color` lên cả `QLabel`. Đã vấp hai lần ở 4a.
- `paths.py` KHÔNG được import `config.py` — `config.py` đã import `paths.py`.
- Ghi config phải đọc lại từ đĩa rồi mới ghi. Ghi đè bằng dict đang giữ trong bộ nhớ đã từng xoá sạch `server_token`.
- Bộ test chạy dưới `QT_QPA_PLATFORM=offscreen` (nhiều module đặt nó lúc import, mà pytest import mọi module lúc thu thập). `QFontDatabase` ở đó trả về 0 họ chữ.
- Import nạp muộn trong thân hàm là điểm mù: có `tests/test_import_hop_le.py` quét `ast` mọi import trong `src/`.

---

## Cấu trúc file

| File | Trách nhiệm |
|---|---|
| `src/musicplayer/chuyen_thu_muc.py` (mới) | Chép–kiểm–xoá một thư mục. Thuần, không Qt. |
| `src/musicplayer/config.py` (sửa) | Thêm khoá `music_dir`, thêm `ghi_khoa()` đọc-sửa-ghi |
| `src/musicplayer/paths.py` (sửa) | `ap_dung_music_dir()` |
| `src/musicplayer/cli.py` (sửa) | Áp dụng `music_dir` từ config lúc khởi động |
| `src/musicplayer/ui/settings_page.py` (mới) | Trang Cài đặt, bốn nhóm |
| `src/musicplayer/ui/sidebar.py` (sửa) | Thêm mục Cài đặt ở cuối |
| `src/musicplayer/ui/main_window.py` (sửa) | Nối trang Cài đặt |
| `src/musicplayer/ui/style.py` (sửa) | Kiểu cho tiêu đề nhóm và công tắc |

---

### Task 1: `music_dir` đổi được

**Files:**
- Modify: `src/musicplayer/config.py`
- Modify: `src/musicplayer/paths.py`
- Modify: `src/musicplayer/cli.py`
- Test: `tests/test_paths.py`

**Interfaces:**
- Consumes: `musicplayer.paths.AppPaths`
- Produces: `ap_dung_music_dir(paths: AppPaths, duong: str) -> AppPaths` trong `musicplayer.paths`; khoá `"music_dir": ""` trong `config.DEFAULTS`

- [ ] **Bước 1: Viết test thất bại**

Thêm vào `tests/test_paths.py`:

```python
from musicplayer.paths import ap_dung_music_dir, resolve_paths


def test_chuoi_rong_thi_giu_nguyen(tmp_path):
    (tmp_path / "data").mkdir()
    goc = resolve_paths(tmp_path)
    assert ap_dung_music_dir(goc, "") == goc


def test_duong_dan_that_thi_doi_music_dir(tmp_path):
    (tmp_path / "data").mkdir()
    moi = tmp_path / "nhac-cho-khac"
    moi.mkdir()
    goc = resolve_paths(tmp_path)
    ra = ap_dung_music_dir(goc, str(moi))
    assert ra.music_dir == moi
    assert ra.data_dir == goc.data_dir


def test_duong_dan_khong_ton_tai_thi_van_dung(tmp_path):
    """Nguoi dung chon thu muc roi xoa no ben ngoai app. Tao lai chu khong
    im lang quay ve mac dinh - quay ve mac dinh thi thu vien trong nhu mat."""
    (tmp_path / "data").mkdir()
    moi = tmp_path / "chua-co"
    ra = ap_dung_music_dir(resolve_paths(tmp_path), str(moi))
    assert ra.music_dir == moi
    assert moi.exists()


def test_duong_dan_rac_thi_giu_nguyen(tmp_path):
    """Mot dong config hong khong bao gio duoc lam app khong mo duoc."""
    (tmp_path / "data").mkdir()
    goc = resolve_paths(tmp_path)
    assert ap_dung_music_dir(goc, "\x00khong-hop-le") == goc


def test_music_dir_co_trong_defaults():
    from musicplayer.config import DEFAULTS

    assert DEFAULTS["music_dir"] == ""
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_paths.py -q`
Mong đợi: FAIL với `ImportError: cannot import name 'ap_dung_music_dir'`.

- [ ] **Bước 3: Viết `ap_dung_music_dir`**

Thêm vào `src/musicplayer/paths.py`, ngay sau `resolve_paths`:

```python
def ap_dung_music_dir(paths: AppPaths, duong: str) -> AppPaths:
    """Cho config de len music_dir mac dinh.

    Khong import config.py o day: config.py da import file nay, them chieu
    nguoc lai la vong import. Nguoi goi tu doc config roi truyen chuoi vao.

    Chuoi rong nghia la dung mac dinh. Duong dan rac thi giu nguyen - mot
    dong config hong khong bao gio duoc lam app khong mo duoc.
    """
    if not duong:
        return paths
    try:
        moi = Path(duong)
        moi.mkdir(parents=True, exist_ok=True)
    except (OSError, ValueError):
        return paths
    return AppPaths(data_dir=paths.data_dir, music_dir=moi)
```

- [ ] **Bước 4: Thêm khoá vào DEFAULTS**

Trong `src/musicplayer/config.py`, thêm vào `DEFAULTS` ngay trên `"global_media_keys"`:

```python
    # Rong nghia la dung mac dinh: <goc>/music khi portable, %APPDATA%/Mousike/
    # music khi cai dat. Doi duoc o man hinh Cai dat.
    "music_dir": "",
```

- [ ] **Bước 5: Áp dụng lúc khởi động**

Trong `src/musicplayer/cli.py`, hàm `main`, đổi ba dòng:

```python
    args = parser.parse_args(argv)
    paths = resolve_paths(thu_muc_app())
    config = load_config(paths)
    library = Library(paths)
```

thành:

```python
    args = parser.parse_args(argv)
    paths = resolve_paths(thu_muc_app())
    config = load_config(paths)
    # Phai ap dung TRUOC khi dung Library: library.paths la nguon duy nhat giu
    # music_dir luc chay, moi cho khac deu doc lai tu do.
    paths = ap_dung_music_dir(paths, config.get("music_dir", ""))
    library = Library(paths)
```

Sửa import: `from musicplayer.paths import ap_dung_music_dir, duong_deno, duong_ffmpeg, resolve_paths, thu_muc_app`.

- [ ] **Bước 6: Chạy toàn bộ test**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/ -q`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 7: Commit**

```bash
git add src/musicplayer/paths.py src/musicplayer/config.py src/musicplayer/cli.py tests/test_paths.py
git commit -m "feat: cho config de len music_dir"
```

---

### Task 2: Chuyển thư mục

**Files:**
- Create: `src/musicplayer/chuyen_thu_muc.py`
- Test: `tests/test_chuyen_thu_muc.py`

**Interfaces:**
- Consumes: không có
- Produces: `KetQuaChuyen` (dataclass: `ok: bool`, `so_file: int = 0`, `tong_byte: int = 0`, `ly_do: str = ""`), `kiem_truoc(nguon: Path, dich: Path) -> str`, `chuyen(nguon: Path, dich: Path, bao_tien_trinh=None) -> KetQuaChuyen` trong `musicplayer.chuyen_thu_muc`

- [ ] **Bước 1: Viết test thất bại**

Tạo `tests/test_chuyen_thu_muc.py`:

```python
import shutil
from pathlib import Path

import pytest

from musicplayer.chuyen_thu_muc import chuyen, kiem_truoc


def dung_thu_vien(goc: Path, so_bai: int = 3) -> Path:
    goc.mkdir(parents=True, exist_ok=True)
    for i in range(so_bai):
        thu_muc = goc / f"Nghe si {i}"
        thu_muc.mkdir()
        (thu_muc / f"bai {i}.m4a").write_bytes(b"x" * (100 + i))
    return goc


def test_dich_trung_nguon_thi_tu_choi(tmp_path):
    nguon = dung_thu_vien(tmp_path / "nhac")
    assert kiem_truoc(nguon, nguon) != ""


def test_dich_nam_trong_nguon_thi_tu_choi(tmp_path):
    """Chuyen thu muc vao chinh no la chep vo han."""
    nguon = dung_thu_vien(tmp_path / "nhac")
    assert kiem_truoc(nguon, nguon / "ben trong") != ""


def test_dich_da_co_file_thi_tu_choi(tmp_path):
    """Tron hai thu vien vao nhau thi khong go ra duoc."""
    nguon = dung_thu_vien(tmp_path / "nhac")
    dich = tmp_path / "cho moi"
    dich.mkdir()
    (dich / "da co san.m4a").write_bytes(b"y")
    assert kiem_truoc(nguon, dich) != ""


def test_dich_rong_thi_cho_di_tiep(tmp_path):
    nguon = dung_thu_vien(tmp_path / "nhac")
    dich = tmp_path / "cho moi"
    dich.mkdir()
    assert kiem_truoc(nguon, dich) == ""


def test_dich_chua_ton_tai_thi_cho_di_tiep(tmp_path):
    nguon = dung_thu_vien(tmp_path / "nhac")
    assert kiem_truoc(nguon, tmp_path / "chua co") == ""


def test_nguon_khong_ton_tai_thi_tu_choi(tmp_path):
    assert kiem_truoc(tmp_path / "khong co", tmp_path / "dich") != ""


def test_khong_du_dung_luong_thi_tu_choi_truoc_khi_chep(tmp_path, monkeypatch):
    import musicplayer.chuyen_thu_muc as ctm

    nguon = dung_thu_vien(tmp_path / "nhac")
    dich = tmp_path / "cho moi"

    class ODiaDay:
        total = 1000
        used = 999
        free = 1

    monkeypatch.setattr(ctm.shutil, "disk_usage", lambda _p: ODiaDay())
    assert "dung lượng" in kiem_truoc(nguon, dich).lower()
    assert not dich.exists()


def test_chuyen_xong_thi_dich_du_file_va_nguon_bien_mat(tmp_path):
    nguon = dung_thu_vien(tmp_path / "nhac", so_bai=3)
    dich = tmp_path / "cho moi"

    ra = chuyen(nguon, dich)

    assert ra.ok is True
    assert ra.so_file == 3
    assert ra.tong_byte == 100 + 101 + 102
    assert not nguon.exists()
    assert (dich / "Nghe si 1" / "bai 1.m4a").read_bytes() == b"x" * 101


def test_chuyen_bao_tien_trinh(tmp_path):
    nguon = dung_thu_vien(tmp_path / "nhac", so_bai=4)
    moc = []
    chuyen(nguon, tmp_path / "cho moi", bao_tien_trinh=lambda a, b: moc.append((a, b)))
    assert moc[-1] == (4, 4)
    assert [a for a, _ in moc] == [1, 2, 3, 4]


def test_hong_giua_chung_thi_nguon_con_nguyen_va_dich_sach(tmp_path, monkeypatch):
    """Day la luc duy nhat co the mat nhac. Nguon phai con nguyen ven."""
    import musicplayer.chuyen_thu_muc as ctm

    nguon = dung_thu_vien(tmp_path / "nhac", so_bai=3)
    dich = tmp_path / "cho moi"

    that = ctm.shutil.copy2
    dem = {"n": 0}

    def chep_hong(a, b):
        dem["n"] += 1
        if dem["n"] == 2:
            raise OSError("o dia rut ra giua chung")
        return that(a, b)

    monkeypatch.setattr(ctm.shutil, "copy2", chep_hong)

    ra = chuyen(nguon, dich)

    assert ra.ok is False
    assert ra.ly_do != ""
    assert nguon.exists()
    assert len(list(nguon.rglob("*.m4a"))) == 3
    assert not dich.exists()
    assert list(tmp_path.glob("*.dangchuyen")) == []


def test_so_file_lech_thi_khong_xoa_nguon(tmp_path, monkeypatch):
    """Chep khong nem loi nhung thieu file - phai bat duoc bang phep dem."""
    import musicplayer.chuyen_thu_muc as ctm

    nguon = dung_thu_vien(tmp_path / "nhac", so_bai=3)
    dich = tmp_path / "cho moi"

    that = ctm.shutil.copy2
    dem = {"n": 0}

    def chep_thieu(a, b):
        dem["n"] += 1
        if dem["n"] == 2:
            return b  # lam nhu da chep ma khong chep gi
        return that(a, b)

    monkeypatch.setattr(ctm.shutil, "copy2", chep_thieu)

    ra = chuyen(nguon, dich)

    assert ra.ok is False
    assert nguon.exists()
    assert not dich.exists()


def test_thu_muc_rong_cung_chuyen_duoc(tmp_path):
    nguon = tmp_path / "nhac"
    nguon.mkdir()
    ra = chuyen(nguon, tmp_path / "cho moi")
    assert ra.ok is True
    assert ra.so_file == 0
    assert (tmp_path / "cho moi").exists()
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_chuyen_thu_muc.py -q`
Mong đợi: FAIL với `ModuleNotFoundError: No module named 'musicplayer.chuyen_thu_muc'`.

- [ ] **Bước 3: Viết module**

Tạo `src/musicplayer/chuyen_thu_muc.py`:

```python
"""Chep - kiem - xoa mot thu muc.

Day la phan duy nhat trong ca du an co the lam mat nhac cua nguoi dung, nen
no tach han ra khoi Qt de test duoc kin.

Khong dung shutil.move: move giua hai o dia la chep roi xoa, va no xoa tung
file NGAY sau khi chep file do. Dut giua chung thi thu vien nam rai hai noi
va khong biet cai nao du. O day chep het, dem lai, khop moi xoa.
"""

import logging
import shutil
from dataclasses import dataclass
from pathlib import Path

log = logging.getLogger("musicplayer.chuyen")

DUOI_TAM = ".dangchuyen"


@dataclass
class KetQuaChuyen:
    ok: bool
    so_file: int = 0
    tong_byte: int = 0
    ly_do: str = ""


def _dem(thu_muc: Path) -> tuple[int, int]:
    so, tong = 0, 0
    for tep in thu_muc.rglob("*"):
        if tep.is_file():
            so += 1
            tong += tep.stat().st_size
    return so, tong


def kiem_truoc(nguon: Path, dich: Path) -> str:
    """Tra ly do tu choi, hoac chuoi rong neu di tiep duoc.

    Kiem het o day, TRUOC khi dong vao file nao. Phat hien van de giua chung
    thi da co file nam hai noi roi.
    """
    nguon, dich = Path(nguon), Path(dich)
    if not nguon.is_dir():
        return f"Thư mục nguồn không tồn tại: {nguon}"

    try:
        cung_cho = nguon.resolve() == dich.resolve()
        ben_trong = nguon.resolve() in dich.resolve().parents
    except OSError:
        return "Đường dẫn không hợp lệ."
    if cung_cho:
        return "Thư mục mới trùng với thư mục hiện tại."
    if ben_trong:
        return "Không thể chuyển một thư mục vào bên trong chính nó."

    if dich.exists() and any(dich.iterdir()):
        return f"Thư mục đích đã có sẵn nội dung: {dich}"

    so, tong = _dem(nguon)
    o_dia = dich.parent if not dich.exists() else dich
    while not o_dia.exists() and o_dia.parent != o_dia:
        o_dia = o_dia.parent
    try:
        con_trong = shutil.disk_usage(o_dia).free
    except OSError:
        return "Không đọc được dung lượng trống của ổ đĩa."
    if con_trong < tong:
        return (
            f"Không đủ dung lượng: cần {tong / 1024 / 1024:.0f} MB, "
            f"còn trống {con_trong / 1024 / 1024:.0f} MB."
        )
    return ""


def chuyen(nguon: Path, dich: Path, bao_tien_trinh=None) -> KetQuaChuyen:
    """Chep sang thu muc tam, dem, khop thi doi ten va xoa nguon.

    Dung thu muc tam chu khong chep thang vao dich: dut giua chung ma da chep
    thang thi dich con lai mot dong file do, va lan sau luat "dich da co file"
    se chan chinh nguoi dung thu lai.
    """
    nguon, dich = Path(nguon), Path(dich)
    ly_do = kiem_truoc(nguon, dich)
    if ly_do:
        return KetQuaChuyen(ok=False, ly_do=ly_do)

    can_so, can_byte = _dem(nguon)
    tam = dich.parent / (dich.name + DUOI_TAM)
    shutil.rmtree(tam, ignore_errors=True)

    try:
        tam.mkdir(parents=True)
        da = 0
        for tep in sorted(nguon.rglob("*")):
            trong = tep.relative_to(nguon)
            if tep.is_dir():
                (tam / trong).mkdir(parents=True, exist_ok=True)
                continue
            (tam / trong).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(tep, tam / trong)
            da += 1
            if bao_tien_trinh is not None:
                bao_tien_trinh(da, can_so)

        co_so, co_byte = _dem(tam)
        if (co_so, co_byte) != (can_so, can_byte):
            raise OSError(
                f"chép thiếu: có {co_so} file / {co_byte} byte, "
                f"cần {can_so} / {can_byte}"
            )

        tam.rename(dich)
        shutil.rmtree(nguon)
    except OSError as exc:
        shutil.rmtree(tam, ignore_errors=True)
        shutil.rmtree(dich, ignore_errors=True) if not nguon.exists() else None
        log.warning("Chuyen thu muc that bai: %s", exc)
        return KetQuaChuyen(ok=False, ly_do=f"Chuyển thất bại: {exc}")

    log.info("Da chuyen %s file (%s byte) tu %s sang %s", can_so, can_byte, nguon, dich)
    return KetQuaChuyen(ok=True, so_file=can_so, tong_byte=can_byte)
```

Lưu ý dòng `shutil.rmtree(dich, ...) if not nguon.exists() else None` là sai lối viết. Thay bằng:

```python
    except OSError as exc:
        shutil.rmtree(tam, ignore_errors=True)
        # Chi don dich khi nguon con nguyen - neu nguon da bi xoa thi dich la
        # ban duy nhat con lai, xoa no la mat sach.
        if nguon.exists():
            shutil.rmtree(dich, ignore_errors=True)
        log.warning("Chuyen thu muc that bai: %s", exc)
        return KetQuaChuyen(ok=False, ly_do=f"Chuyển thất bại: {exc}")
```

- [ ] **Bước 4: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_chuyen_thu_muc.py -q`
Mong đợi: PASS toàn bộ (12 test).

- [ ] **Bước 5: Commit**

```bash
git add src/musicplayer/chuyen_thu_muc.py tests/test_chuyen_thu_muc.py
git commit -m "feat: chuyen thu muc nhac, chep xong dem du moi xoa nguon"
```

---

### Task 3: Ghi config một khoá

**Files:**
- Modify: `src/musicplayer/config.py`
- Test: `tests/test_token.py`

**Interfaces:**
- Consumes: `musicplayer.config.load_config`, `save_config`
- Produces: `ghi_khoa(paths: AppPaths, khoa: str, gia_tri) -> dict` trong `musicplayer.config`

- [ ] **Bước 1: Viết test thất bại**

Thêm vào `tests/test_token.py`:

```python
def test_ghi_mot_khoa_khong_dung_khoa_khac(tmp_path):
    """Da xay ra that mot lan o main_window.closeEvent va xoa sach
    server_token. Trang Cai dat ghi config nhieu hon moi cho khac trong app."""
    from musicplayer.config import ghi_khoa, lay_token, load_config
    from musicplayer.paths import resolve_paths

    (tmp_path / "data").mkdir()
    paths = resolve_paths(tmp_path)
    token = lay_token(paths)

    ghi_khoa(paths, "global_media_keys", False)

    tren_dia = load_config(paths)
    assert tren_dia["global_media_keys"] is False
    assert tren_dia["server_token"] == token


def test_ghi_khoa_tra_ve_config_moi_nhat(tmp_path):
    from musicplayer.config import ghi_khoa
    from musicplayer.paths import resolve_paths

    (tmp_path / "data").mkdir()
    paths = resolve_paths(tmp_path)
    ra = ghi_khoa(paths, "music_dir", "D:/nhac")
    assert ra["music_dir"] == "D:/nhac"


def test_ghi_hai_khoa_lien_tiep_deu_con(tmp_path):
    from musicplayer.config import ghi_khoa, load_config
    from musicplayer.paths import resolve_paths

    (tmp_path / "data").mkdir()
    paths = resolve_paths(tmp_path)
    ghi_khoa(paths, "local_server_enabled", False)
    ghi_khoa(paths, "clipboard_watch_enabled", False)

    tren_dia = load_config(paths)
    assert tren_dia["local_server_enabled"] is False
    assert tren_dia["clipboard_watch_enabled"] is False
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_token.py -q`
Mong đợi: FAIL với `ImportError: cannot import name 'ghi_khoa'`.

- [ ] **Bước 3: Viết `ghi_khoa`**

Thêm vào cuối `src/musicplayer/config.py`:

```python
def ghi_khoa(paths: AppPaths, khoa: str, gia_tri) -> dict:
    """Doc lai config tu dia, sua mot khoa, ghi xuong. Tra ve config moi.

    KHONG ghi de bang mot dict dang giu trong bo nho. Dict do nap tu luc nao
    khong biet, va tu do toi gio da co nguoi khac ghi vao config - lay_token
    sinh server_token la mot. Ghi de bang ban cu la xoa sach token, va loi lo
    ra tan lan mo app sau voi thong bao "Token sai" chang chi vao dau ca.
    """
    config = load_config(paths)
    config[khoa] = gia_tri
    save_config(paths, config)
    return config
```

- [ ] **Bước 4: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_token.py -q`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 5: Commit**

```bash
git add src/musicplayer/config.py tests/test_token.py
git commit -m "feat: ghi_khoa doc lai tu dia roi moi ghi"
```

---

### Task 4: Trang Cài đặt

**Files:**
- Create: `src/musicplayer/ui/settings_page.py`
- Modify: `src/musicplayer/ui/style.py`
- Test: `tests/test_settings_page.py`

**Interfaces:**
- Consumes: `musicplayer.config.ghi_khoa`, `lay_token`, `load_config`; `musicplayer.library.Library`
- Produces: `SettingsPage(library, paths, parent=None)` với tín hiệu `can_mo_lai_app = Signal(str)` và `da_doi_thu_muc = Signal()`; thuộc tính công khai `cong_tac_media`, `cong_tac_server`, `cong_tac_clipboard`, `o_khoa_api`, `nhan_thu_muc`, `nut_doi_thu_muc`, `nhan_dung_luong`, `nut_don`, `nut_sao_token`

- [ ] **Bước 1: Viết test thất bại**

Tạo `tests/test_settings_page.py`:

```python
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

from musicplayer.config import load_config  # noqa: E402
from musicplayer.library import Library  # noqa: E402
from musicplayer.paths import resolve_paths  # noqa: E402
from musicplayer.ui.settings_page import SettingsPage  # noqa: E402


@pytest.fixture
def library(tmp_path):
    (tmp_path / "data").mkdir()
    return Library(resolve_paths(tmp_path))


@pytest.fixture
def trang(qtbot, library):
    t = SettingsPage(library)
    qtbot.addWidget(t)
    return t


def test_cong_tac_media_ghi_dung_khoa(trang, library):
    trang.cong_tac_media.setChecked(False)
    assert load_config(library.paths)["global_media_keys"] is False
    trang.cong_tac_media.setChecked(True)
    assert load_config(library.paths)["global_media_keys"] is True


def test_cong_tac_server_ghi_dung_khoa(trang, library):
    trang.cong_tac_server.setChecked(False)
    assert load_config(library.paths)["local_server_enabled"] is False


def test_cong_tac_clipboard_ghi_dung_khoa(trang, library):
    trang.cong_tac_clipboard.setChecked(False)
    assert load_config(library.paths)["clipboard_watch_enabled"] is False


def test_cong_tac_hien_dung_gia_tri_dang_luu(qtbot, library):
    from musicplayer.config import ghi_khoa

    ghi_khoa(library.paths, "clipboard_watch_enabled", False)
    t = SettingsPage(library)
    qtbot.addWidget(t)
    assert t.cong_tac_clipboard.isChecked() is False


def test_khoa_api_luu_khi_roi_o(trang, library):
    trang.o_khoa_api.setText("AIzaTest123")
    trang.o_khoa_api.editingFinished.emit()
    assert load_config(library.paths)["youtube_api_key"] == "AIzaTest123"


def test_khoa_api_che_ky_tu(trang):
    from PySide6.QtWidgets import QLineEdit

    assert trang.o_khoa_api.echoMode() == QLineEdit.EchoMode.Password
    trang.nut_hien_khoa.setChecked(True)
    assert trang.o_khoa_api.echoMode() == QLineEdit.EchoMode.Normal


def test_ghi_mot_cong_tac_khong_xoa_token(trang, library):
    """Trang nay ghi config nhieu hon moi cho khac trong app."""
    from musicplayer.config import lay_token

    token = lay_token(library.paths)
    trang.cong_tac_media.setChecked(False)
    assert load_config(library.paths)["server_token"] == token


def test_hien_so_bai_va_dung_luong(trang, library):
    thu_muc = library.paths.music_dir / "Nghe si"
    thu_muc.mkdir(parents=True, exist_ok=True)
    (thu_muc / "bai.m4a").write_bytes(b"x" * 2048)
    trang.nap_lai_dung_luong()
    assert "1" in trang.nhan_dung_luong.text()
    assert "KB" in trang.nhan_dung_luong.text()


def test_dung_luong_dem_ca_file_mo_coi(trang, library):
    """File mo coi cung chiem cho that, va do chinh la luc can bam Don."""
    (library.paths.music_dir / "la.m4a").write_bytes(b"y" * 4096)
    trang.nap_lai_dung_luong()
    assert "4" in trang.nhan_dung_luong.text()


def test_hien_duong_thu_muc_dang_dung(trang, library):
    assert str(library.paths.music_dir) in trang.nhan_thu_muc.text()
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_settings_page.py -q`
Mong đợi: FAIL với `ModuleNotFoundError: No module named 'musicplayer.ui.settings_page'`.

- [ ] **Bước 3: Thêm kiểu cho tiêu đề nhóm**

Trong `src/musicplayer/ui/style.py`, thêm ngay trên luật `QLabel#chu_mo`:

```python
QLabel#tieu_de_nhom {{
    color: {chu_mo};
    font-size: {nho}px;
    font-weight: 600;
}}

QLabel#duong_dan {{
    color: {chu_vua};
    font-size: {nho}px;
}}

QWidget#the_nhom {{
    background-color: {nen_phu};
    border: 1px solid {vien};
    border-radius: {bo_goc}px;
}}

QCheckBox {{
    color: {chu};
    spacing: {le_nho}px;
}}

QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border-radius: 4px;
    border: 1px solid {vien};
    background-color: {nen_noi};
}}

QCheckBox::indicator:checked {{
    background-color: {nhan};
    border: 1px solid {nhan};
}}
```

- [ ] **Bước 4: Viết `settings_page.py`**

Tạo `src/musicplayer/ui/settings_page.py`:

```python
"""Trang Cai dat.

Truoc ban nay ba cong tac chi sua duoc bang cach mo config.json bang tay -
kha bat tien cho mot app da dong goi portable.

Doi la luu ngay, khong co nut Luu. Mot nut Luu tao ra trang thai "da doi
nhung chua luu" ma nguoi dung phai nho. Ngoai le: khoa API luu khi roi o, vi
luu tung ky tu la vo nghia.
"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from musicplayer.config import ghi_khoa, lay_token, load_config
from musicplayer.library import Library
from musicplayer.ui.theme import SO_DO


def doc_duoc(so_byte: int) -> str:
    """Doi so byte thanh chuoi doc duoc. Khong dung thu vien ngoai cho mot ham."""
    for don_vi, nguong in (("GB", 1024**3), ("MB", 1024**2), ("KB", 1024)):
        if so_byte >= nguong:
            return f"{so_byte / nguong:.1f} {don_vi}"
    return f"{so_byte} B"


def dung_luong_thu_muc(thu_muc) -> tuple[int, int]:
    """Tra ve (so file, tong byte).

    Cong theo FILE THAT chu khong theo ban ghi database: file mo coi cung
    chiem cho that, va do chinh la luc nguoi dung can biet de bam Don.
    """
    so, tong = 0, 0
    if not thu_muc.is_dir():
        return 0, 0
    for tep in thu_muc.rglob("*"):
        if tep.is_file():
            so += 1
            tong += tep.stat().st_size
    return so, tong


class SettingsPage(QWidget):
    can_mo_lai_app = Signal(str)
    da_doi_thu_muc = Signal()

    def __init__(self, library: Library, parent=None):
        super().__init__(parent)
        self.library = library
        self._dang_nap = True

        goc = QVBoxLayout(self)
        goc.setContentsMargins(0, 0, 0, 0)
        goc.setSpacing(SO_DO["le"])

        cuon = QScrollArea()
        cuon.setWidgetResizable(True)
        cuon.setFrameShape(QScrollArea.Shape.NoFrame)
        ben_trong = QWidget()
        self._cot = QVBoxLayout(ben_trong)
        self._cot.setContentsMargins(0, 0, SO_DO["le"], 0)
        self._cot.setSpacing(SO_DO["le"])
        cuon.setWidget(ben_trong)
        goc.addWidget(cuon, 1)

        config = load_config(library.paths)
        self._nhom_thu_vien()
        self._nhom_tai_nhac(config)
        self._nhom_tich_hop(config)
        self._nhom_ban_phim(config)
        self._cot.addStretch(1)

        self.nap_lai_dung_luong()
        self._dang_nap = False

    # --- dung khoi ------------------------------------------------------

    def _the(self, tieu_de: str) -> QVBoxLayout:
        nhan = QLabel(tieu_de)
        nhan.setObjectName("tieu_de_nhom")
        self._cot.addWidget(nhan)

        the = QWidget()
        the.setObjectName("the_nhom")
        trong = QVBoxLayout(the)
        trong.setContentsMargins(
            SO_DO["le"], SO_DO["le"], SO_DO["le"], SO_DO["le"]
        )
        trong.setSpacing(SO_DO["le_nho"])
        self._cot.addWidget(the)
        return trong

    def _cong_tac(self, trong, nhan: str, khoa: str, bat: bool, ghi_chu: str = ""):
        o = QCheckBox(nhan)
        o.setChecked(bool(bat))
        o.setCursor(Qt.CursorShape.PointingHandCursor)
        o.toggled.connect(lambda v, k=khoa: self._ghi(k, bool(v)))
        trong.addWidget(o)
        if ghi_chu:
            n = QLabel(ghi_chu)
            n.setObjectName("chu_mo")
            n.setWordWrap(True)
            trong.addWidget(n)
        return o

    def _ghi(self, khoa: str, gia_tri) -> None:
        if self._dang_nap:
            return
        ghi_khoa(self.library.paths, khoa, gia_tri)

    # --- bon nhom -------------------------------------------------------

    def _nhom_thu_vien(self) -> None:
        trong = self._the("THƯ VIỆN")

        self.nhan_thu_muc = QLabel(str(self.library.paths.music_dir))
        self.nhan_thu_muc.setObjectName("duong_dan")
        self.nhan_thu_muc.setWordWrap(True)
        self.nut_doi_thu_muc = QPushButton("Đổi thư mục...")
        self.nut_doi_thu_muc.setCursor(Qt.CursorShape.PointingHandCursor)

        hang = QHBoxLayout()
        hang.setContentsMargins(0, 0, 0, 0)
        hang.addWidget(self.nhan_thu_muc, 1)
        hang.addWidget(self.nut_doi_thu_muc)
        trong.addLayout(hang)

        self.nhan_dung_luong = QLabel("")
        self.nhan_dung_luong.setObjectName("chu_mo")
        trong.addWidget(self.nhan_dung_luong)

        self.nut_don = QPushButton("Dọn thư viện")
        self.nut_don.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nhan_ket_qua_don = QLabel("")
        self.nhan_ket_qua_don.setObjectName("chu_mo")
        self.nhan_ket_qua_don.setWordWrap(True)
        self.nut_don.clicked.connect(self._on_don)

        hang_don = QHBoxLayout()
        hang_don.setContentsMargins(0, 0, 0, 0)
        hang_don.addWidget(self.nut_don)
        hang_don.addStretch(1)
        trong.addLayout(hang_don)
        trong.addWidget(self.nhan_ket_qua_don)

    def _nhom_tai_nhac(self, config: dict) -> None:
        trong = self._the("TẢI NHẠC")

        self.o_khoa_api = QLineEdit(config.get("youtube_api_key", ""))
        self.o_khoa_api.setEchoMode(QLineEdit.EchoMode.Password)
        self.o_khoa_api.setPlaceholderText("Khoá YouTube Data API v3")
        self.o_khoa_api.editingFinished.connect(self._on_luu_khoa)

        self.nut_hien_khoa = QPushButton("Hiện")
        self.nut_hien_khoa.setCheckable(True)
        self.nut_hien_khoa.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_hien_khoa.toggled.connect(self._on_hien_khoa)

        hang = QHBoxLayout()
        hang.setContentsMargins(0, 0, 0, 0)
        hang.addWidget(self.o_khoa_api, 1)
        hang.addWidget(self.nut_hien_khoa)
        trong.addLayout(hang)

        ghi_chu = QLabel("Lấy ở console.cloud.google.com, bật YouTube Data API v3.")
        ghi_chu.setObjectName("chu_mo")
        ghi_chu.setWordWrap(True)
        trong.addWidget(ghi_chu)

    def _nhom_tich_hop(self, config: dict) -> None:
        trong = self._the("TÍCH HỢP")

        self.cong_tac_server = self._cong_tac(
            trong,
            "Nhận bài từ tiện ích Chrome",
            "local_server_enabled",
            config.get("local_server_enabled", True),
            "Mở cổng 47823 chỉ trên máy này. Cần mở lại app sau khi đổi.",
        )

        self.nut_sao_token = QPushButton("Sao chép token cho tiện ích")
        self.nut_sao_token.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_sao_token.clicked.connect(self._on_sao_token)
        self.nhan_token = QLabel("")
        self.nhan_token.setObjectName("chu_mo")

        hang = QHBoxLayout()
        hang.setContentsMargins(0, 0, 0, 0)
        hang.addWidget(self.nut_sao_token)
        hang.addWidget(self.nhan_token, 1)
        trong.addLayout(hang)

        self.cong_tac_clipboard = self._cong_tac(
            trong,
            "Hỏi khi copy link YouTube",
            "clipboard_watch_enabled",
            config.get("clipboard_watch_enabled", True),
        )

    def _nhom_ban_phim(self, config: dict) -> None:
        trong = self._the("BÀN PHÍM")
        self.cong_tac_media = self._cong_tac(
            trong,
            "Dùng phím media toàn máy",
            "global_media_keys",
            config.get("global_media_keys", True),
            "Bật thì phím Play/Pause trên bàn phím thuộc về Mousike và các app "
            "khác không nhận được nữa. Cần mở lại app sau khi đổi.",
        )

    # --- hanh dong ------------------------------------------------------

    def _on_luu_khoa(self) -> None:
        self._ghi("youtube_api_key", self.o_khoa_api.text().strip())

    def _on_hien_khoa(self, hien: bool) -> None:
        self.o_khoa_api.setEchoMode(
            QLineEdit.EchoMode.Normal if hien else QLineEdit.EchoMode.Password
        )
        self.nut_hien_khoa.setText("Ẩn" if hien else "Hiện")

    def _on_sao_token(self) -> None:
        from PySide6.QtWidgets import QApplication

        token = lay_token(self.library.paths)
        app = QApplication.instance()
        if app is not None:
            app.clipboard().setText(token)
        self.nhan_token.setText("Đã sao chép. Dán vào trang tuỳ chọn của tiện ích.")

    def _on_don(self) -> None:
        ket_qua = self.library.cleanup_orphans()
        phan = []
        if ket_qua.ban_ghi_da_xoa:
            phan.append(f"xoá {len(ket_qua.ban_ghi_da_xoa)} bản ghi mất file")
        if ket_qua.file_mo_coi:
            so = self.library.nhap_lai_file_mo_coi(ket_qua.file_mo_coi)
            phan.append(f"nhập lại {so} file lạ")
        self.nhan_ket_qua_don.setText(
            "Đã " + ", ".join(phan) + "." if phan else "Không có gì để dọn."
        )
        self.nap_lai_dung_luong()

    def nap_lai_dung_luong(self) -> None:
        so, tong = dung_luong_thu_muc(self.library.paths.music_dir)
        self.nhan_dung_luong.setText(f"{so} file · {doc_duoc(tong)}")
        self.nhan_thu_muc.setText(str(self.library.paths.music_dir))
```

- [ ] **Bước 5: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_settings_page.py -q`
Mong đợi: PASS toàn bộ (11 test).

- [ ] **Bước 6: Chạy toàn bộ test**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/ -q`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 7: Commit**

```bash
git add src/musicplayer/ui/settings_page.py src/musicplayer/ui/style.py tests/test_settings_page.py
git commit -m "feat: trang Cai dat, bon nhom, doi la luu ngay"
```

---

### Task 5: Nối đổi thư mục

**Files:**
- Modify: `src/musicplayer/ui/settings_page.py`
- Test: `tests/test_settings_page.py`

**Interfaces:**
- Consumes: `musicplayer.chuyen_thu_muc.chuyen`, `kiem_truoc`; `musicplayer.paths.ap_dung_music_dir`
- Produces: `SettingsPage.ly_do_khong_doi_duoc() -> str`, `SettingsPage.doi_thu_muc(duong: str) -> str`, `SettingsPage.dat_nguon_chan(dang_phat, dang_tai)`

`ly_do_khong_doi_duoc()` trả chuỗi rỗng nếu đổi được. `doi_thu_muc()` trả chuỗi rỗng nếu thành công, ngược lại là lý do.

- [ ] **Bước 1: Viết test thất bại**

Thêm vào `tests/test_settings_page.py`:

```python
def test_dang_phat_thi_khong_cho_doi(trang):
    """Windows khoa file dang mo: chep thi duoc nhung xoa nguon se hong, de
    lai thu vien nam rai hai noi."""
    trang.dat_nguon_chan(dang_phat=lambda: True, dang_tai=lambda: False)
    assert "phát" in trang.ly_do_khong_doi_duoc().lower()


def test_dang_tai_thi_khong_cho_doi(trang):
    """Worker da nhan music_dir cu, bai tai xong se roi vao thu muc cu."""
    trang.dat_nguon_chan(dang_phat=lambda: False, dang_tai=lambda: True)
    assert "tải" in trang.ly_do_khong_doi_duoc().lower()


def test_ranh_thi_cho_doi(trang):
    trang.dat_nguon_chan(dang_phat=lambda: False, dang_tai=lambda: False)
    assert trang.ly_do_khong_doi_duoc() == ""


def test_mac_dinh_khong_chan(trang):
    """Chua noi nguon chan thi khong duoc tu chan - test va CLI khong co
    playback lan download manager."""
    assert trang.ly_do_khong_doi_duoc() == ""


def test_doi_thu_muc_chuyen_file_va_cap_nhat_paths(trang, library, tmp_path):
    cu = library.paths.music_dir
    (cu / "Nghe si").mkdir(parents=True, exist_ok=True)
    (cu / "Nghe si" / "bai.m4a").write_bytes(b"x" * 64)
    moi = tmp_path / "nhac moi"

    assert trang.doi_thu_muc(str(moi)) == ""

    assert library.paths.music_dir == moi
    assert (moi / "Nghe si" / "bai.m4a").read_bytes() == b"x" * 64
    assert not cu.exists()


def test_doi_thu_muc_ghi_vao_config(trang, library, tmp_path):
    moi = tmp_path / "nhac moi"
    trang.doi_thu_muc(str(moi))
    assert load_config(library.paths)["music_dir"] == str(moi)


def test_doi_thu_muc_cap_nhat_nhan_tren_man_hinh(trang, library, tmp_path):
    moi = tmp_path / "nhac moi"
    trang.doi_thu_muc(str(moi))
    assert str(moi) in trang.nhan_thu_muc.text()


def test_doi_thu_muc_phat_tin_hieu(trang, tmp_path, qtbot):
    with qtbot.waitSignal(trang.da_doi_thu_muc, timeout=1000):
        trang.doi_thu_muc(str(tmp_path / "nhac moi"))


def test_doi_that_bai_thi_khong_dung_toi_paths(trang, library, tmp_path):
    """Chuyen hong thi paths phai y nguyen - khong thi app tro vao thu muc
    khong co gi va thu vien trong nhu mat sach."""
    cu = library.paths.music_dir
    dich = tmp_path / "co san"
    dich.mkdir()
    (dich / "cua ai do.m4a").write_bytes(b"z")

    ly_do = trang.doi_thu_muc(str(dich))

    assert ly_do != ""
    assert library.paths.music_dir == cu


def test_dang_phat_thi_doi_thu_muc_tra_ly_do_chu_khong_chuyen(trang, library, tmp_path):
    cu = library.paths.music_dir
    trang.dat_nguon_chan(dang_phat=lambda: True, dang_tai=lambda: False)
    ly_do = trang.doi_thu_muc(str(tmp_path / "nhac moi"))
    assert ly_do != ""
    assert library.paths.music_dir == cu
    assert not (tmp_path / "nhac moi").exists()
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_settings_page.py -q`
Mong đợi: FAIL với `AttributeError: 'SettingsPage' object has no attribute 'dat_nguon_chan'`.

- [ ] **Bước 3: Viết phần đổi thư mục**

Thêm vào `SettingsPage.__init__`, ngay sau `self._dang_nap = True`:

```python
        # Hai ham hoi trang thai, cua so chinh noi vao. Mac dinh la khong chan:
        # test va CLI khong co playback lan download manager.
        self._dang_phat = lambda: False
        self._dang_tai = lambda: False
```

Nối nút, trong `_nhom_thu_vien` sau khi tạo `self.nut_doi_thu_muc`:

```python
        self.nut_doi_thu_muc.clicked.connect(self._on_bam_doi_thu_muc)
```

Thêm các phương thức:

```python
    def dat_nguon_chan(self, dang_phat, dang_tai) -> None:
        self._dang_phat = dang_phat
        self._dang_tai = dang_tai

    def ly_do_khong_doi_duoc(self) -> str:
        """Hai luat chan, kiem truoc khi mo hop thoai chon thu muc."""
        if self._dang_phat():
            return "Đang phát nhạc. Dừng nhạc rồi hãy đổi thư mục."
        if self._dang_tai():
            return "Hàng đợi còn bài đang tải. Đợi tải xong rồi hãy đổi thư mục."
        return ""

    def doi_thu_muc(self, duong: str) -> str:
        """Tra chuoi rong neu xong, nguoc lai la ly do.

        Thu tu bat buoc: chuyen file XONG roi moi gan AppPaths moi. Gan truoc
        ma chuyen hong thi app tro vao thu muc khong co gi, va thu vien trong
        nhu mat sach.
        """
        from musicplayer.chuyen_thu_muc import chuyen
        from musicplayer.paths import ap_dung_music_dir

        ly_do = self.ly_do_khong_doi_duoc()
        if ly_do:
            self.nhan_ket_qua_don.setText(ly_do)
            return ly_do

        cu = self.library.paths.music_dir
        ket_qua = chuyen(cu, Path(duong), bao_tien_trinh=self._bao_tien_trinh)
        if not ket_qua.ok:
            self.nhan_ket_qua_don.setText(ket_qua.ly_do)
            return ket_qua.ly_do

        self.library.paths = ap_dung_music_dir(self.library.paths, duong)
        self._ghi("music_dir", duong)
        self.nap_lai_dung_luong()
        self.nhan_ket_qua_don.setText(
            f"Đã chuyển {ket_qua.so_file} file sang thư mục mới."
        )
        self.da_doi_thu_muc.emit()
        return ""

    def _bao_tien_trinh(self, da: int, tong: int) -> None:
        from PySide6.QtWidgets import QApplication

        self.nhan_ket_qua_don.setText(f"Đang chuyển {da}/{tong} file...")
        app = QApplication.instance()
        if app is not None:
            app.processEvents()

    def _on_bam_doi_thu_muc(self) -> None:
        from PySide6.QtWidgets import QFileDialog

        ly_do = self.ly_do_khong_doi_duoc()
        if ly_do:
            self.nhan_ket_qua_don.setText(ly_do)
            return
        duong = QFileDialog.getExistingDirectory(
            self, "Chọn thư mục nhạc mới", str(self.library.paths.music_dir)
        )
        if duong:
            self.nut_doi_thu_muc.setEnabled(False)
            try:
                self.doi_thu_muc(duong)
            finally:
                self.nut_doi_thu_muc.setEnabled(True)
```

Thêm `from pathlib import Path` vào đầu file.

Lưu ý: `_ghi` bỏ qua khi `self._dang_nap` là True. Ở `doi_thu_muc` thì `_dang_nap` đã là False vì `__init__` đã chạy xong, nên không sao.

- [ ] **Bước 4: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_settings_page.py -q`
Mong đợi: PASS toàn bộ (21 test).

- [ ] **Bước 5: Commit**

```bash
git add src/musicplayer/ui/settings_page.py tests/test_settings_page.py
git commit -m "feat: doi thu muc nhac tu man hinh Cai dat"
```

---

### Task 6: Mục Cài đặt ở thanh bên

**Files:**
- Modify: `src/musicplayer/ui/sidebar.py`
- Modify: `src/musicplayer/ui/main_window.py`
- Test: `tests/test_sidebar.py`
- Test: `tests/test_main_window.py`

**Interfaces:**
- Consumes: `musicplayer.ui.settings_page.SettingsPage`
- Produces: `"cai_dat"` là khoá thứ tư trong `sidebar.MUC`; `MainWindow.trang_cai_dat`

- [ ] **Bước 1: Viết test thất bại**

Thêm vào `tests/test_sidebar.py`:

```python
def test_co_muc_cai_dat_o_cuoi(thanh):
    assert thanh.khoa_cac_muc() == ["tat_ca", "gan_day", "dang_tai", "cai_dat"]
```

Thêm vào `tests/test_main_window.py`:

```python
def test_doi_sang_muc_cai_dat_thi_doi_trang(cua_so):
    cua_so.show()
    cua_so.doi_muc("cai_dat")
    assert cua_so.chong.currentWidget() is cua_so.trang_cai_dat
    assert not cua_so.o_tim.isVisible()
    assert not cua_so.nut_them.isVisible()


def test_trang_cai_dat_biet_hoi_trang_thai_phat(cua_so):
    """Khong noi hai nguon chan thi trang Cai dat cho doi thu muc trong luc
    dang phat, va file dang mo bi Windows khoa."""
    cua_so.show()
    cua_so.playback.play_index(0)
    assert cua_so.trang_cai_dat.ly_do_khong_doi_duoc() != ""
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_sidebar.py tests/test_main_window.py -q`
Mong đợi: FAIL — `khoa_cac_muc()` còn ba mục, và `trang_cai_dat` chưa tồn tại.

- [ ] **Bước 3: Thêm mục vào thanh bên**

Trong `src/musicplayer/ui/sidebar.py`, thêm vào `MUC`:

```python
MUC = (
    ("tat_ca", "Tất cả bài hát", "nhac"),
    ("gan_day", "Nghe gần đây", "gan_day"),
    ("dang_tai", "Đang tải", "tai"),
    ("cai_dat", "Cài đặt", "cai_dat"),
)
```

Mục Cài đặt phải nằm dưới cùng, cách ba mục kia. Trong `__init__`, đổi cách xếp:

```python
        cot_muc = QVBoxLayout()
        cot_muc.setContentsMargins(SO_DO["le_nho"], 0, SO_DO["le_nho"], 0)
        cot_muc.setSpacing(2)
        for khoa, nhan, ten_icon in MUC[:-1]:
            cot_muc.addWidget(self._tao_muc(khoa, nhan, ten_icon))

        # Cai dat tach khoi ba muc kia: no khong phai mot cho xem nhac.
        cot_duoi = QVBoxLayout()
        cot_duoi.setContentsMargins(
            SO_DO["le_nho"], 0, SO_DO["le_nho"], SO_DO["le_nho"]
        )
        khoa, nhan, ten_icon = MUC[-1]
        cot_duoi.addWidget(self._tao_muc(khoa, nhan, ten_icon))

        goc = QVBoxLayout(self)
        goc.setContentsMargins(0, 0, 0, 0)
        goc.setSpacing(SO_DO["le_nho"])
        goc.addLayout(hang_dau)
        goc.addLayout(cot_muc)
        goc.addStretch(1)
        goc.addLayout(cot_duoi)
```

- [ ] **Bước 4: Nối trang vào cửa sổ chính**

Trong `src/musicplayer/ui/main_window.py`, sau khi tạo `self.trang_tim`:

```python
        self.trang_cai_dat = SettingsPage(library)
        self.trang_cai_dat.dat_nguon_chan(
            dang_phat=lambda: self.playback.player.state == "playing",
            dang_tai=lambda: self._con_bai_dang_tai(),
        )
        self.trang_cai_dat.da_doi_thu_muc.connect(self.nap_lai_danh_sach)
```

và thêm vào `self.chong`:

```python
        self.chong.addWidget(self.trang_cai_dat)
```

Thêm phương thức:

```python
    def _con_bai_dang_tai(self) -> bool:
        manager = getattr(self, "download_manager", None)
        if manager is None:
            return False
        from musicplayer.queue_store import TrangThai

        return any(
            m.status in (TrangThai.CHO, TrangThai.DANG_TAI)
            for m in manager.queue_store.tat_ca()
        )
```

Trong `doi_muc`, thêm nhánh:

```python
        if ten == "dang_tai":
            self.chong.setCurrentWidget(self.bang_tai)
        elif ten == "tim":
            self.chong.setCurrentWidget(self.trang_tim)
        elif ten == "cai_dat":
            self.chong.setCurrentWidget(self.trang_cai_dat)
            self.trang_cai_dat.nap_lai_dung_luong()
        else:
            self.chong.setCurrentWidget(self.chong_danh_sach)
```

và đổi dòng ẩn nút:

```python
        self.nut_them.setVisible(ten not in ("tim", "cai_dat"))
```

Thêm import `from musicplayer.ui.settings_page import SettingsPage`.

- [ ] **Bước 5: Chạy toàn bộ test**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/ -q`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 6: Commit**

```bash
git add src/musicplayer/ui tests/
git commit -m "feat: muc Cai dat o cuoi thanh ben"
```

---

### Task 7: Build và chạy thật

**Files:** không sửa file nào, trừ khi phát hiện lỗi.

- [ ] **Bước 1: Chạy toàn bộ test**

```bash
./.venv/Scripts/python.exe -m pytest tests/ -q
```

- [ ] **Bước 2: Chụp màn hình Cài đặt**

Chạy app từ mã nguồn, sang mục Cài đặt, chụp lại. Nhìn kỹ bốn chỗ 4a đã vấp:
biểu tượng có ra glyph hay ô vuông, nhãn con có tô ô tối lên nền thẻ không,
nút có bị giãn hết chiều ngang không, và chữ có đủ tương phản không.

- [ ] **Bước 3: Thử đổi thư mục thật**

Đổi thư mục nhạc sang một chỗ khác rồi đổi ngược lại. Kiểm: số bài trong thư
viện không đổi, nhạc vẫn phát được, `config.json` có khoá `music_dir`.

- [ ] **Bước 4: Build**

```bash
./.venv/Scripts/python.exe scripts/build.py
./.venv/Scripts/python.exe scripts/check_build.py
```

Mong đợi: dòng cuối in `DU MANH`.

- [ ] **Bước 5: Chạy bản đóng gói**

Mở `dist/Mousike/Mousike.exe`, vào Cài đặt, kiểm cả bốn nhóm hiện đúng.

- [ ] **Bước 6: Commit**

```bash
git add -A
git commit -m "chore: build lai sau khi them man hinh Cai dat"
```

---

## Tự soát kế hoạch

**Phủ spec.** Mục 4.1 → Task 1. Mục 4.2 → Task 2. Mục 4.3 → Task 5. Mục 4.4 → Task 4 và Task 5. Mục 4.5 → Task 4 (`dung_luong_thu_muc`). Mục 5.1 → Task 3. Mục 5.2 → Task 5 (`test_doi_that_bai_thi_khong_dung_toi_paths`). Mục 6 → test nằm rải trong từng task. Mục 7 thứ tự khớp. Không còn mục nào không có task.

**Chỗ trống.** Không có "TBD" hay "xử lý lỗi cho phù hợp". Task 2 Bước 3 có một đoạn code viết sai lối (`... if ... else None`) và kế hoạch nói rõ phải thay bằng gì — để nguyên vì người thực hiện cần thấy cả hai, tránh viết lại đúng cái sai đó.

**Nhất quán kiểu.** `KetQuaChuyen` định nghĩa ở Task 2 và dùng đúng tên trường ở Task 5. `ghi_khoa` định nghĩa ở Task 3 và gọi ở Task 4, 5. `ly_do_khong_doi_duoc` trả chuỗi rỗng khi cho phép — cùng quy ước với `kiem_truoc`.

**Một rủi ro còn lại, cố ý không giải quyết.** `doi_thu_muc` chạy trên luồng giao diện và gọi `processEvents()` để cập nhật tiến trình. Thư viện vài GB sẽ làm cửa sổ giật. Chuyển sang `QThread` là đúng hơn, nhưng ở 4a đã học rằng một `QThread` không ai dừng làm cả bộ test treo — và việc này chỉ chạy vài giây một lần trong đời. Nếu người dùng gặp giật thật thì mới làm luồng riêng.


---

## Thực tế khác kế hoạch ở đâu

**Task 4 và 5 làm gộp.** Tách ra thì phải viết trang Cài đặt lần một không có
nút Đổi thư mục rồi quay lại sửa — hai lần cho cùng một file.

**Cùng một lỗi bố cục xuất hiện lần thứ hai.** Nút "Sao chép token" giãn hết
chiều ngang khi nhãn bên cạnh ẩn đi — đúng con bug đã gặp ở nút "Thêm nhạc"
trong 4a. `QPushButton` mặc định giãn được, và khi nó là mục duy nhất còn hiện
trong hàng thì layout giãn nó ra. Lần này thêm `_nut()` dùng chung đặt
`SizePolicy.Fixed`, và một test **quét cả trang** thay vì chỉ một nút.

Một chi tiết về chính test đó: bản đầu viết `assert nut.width() < 300`. Con số
300 là gõ cứng, và khi sửa xong thì nút vẫn rộng 338px — đúng bề rộng tự nhiên
của nó. So với `sizeHint().width()` mới là phép so đúng: đổi chữ trên nút thì
con số gõ cứng sai, mà lỗi thật vẫn không bắt được.

**Nhãn rỗng vẫn chiếm chiều cao,** làm thẻ hụt ra một khoảng trống. Chỉ nhìn
ảnh chụp mới thấy; mọi test đều xanh.

**Đã thử đổi thư mục thật** trên một bản sao của thư viện thật, đổi đi rồi đổi
lại: 5 bài, mọi file có mặt ở cả hai chiều, config ghi đúng, thư mục cũ biến
mất sạch. Test kín là cần nhưng chưa đủ cho thao tác có thể mất dữ liệu.

**Một rủi ro cố ý giữ nguyên.** `doi_thu_muc` chạy trên luồng giao diện và gọi
`processEvents()` để cập nhật tiến trình. Thư viện vài GB sẽ làm cửa sổ giật.
Chuyển sang `QThread` là đúng hơn, nhưng ở 4a đã học rằng một `QThread` không
ai dừng làm cả bộ test treo — và việc này chỉ chạy vài giây một lần trong đời.
