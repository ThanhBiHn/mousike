# Kế hoạch 4a: Ngôn ngữ hình ảnh và đổi tên thành Mousike

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Kéo ba màn hình về một ngôn ngữ hình ảnh duy nhất, thay ký tự ASCII bằng biểu tượng thật, thêm trạng thái rỗng, và đổi tên sản phẩm thành Mousike với logo mới.

**Architecture:** `theme.py` vẫn là nguồn duy nhất của màu, thang chữ và số đo; `style.py` sinh QSS từ nó; delegate đọc thẳng. Thêm ba module nhỏ: `icons.py` (glyph MDL2 kèm đường lui), `logo.py` (dấu Mousike, `QIcon`, `.ico`), `row.py` (một hàm vẽ dòng dùng chung cho ba màn hình). Bố cục ba khối không đổi.

**Tech Stack:** Python 3.14, PySide6 6.11, pytest + pytest-qt, font hệ thống `Segoe MDL2 Assets`.

**Spec:** `docs/superpowers/specs/2026-09-13-ngon-ngu-hinh-anh-design.md`

## Global Constraints

- Chạy Python bằng `./.venv/Scripts/python.exe`. `python` KHÔNG có trên PATH.
- Shell là PowerShell: nối lệnh bằng `;`, không phải `&&`. Đặt biến môi trường bằng `$env:TEN="x"`.
- Mọi mã màu trong QSS phải đến từ `MAU` trong `theme.py`. Đã có test canh: `test_qss_khong_hardcode_mau_la`.
- Tên hàm, biến, comment viết bằng tiếng Việt không dấu, theo đúng lối đang có trong `src/musicplayer/`.
- Chuỗi hiện ra cho người dùng thì viết tiếng Việt CÓ dấu.
- Test dùng `ast` chứ không grep chữ. Dự án đã bị báo động giả 5 lần vì grep khớp phải chữ nằm trong docstring.
- `QPixmap` mà không có `QApplication` sẽ làm Qt chết cứng, không ném ngoại lệ. Mọi test chạm `QPixmap` phải dùng fixture `qapp` của pytest-qt.
- Tên sản phẩm là **Mousike**. Package Python vẫn là `musicplayer`, tên logger vẫn là `musicplayer.*`, header HTTP vẫn là `X-MusicPlayer-Token` — ba thứ này cố ý không đổi.
- Bảng màu chốt: `nen #0f0d0a`, `nen_phu #171410`, `nen_noi #211d17`, `nen_chon #2b261e`, `vien #2b2620`, `chu #f6f3ee`, `chu_vua #b4a999`, `chu_mo #7a7167`, `nhan #f5a524`, `nhan_sang #ffbe4d`, `nhan_toi #d98c10`, `tren_nhan #2a1a00`, `loi #f0616d`.

---

## Cấu trúc file

| File | Trách nhiệm |
|---|---|
| `src/musicplayer/ui/theme.py` (sửa) | Nguồn duy nhất: `MAU`, `CO_CHU`, `SO_DO` |
| `src/musicplayer/ui/icons.py` (mới) | Ánh xạ tên → glyph MDL2, đường lui khi thiếu font |
| `src/musicplayer/ui/logo.py` (mới) | Vẽ dấu Mousike, `QIcon` nhiều cỡ, sinh `.ico` |
| `src/musicplayer/ui/row.py` (mới) | Một hàm vẽ dòng, dùng chung ba màn hình |
| `src/musicplayer/ui/empty_state.py` (mới) | Widget trạng thái rỗng dùng lại được |
| `src/musicplayer/ui/style.py` (sửa) | Sinh QSS từ token mới |
| `src/musicplayer/ui/track_list.py` (sửa) | Delegate gọi `row.ve_dong` |
| `src/musicplayer/ui/player_bar.py` (sửa) | Biểu tượng thật, bố cục lại |
| `src/musicplayer/ui/download_panel.py` (sửa) | `QListView` + delegate + thanh tiến trình |
| `src/musicplayer/ui/search_page.py` (mới, thay `search_dialog.py`) | Trang tìm nhạc trong `QStackedWidget` |
| `src/musicplayer/ui/main_window.py` (sửa) | Nối trang, ẩn ô lọc, đặt icon cửa sổ |
| `src/musicplayer/ui/tray.py` (sửa) | Dùng `logo.py` thay `ve_icon` riêng |
| `src/musicplayer/paths.py` (sửa) | `%APPDATA%\Mousike` + di trú |
| `src/musicplayer/cli.py` (sửa) | Chuỗi hiển thị, nhãn hàng đợi |

---

### Task 1: Hệ thống thiết kế

**Files:**
- Modify: `src/musicplayer/ui/theme.py`
- Modify: `src/musicplayer/ui/style.py`
- Test: `tests/test_theme.py`

**Interfaces:**
- Consumes: không có
- Produces: `MAU: dict[str, str]` (13 khoá), `CO_CHU: dict[str, int]` (5 khoá), `SO_DO: dict[str, int]` (11 khoá) trong `musicplayer.ui.theme`

- [ ] **Bước 1: Viết test thất bại**

Thêm vào cuối `tests/test_theme.py`:

```python
def _kenh(v):
    v = v / 255.0
    return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4


def _do_sang(hx):
    hx = hx.lstrip("#")
    r, g, b = (int(hx[i : i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * _kenh(r) + 0.7152 * _kenh(g) + 0.0722 * _kenh(b)


def ti_so_tuong_phan(a: str, b: str) -> float:
    la, lb = _do_sang(a), _do_sang(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


CAP_TUONG_PHAN = [
    ("chu", "nen", 4.5),
    ("chu", "nen_chon", 4.5),
    ("chu_vua", "nen", 4.5),
    ("chu_vua", "nen_chon", 4.5),
    ("chu_mo", "nen", 3.0),
    ("chu_mo", "nen_phu", 3.0),
    ("nhan", "nen", 4.5),
    ("nhan", "nen_chon", 4.5),
    ("tren_nhan", "nhan", 4.5),
    ("loi", "nen", 4.5),
]


@pytest.mark.parametrize("truoc,sau,can", CAP_TUONG_PHAN)
def test_tuong_phan_dat_chuan(truoc, sau, can):
    """Bang mau trong spec la mot phep do, khong phai mot loi hua.

    Doi mau ma tut chuan thi test nay do - do la ca diem cua no.
    """
    thuc = ti_so_tuong_phan(MAU[truoc], MAU[sau])
    assert thuc >= can, f"{truoc} tren {sau}: {thuc:.2f}:1, can {can}:1"


def test_co_du_thang_chu():
    assert set(CO_CHU) == {"lon", "vua", "thuong", "nho", "rat_nho"}
    # Thang phai giam dan, khong duoc co hai muc bang nhau - hai muc bang nhau
    # la khong co phan cap, dung thu dang muon sua.
    gia_tri = [CO_CHU[k] for k in ("lon", "vua", "thuong", "nho", "rat_nho")]
    assert gia_tri == sorted(gia_tri, reverse=True)
    assert len(set(gia_tri)) == len(gia_tri)
```

Sửa `test_co_du_cac_mau_can_thiet` và `test_so_do_khop_thiet_ke_tong` cho khớp bộ mới:

```python
def test_co_du_cac_mau_can_thiet():
    can = {
        "nen", "nen_phu", "nen_noi", "nen_chon", "vien",
        "chu", "chu_vua", "chu_mo",
        "nhan", "nhan_sang", "nhan_toi", "tren_nhan", "loi",
    }
    assert can <= set(MAU)


def test_so_do_khop_spec_4a():
    assert SO_DO["sidebar_rong"] == 200
    assert SO_DO["dong_cao"] == 58
    assert SO_DO["bia_nho"] == 44
    assert SO_DO["bia_lon"] == 56
    assert SO_DO["thanh_duoi_cao"] == 84
```

Thêm hai import ở đầu file: `import pytest` và `from musicplayer.ui.theme import CO_CHU, MAU, SO_DO`.

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_theme.py -q`
Mong đợi: FAIL với `ImportError: cannot import name 'CO_CHU'`.

- [ ] **Bước 3: Viết theme.py mới**

Thay toàn bộ `MAU` và `SO_DO` trong `src/musicplayer/ui/theme.py`, giữ nguyên docstring đầu file:

```python
MAU = {
    "nen": "#0f0d0a",
    "nen_phu": "#171410",
    "nen_noi": "#211d17",
    "nen_chon": "#2b261e",
    "vien": "#2b2620",
    "chu": "#f6f3ee",
    "chu_vua": "#b4a999",
    "chu_mo": "#7a7167",
    "nhan": "#f5a524",
    "nhan_sang": "#ffbe4d",
    "nhan_toi": "#d98c10",
    "tren_nhan": "#2a1a00",
    "loi": "#f0616d",
}

# Thang chu. Truoc bản này toàn app chỉ có đúng một cỡ 13px va phan biet duy
# nhat la mau mo - do la ly do goc khien moi thu trong phang nhu nhau.
CO_CHU = {
    "lon": 15,
    "vua": 13,
    "thuong": 12,
    "nho": 11,
    "rat_nho": 9,
}

SO_DO = {
    "sidebar_rong": 200,
    "dong_cao": 58,
    "bia_nho": 44,
    "bia_lon": 56,
    "thanh_duoi_cao": 84,
    "bo_goc": 8,
    "bo_goc_bia": 6,
    "bo_goc_nut": 19,
    "le_nho": 8,
    "le": 12,
    "le_lon": 20,
}
```

- [ ] **Bước 4: Viết lại style.py cho token mới**

Thay `_MAU_QSS` trong `src/musicplayer/ui/style.py`. Bản cũ dùng khoá `bo_goc` và `le` đã đổi nghĩa, và không có `nen_noi`:

```python
from musicplayer.ui.theme import CO_CHU, MAU, SO_DO

_MAU_QSS = """
QWidget {{
    background-color: {nen};
    color: {chu};
    font-family: "Segoe UI", sans-serif;
    font-size: {thuong}px;
}}

QListWidget#sidebar, QWidget#sidebar {{
    background-color: {nen_phu};
    border: none;
    border-right: 1px solid {vien};
    outline: none;
}}

QLabel#ten_app {{
    font-size: {lon}px;
    font-weight: 600;
    color: {chu};
}}

QPushButton#muc_sidebar {{
    background-color: transparent;
    border: none;
    color: {chu_vua};
    text-align: left;
    padding: 9px {le}px;
    border-radius: {bo_goc}px;
}}

QPushButton#muc_sidebar:hover {{
    background-color: {nen_noi};
    color: {chu};
}}

QPushButton#muc_sidebar:checked {{
    background-color: {nen_chon};
    color: {nhan};
    font-weight: 600;
}}

QLineEdit {{
    background-color: {nen_noi};
    border: 1px solid {nen_noi};
    border-radius: {bo_goc}px;
    padding: 8px {le}px;
    color: {chu};
    selection-background-color: {nhan};
    selection-color: {tren_nhan};
}}

QLineEdit:focus {{
    border: 1px solid {nhan};
}}

QListView {{
    background-color: {nen};
    border: none;
    outline: none;
}}

QWidget#thanh_duoi {{
    background-color: {nen_phu};
    border-top: 1px solid {vien};
}}

QPushButton {{
    background-color: {nen_noi};
    border: none;
    color: {chu};
    padding: 7px {le}px;
    border-radius: {bo_goc}px;
}}

QPushButton:hover {{
    background-color: {nen_chon};
}}

QPushButton#nut_chinh {{
    background-color: {nhan};
    color: {tren_nhan};
    font-weight: 600;
    border-radius: {bo_goc_nut}px;
    padding: 8px {le_lon}px;
}}

QPushButton#nut_chinh:hover {{
    background-color: {nhan_sang};
}}

QPushButton#nut_chinh:pressed {{
    background-color: {nhan_toi};
}}

QPushButton#nut_phang {{
    background-color: transparent;
    color: {chu_vua};
    padding: 6px;
}}

QPushButton#nut_phang:hover {{
    background-color: {nen_noi};
    color: {chu};
}}

QPushButton#nut_phang:checked {{
    color: {nhan};
}}

QPushButton#nut_phat {{
    background-color: {nhan};
    color: {tren_nhan};
    border-radius: 19px;
    min-width: 38px;
    max-width: 38px;
    min-height: 38px;
    max-height: 38px;
}}

QPushButton#nut_phat:hover {{
    background-color: {nhan_sang};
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
    font-size: {nho}px;
}}

QLabel#chu_vua {{
    color: {chu_vua};
    font-size: {nho}px;
}}

QLabel#chu_loi {{
    color: {loi};
}}

QLabel#rong_tieu_de {{
    color: {chu};
    font-size: {vua}px;
    font-weight: 600;
}}

QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 0;
}}

QScrollBar::handle:vertical {{
    background: {nen_chon};
    border-radius: 5px;
    min-height: 30px;
}}

QScrollBar::handle:vertical:hover {{
    background: {vien};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}

QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: transparent;
}}
"""


def sinh_qss() -> str:
    """Sinh chuoi QSS tu theme.py.

    Moi ma mau trong QSS deu den tu MAU, nen doi mau o theme.py la doi ca
    widget lan delegate.
    """
    return _MAU_QSS.format(**MAU, **SO_DO, **CO_CHU)
```

- [ ] **Bước 5: Chạy test theme**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_theme.py -q`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 6: Chạy toàn bộ test để xem cái gì vỡ**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/ -q`
Mong đợi: `test_track_list.py` và `test_player_bar.py` có thể đỏ vì `SO_DO["bo_goc"]` đổi nghĩa và `dong_cao` đổi số. Ghi lại danh sách đỏ; Task 4 và Task 5 sẽ sửa. Nếu file nào đỏ vì lý do KHÁC hai lý do trên thì dừng và đọc kỹ trước khi đi tiếp.

- [ ] **Bước 7: Commit**

```bash
git add src/musicplayer/ui/theme.py src/musicplayer/ui/style.py tests/test_theme.py
git commit -m "feat: he thong thiet ke moi, bang mau ho phach co test tuong phan"
```

---

### Task 2: Biểu tượng

**Files:**
- Create: `src/musicplayer/ui/icons.py`
- Test: `tests/test_icons.py`

**Interfaces:**
- Consumes: không có
- Produces: `MA: dict[str, int]`, `CHU_LUI: dict[str, str]`, `co_font_icon() -> bool`, `nhan(ten: str) -> str`, `font_icon(co: int) -> QFont` trong `musicplayer.ui.icons`

- [ ] **Bước 1: Viết test thất bại**

Tạo `tests/test_icons.py`:

```python
import pytest

from musicplayer.ui import icons


def test_moi_ma_deu_co_trong_font(qapp):
    """Mot ma khong co trong font se ve ra o vuong rong, khong ai bao loi."""
    from PySide6.QtGui import QFontMetrics

    if not icons.co_font_icon():
        pytest.skip("May nay khong co font Segoe MDL2 Assets")
    fm = QFontMetrics(icons.font_icon(14))
    thieu = [ten for ten, ma in icons.MA.items() if not fm.inFont(chr(ma))]
    assert thieu == [], f"font thieu glyph cho: {thieu}"


def test_moi_ten_deu_co_chu_lui():
    """Thieu mot chu lui thi duong lui de lai o trong, va no chi lo ra tren
    may khong co font - tuc la khong bao gio lo ra luc phat trien."""
    assert set(icons.MA) == set(icons.CHU_LUI)


def test_co_font_thi_tra_glyph(qapp, monkeypatch):
    monkeypatch.setattr(icons, "co_font_icon", lambda: True)
    assert icons.nhan("play") == chr(icons.MA["play"])


def test_thieu_font_thi_tra_chu_lui(qapp, monkeypatch):
    """Nhanh nay khong bao gio chay tren may co font, nen phai ep no chay."""
    monkeypatch.setattr(icons, "co_font_icon", lambda: False)
    assert icons.nhan("play") == icons.CHU_LUI["play"]


def test_ten_la_thi_khong_nem(qapp):
    assert icons.nhan("khong-co-ten-nay") == "?"


def test_font_icon_dat_dung_co(qapp):
    f = icons.font_icon(18)
    assert f.pointSize() == 18
```

Thêm fixture `qapp` vào `tests/conftest.py` nếu chưa có — kiểm bằng `grep -n "def qapp" tests/conftest.py`. pytest-qt đã cung cấp sẵn fixture tên `qapp`, nên nhiều khả năng không phải thêm gì.

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_icons.py -q`
Mong đợi: FAIL với `ModuleNotFoundError: No module named 'musicplayer.ui.icons'`.

- [ ] **Bước 3: Viết icons.py**

Tạo `src/musicplayer/ui/icons.py`:

```python
"""Bieu tuong lay tu font he thong cua Windows.

Segoe MDL2 Assets co san tren Windows 10 va 11 nen khong phai kem file nao
vao goi. Segoe Fluent Icons dep hon nhung CHI co tren Windows 11, dung no la
bo roi may Windows 10.

Ban Windows N, KN hay Server co the thieu ca MDL2. Luc do app xau di chu
khong vo: nhan() tra ve mot ky tu thuong thay cho glyph.
"""

from PySide6.QtGui import QFont, QFontDatabase

FONT_ICON = "Segoe MDL2 Assets"

MA = {
    "play": 0xE768,
    "pause": 0xE769,
    "truoc": 0xE892,
    "sau": 0xE893,
    "ngau_nhien": 0xE8B1,
    "lap": 0xE8EE,
    "lap_mot": 0xE8ED,
    "loa": 0xE767,
    "loa_tat": 0xE74F,
    "tim_kiem": 0xE721,
    "cai_dat": 0xE713,
    "tai": 0xE896,
    "nhac": 0xE8D6,
    "gan_day": 0xE81C,
    "them": 0xE710,
    "xoa": 0xE74D,
    "thu_lai": 0xE72C,
}

CHU_LUI = {
    "play": "▶",
    "pause": "‖",
    "truoc": "⏮",
    "sau": "⏭",
    "ngau_nhien": "⇄",
    "lap": "↻",
    "lap_mot": "↺",
    "loa": "◂",
    "loa_tat": "∅",
    "tim_kiem": "⌕",
    "cai_dat": "⚙",
    "tai": "↓",
    "nhac": "♫",
    "gan_day": "◴",
    "them": "+",
    "xoa": "✕",
    "thu_lai": "↻",
}


def co_font_icon() -> bool:
    return FONT_ICON in QFontDatabase.families()


def nhan(ten: str) -> str:
    """Tra glyph neu font co, tra ky tu thuong neu khong. Ten la thi tra '?'."""
    if ten not in MA:
        return "?"
    if co_font_icon():
        return chr(MA[ten])
    return CHU_LUI[ten]


def font_icon(co: int) -> QFont:
    f = QFont(FONT_ICON)
    f.setPointSize(co)
    return f
```

- [ ] **Bước 4: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_icons.py -q`
Mong đợi: PASS toàn bộ (6 test).

- [ ] **Bước 5: Commit**

```bash
git add src/musicplayer/ui/icons.py tests/test_icons.py
git commit -m "feat: bieu tuong MDL2 co duong lui khi thieu font"
```

---

### Task 3: Logo Mousike

**Files:**
- Create: `src/musicplayer/ui/logo.py`
- Modify: `src/musicplayer/ui/tray.py`
- Test: `tests/test_logo.py`
- Test: `tests/test_tray.py`

**Interfaces:**
- Consumes: `musicplayer.ui.theme.MAU`
- Produces: `ve_dau(painter: QPainter, x: float, y: float, canh: float) -> None`, `pixmap_logo(canh: int) -> QPixmap`, `icon_app() -> QIcon`, `luu_ico(duong: Path) -> Path` trong `musicplayer.ui.logo`

- [ ] **Bước 1: Viết test thất bại**

Tạo `tests/test_logo.py`:

```python
from PySide6.QtGui import QColor

from musicplayer.ui import logo
from musicplayer.ui.theme import MAU


def test_ve_ra_hinh_o_96px(qapp):
    pm = logo.pixmap_logo(96)
    assert not pm.isNull()
    assert pm.size().width() == 96


def test_van_ra_hinh_o_16px(qapp):
    """16px la co icon khay he thong - do moi la phep thu that.

    Hai phuong an logo khac da bi loai vi o co nay cac net dinh vao nhau.
    """
    pm = logo.pixmap_logo(16)
    assert not pm.isNull()
    anh = pm.toImage()
    # Diem giua phai la mau nhan hoac mau chu tren nhan, khong duoc trong suot.
    giua = QColor(anh.pixelColor(8, 8))
    assert giua.alpha() > 0


def test_dung_mau_nhan_cua_theme(qapp):
    """Doi mau nhan o theme.py thi logo phai doi theo, khong go cung."""
    anh = logo.pixmap_logo(64).toImage()
    nhan = QColor(MAU["nhan"])
    nhan_sang = QColor(MAU["nhan_sang"])
    thay = False
    for x in range(0, 64, 3):
        for y in range(0, 64, 3):
            p = anh.pixelColor(x, y)
            if p.alpha() == 0:
                continue
            gan_nhan = abs(p.red() - nhan.red()) < 40 and abs(p.green() - nhan.green()) < 40
            gan_sang = (
                abs(p.red() - nhan_sang.red()) < 40
                and abs(p.green() - nhan_sang.green()) < 40
            )
            if gan_nhan or gan_sang:
                thay = True
    assert thay, "khong thay mau nhan nao trong logo"


def test_icon_app_co_nhieu_co(qapp):
    ic = logo.icon_app()
    assert not ic.isNull()
    co = {s.width() for s in ic.availableSizes()}
    assert {16, 32, 256} <= co


def test_luu_ico_doc_lai_duoc(qapp, tmp_path):
    from PySide6.QtGui import QPixmap

    ra = logo.luu_ico(tmp_path / "mousike.ico")
    assert ra.exists()
    assert ra.stat().st_size > 0
    assert not QPixmap(str(ra)).isNull()
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_logo.py -q`
Mong đợi: FAIL với `ModuleNotFoundError: No module named 'musicplayer.ui.logo'`.

- [ ] **Bước 3: Viết logo.py**

Tạo `src/musicplayer/ui/logo.py`:

```python
"""Dau Mousike: o bo goc + ba cot song am.

Ve bang code chu khong kem file anh - cung ly do nhu ve_icon cu trong tray.py:
mot file PNG kem theo se phai nhan ban o nam co khac nhau va de lech nhau.

Ba cot nay trung dung mo-tip chi bao "bai dang phat" trong danh sach bai. Do
la co y: logo va giao dien noi cung mot thu tieng.

Da thu bon phuong an khac o 16px - co icon khay he thong. Dan lyre va vanh
song deu dinh net thanh khoi nhoe. Hinh nay song sot, nen chon no.
"""

from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPixmap,
)

from musicplayer.ui.theme import MAU

CO_ICON = (16, 24, 32, 48, 64, 128, 256)

# Chieu cao ba cot, theo ti le canh o. Khong deu nhau vi ba cot bang nhau
# trong nhu mot dau tam dung, khong trong nhu am thanh.
TI_LE_COT = (0.34, 0.62, 0.44)


def ve_dau(painter: QPainter, x: float, y: float, canh: float) -> None:
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    g = QLinearGradient(x, y, x + canh, y + canh)
    g.setColorAt(0.0, QColor(MAU["nhan_sang"]))
    g.setColorAt(1.0, QColor(MAU["nhan"]))
    painter.setBrush(QBrush(g))
    painter.setPen(Qt.PenStyle.NoPen)
    duong = QPainterPath()
    duong.addRoundedRect(QRectF(x, y, canh, canh), canh * 0.3, canh * 0.3)
    painter.drawPath(duong)

    painter.setBrush(QBrush(QColor(MAU["tren_nhan"])))
    don = canh / 9.0
    for i, cao_ti_le in enumerate(TI_LE_COT):
        cx = x + canh * 0.27 + i * don * 2.0
        ch = canh * cao_ti_le
        painter.drawRoundedRect(
            QRectF(cx, y + (canh - ch) / 2, don, ch), don / 2, don / 2
        )
    painter.restore()


def pixmap_logo(canh: int) -> QPixmap:
    pm = QPixmap(canh, canh)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    ve_dau(p, 0, 0, canh)
    p.end()
    return pm


def icon_app() -> QIcon:
    ic = QIcon()
    for co in CO_ICON:
        ic.addPixmap(pixmap_logo(co))
    return ic


def luu_ico(duong: Path) -> Path:
    """Sinh file .ico cho PyInstaller.

    musicplayer.spec dang dat icon=None nen exe mang icon mac dinh cua
    PyInstaller. Ham nay chay luc build, khong chay luc app chay.
    """
    duong = Path(duong)
    duong.parent.mkdir(parents=True, exist_ok=True)
    # QPixmap.save khong ghi duoc nhieu co vao mot .ico, nen ghi co lon nhat.
    # Windows tu thu nho khi can.
    pixmap_logo(256).save(str(duong), "ICO")
    return duong
```

- [ ] **Bước 4: Chạy test logo**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_logo.py -q`
Mong đợi: PASS toàn bộ (5 test).

Nếu `test_icon_app_co_nhieu_co` đỏ vì `availableSizes()` trả rỗng: `QIcon.addPixmap` có thể không liệt kê cỡ cho tới khi icon được dùng. Sửa test thành kiểm `ic.pixmap(16)` và `ic.pixmap(256)` đều khác rỗng và đúng cỡ — đó vẫn là điều cần khẳng định.

- [ ] **Bước 5: Cho tray.py dùng logo chung**

Trong `src/musicplayer/ui/tray.py`, xoá hàm `ve_icon` và thay bằng import:

```python
from musicplayer.ui.logo import icon_app
```

Đổi dòng `self.setIcon(ve_icon())` thành `self.setIcon(icon_app())`.

Đổi `TOOLTIP_MAC_DINH = "MusicPlayer"` thành `TOOLTIP_MAC_DINH = "Mousike"`.

Bỏ các import không còn dùng trong `tray.py` (`QColor`, `QPainter`, `QPixmap`, `QPolygonF` — kiểm lại từng cái còn chỗ nào dùng không trước khi xoá).

- [ ] **Bước 6: Sửa test tray cho khớp**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_tray.py -q`

Test nào gọi `ve_icon` thì đổi sang `icon_app`. Test nào khẳng định tooltip là `"MusicPlayer"` thì đổi thành `"Mousike"`.

- [ ] **Bước 7: Chạy toàn bộ test**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/ -q`
Mong đợi: chỉ còn đỏ ở `test_track_list.py` / `test_player_bar.py` như đã ghi ở Task 1 Bước 6.

- [ ] **Bước 8: Commit**

```bash
git add src/musicplayer/ui/logo.py src/musicplayer/ui/tray.py tests/test_logo.py tests/test_tray.py
git commit -m "feat: dau Mousike ve bang code, dung chung cho khay va cua so"
```

---

### Task 4: Cách vẽ dòng dùng chung

**Files:**
- Create: `src/musicplayer/ui/row.py`
- Modify: `src/musicplayer/ui/track_list.py`
- Test: `tests/test_row.py`
- Test: `tests/test_track_list.py`

**Interfaces:**
- Consumes: `musicplayer.ui.theme.MAU`, `CO_CHU`, `SO_DO`
- Produces: `DuLieuDong` (dataclass), `ve_dong(painter, rect, du_lieu, di_qua=False, dang_chon=False) -> None` trong `musicplayer.ui.row`

`DuLieuDong` có các trường: `ten: str`, `phu: str = ""`, `chu_phai: str = ""`, `bia: QPixmap | None = None`, `chu_dau: str = "?"`, `dang_phat: bool = False`, `phan_tram: int | None = None`, `mau_chu_phai: str = "chu_mo"`.

- [ ] **Bước 1: Viết test thất bại**

Tạo `tests/test_row.py`:

```python
from PySide6.QtCore import QRect
from PySide6.QtGui import QColor, QPainter, QPixmap

from musicplayer.ui import row
from musicplayer.ui.theme import MAU, SO_DO


def _ve(du_lieu, di_qua=False, dang_chon=False, rong=600):
    """Ve mot dong ra pixmap roi tra ve anh de soi tung diem."""
    pm = QPixmap(rong, SO_DO["dong_cao"])
    pm.fill(QColor(MAU["nen"]))
    p = QPainter(pm)
    row.ve_dong(p, QRect(0, 0, rong, SO_DO["dong_cao"]), du_lieu, di_qua, dang_chon)
    p.end()
    return pm.toImage()


def _co_mau(anh, hex_mau, sai_so=12):
    muc = QColor(hex_mau)
    for x in range(0, anh.width(), 2):
        for y in range(0, anh.height(), 2):
            p = anh.pixelColor(x, y)
            if (
                abs(p.red() - muc.red()) <= sai_so
                and abs(p.green() - muc.green()) <= sai_so
                and abs(p.blue() - muc.blue()) <= sai_so
            ):
                return True
    return False


def test_dong_thuong_khong_to_nen(qapp):
    anh = _ve(row.DuLieuDong(ten="Bai hat", phu="Nghe si"))
    assert not _co_mau(anh, MAU["nen_chon"])
    assert not _co_mau(anh, MAU["nen_noi"])


def test_di_chuot_to_nen_noi(qapp):
    anh = _ve(row.DuLieuDong(ten="Bai hat", phu="Nghe si"), di_qua=True)
    assert _co_mau(anh, MAU["nen_noi"])


def test_dang_chon_to_nen_chon(qapp):
    anh = _ve(row.DuLieuDong(ten="Bai hat", phu="Nghe si"), dang_chon=True)
    assert _co_mau(anh, MAU["nen_chon"])


def test_bai_dang_phat_dung_mau_nhan(qapp):
    anh = _ve(row.DuLieuDong(ten="Bai hat", phu="Nghe si", dang_phat=True))
    assert _co_mau(anh, MAU["nhan"], sai_so=40)


def test_bai_thuong_khong_dung_mau_nhan(qapp):
    anh = _ve(row.DuLieuDong(ten="Bai hat", phu="Nghe si"))
    assert not _co_mau(anh, MAU["nhan"], sai_so=20)


def test_co_phan_tram_thi_ve_thanh_tien_trinh(qapp):
    khong = _ve(row.DuLieuDong(ten="Bai", phu="x", phan_tram=None))
    co = _ve(row.DuLieuDong(ten="Bai", phu="x", phan_tram=50))
    assert not _co_mau(khong, MAU["nhan"], sai_so=20)
    assert _co_mau(co, MAU["nhan"], sai_so=20)


def test_khong_nem_khi_dong_qua_hep(qapp):
    """Cua so thu hep het co thi vung chu co the am. Khong duoc nem."""
    _ve(row.DuLieuDong(ten="Ten rat dai " * 10, phu="Nghe si"), rong=60)


def test_khong_co_bia_thi_ve_chu_dau(qapp):
    anh = _ve(row.DuLieuDong(ten="Mousike", phu="x", bia=None, chu_dau="M"))
    assert _co_mau(anh, MAU["nen_chon"])
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_row.py -q`
Mong đợi: FAIL với `ModuleNotFoundError: No module named 'musicplayer.ui.row'`.

- [ ] **Bước 3: Viết row.py**

Tạo `src/musicplayer/ui/row.py`:

```python
"""Mot cach ve dong, dung chung cho ba man hinh.

Truoc ban nay moi man hinh ve mot kieu: danh sach bai co delegate tu ve, con
hang doi tai va tim nhac dung QListWidget tho co vien hop. Ba cai dat canh
nhau khong ra mot san pham.

Ham nay khong biet Track, MucHangDoi hay SearchResult la gi - moi man hinh tu
doi du lieu cua minh thanh DuLieuDong. Nho vay ba kieu du lieu khac han nhau
van dung chung mot cach ve, ma khong phai ep cai nay vao khuon cai kia.
"""

from dataclasses import dataclass

from PySide6.QtCore import QRect, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath, QPixmap

from musicplayer.ui.theme import CO_CHU, MAU, SO_DO

# Chieu cao ba cot chi bao "dang phat", theo ti le. Trung mo-tip cua logo.
TI_LE_COT_PHAT = (0.5, 0.9, 0.35)


@dataclass
class DuLieuDong:
    ten: str
    phu: str = ""
    chu_phai: str = ""
    bia: QPixmap | None = None
    chu_dau: str = "?"
    dang_phat: bool = False
    phan_tram: int | None = None
    mau_chu_phai: str = "chu_mo"


def _font(co_khoa: str, dam: bool = False) -> QFont:
    f = QFont("Segoe UI")
    f.setPointSize(CO_CHU[co_khoa])
    f.setWeight(QFont.Weight.DemiBold if dam else QFont.Weight.Normal)
    return f


def _ve_nen(painter: QPainter, o: QRect, di_qua: bool, dang_chon: bool) -> None:
    if not (di_qua or dang_chon):
        return
    mau = MAU["nen_chon"] if dang_chon else MAU["nen_noi"]
    duong = QPainterPath()
    duong.addRoundedRect(
        QRectF(o.adjusted(4, 2, -4, -2)), SO_DO["bo_goc"], SO_DO["bo_goc"]
    )
    painter.fillPath(duong, QColor(mau))


def _ve_bia(painter: QPainter, o: QRect, du_lieu: DuLieuDong) -> QRect:
    cd = SO_DO["bia_nho"]
    bia_o = QRect(
        o.left() + SO_DO["le"] + 4, o.top() + (o.height() - cd) // 2, cd, cd
    )
    duong = QPainterPath()
    duong.addRoundedRect(
        QRectF(bia_o), SO_DO["bo_goc_bia"], SO_DO["bo_goc_bia"]
    )
    painter.save()
    painter.setClipPath(duong)
    if du_lieu.bia is not None and not du_lieu.bia.isNull():
        painter.drawPixmap(bia_o, du_lieu.bia)
    else:
        painter.fillRect(bia_o, QBrush(QColor(MAU["nen_chon"])))
        painter.setPen(QColor(MAU["chu_mo"]))
        painter.setFont(_font("vua", True))
        painter.drawText(bia_o, Qt.AlignmentFlag.AlignCenter, du_lieu.chu_dau[:1])
    painter.restore()
    return bia_o


def _ve_chi_bao_phat(painter: QPainter, x: int, giua_y: int) -> None:
    painter.save()
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QBrush(QColor(MAU["nhan"])))
    for i, ti_le in enumerate(TI_LE_COT_PHAT):
        cao = 16 * ti_le
        painter.drawRoundedRect(
            QRectF(x + i * 5, giua_y - cao / 2, 3, cao), 1.5, 1.5
        )
    painter.restore()


def ve_dong(
    painter: QPainter,
    o: QRect,
    du_lieu: DuLieuDong,
    di_qua: bool = False,
    dang_chon: bool = False,
) -> None:
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

    _ve_nen(painter, o, di_qua, dang_chon)
    bia_o = _ve_bia(painter, o, du_lieu)

    rong_phai = 64 if du_lieu.chu_phai else 0
    rong_chi_bao = 24 if du_lieu.dang_phat else 0
    trai = bia_o.right() + SO_DO["le"]
    phai = o.right() - SO_DO["le"] - rong_phai - rong_chi_bao
    rong_chu = max(0, phai - trai)

    co_thanh = du_lieu.phan_tram is not None
    dinh_ten = o.top() + (10 if co_thanh else 12)

    painter.setFont(_font("vua", True))
    painter.setPen(QColor(MAU["nhan"] if du_lieu.dang_phat else MAU["chu"]))
    painter.drawText(
        QRect(trai, dinh_ten, rong_chu, 20),
        Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
        painter.fontMetrics().elidedText(
            du_lieu.ten, Qt.TextElideMode.ElideRight, rong_chu
        ),
    )

    painter.setFont(_font("nho"))
    painter.setPen(QColor(MAU["chu_vua"]))
    painter.drawText(
        QRect(trai, dinh_ten + 19, rong_chu, 18),
        Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
        painter.fontMetrics().elidedText(
            du_lieu.phu, Qt.TextElideMode.ElideRight, rong_chu
        ),
    )

    if co_thanh:
        thanh_y = dinh_ten + 40
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor(MAU["nen_chon"])))
        painter.drawRoundedRect(QRectF(trai, thanh_y, rong_chu, 3), 1.5, 1.5)
        rong_xong = rong_chu * max(0, min(100, du_lieu.phan_tram)) / 100.0
        if rong_xong > 0:
            painter.setBrush(QBrush(QColor(MAU["nhan"])))
            painter.drawRoundedRect(QRectF(trai, thanh_y, rong_xong, 3), 1.5, 1.5)

    if du_lieu.dang_phat:
        _ve_chi_bao_phat(painter, phai + 4, o.center().y())

    if du_lieu.chu_phai:
        painter.setFont(_font("nho"))
        painter.setPen(QColor(MAU[du_lieu.mau_chu_phai]))
        painter.drawText(
            QRect(o.right() - SO_DO["le"] - rong_phai, o.top(), rong_phai, o.height()),
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
            du_lieu.chu_phai,
        )

    painter.restore()
```

- [ ] **Bước 4: Chạy test row**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_row.py -q`
Mong đợi: PASS toàn bộ (8 test).

- [ ] **Bước 5: Cho TrackDelegate gọi row.ve_dong**

Trong `src/musicplayer/ui/track_list.py`, thay toàn bộ thân hàm `TrackDelegate.paint` bằng:

```python
    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index) -> None:
        track = index.data(VAI_TRO_TRACK)
        if track is None:
            return

        phut, giay = divmod(track.duration_sec, 60)
        # Co trang thai nam o QStyle.StateFlag, KHONG phai QStyleOptionViewItem
        # (lop do khong co StateFlag, viet nham se nem AttributeError luc ve).
        ve_dong(
            painter,
            option.rect,
            DuLieuDong(
                ten=track.title,
                phu=track.artist,
                chu_phai=f"{phut}:{giay:02d}",
                bia=self.cache.lay(track.cover_path, SO_DO["bia_nho"]),
                chu_dau=(track.title or "?")[:1].upper(),
                dang_phat=track.id == index.model().id_dang_phat(),
            ),
            di_qua=bool(option.state & QStyle.StateFlag.State_MouseOver),
            dang_chon=bool(option.state & QStyle.StateFlag.State_Selected),
        )
```

Sửa import đầu file: thêm `from musicplayer.ui.row import DuLieuDong, ve_dong`, bỏ `QBrush`, `QColor`, `QFont`, `QPainterPath`, `QRect` nếu không còn chỗ nào dùng, bỏ `MAU` nếu không còn dùng.

- [ ] **Bước 6: Chạy test track_list và sửa cái đỏ**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_track_list.py -q`

Test nào khẳng định `sizeHint` bằng 44 thì đổi thành `SO_DO["dong_cao"]` — đừng gõ cứng số mới, vì gõ cứng chính là lý do test cũ vỡ.

- [ ] **Bước 7: Chạy toàn bộ test**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/ -q`
Mong đợi: chỉ còn `test_player_bar.py` đỏ.

- [ ] **Bước 8: Commit**

```bash
git add src/musicplayer/ui/row.py src/musicplayer/ui/track_list.py tests/test_row.py tests/test_track_list.py
git commit -m "feat: mot cach ve dong dung chung cho ba man hinh"
```

---

### Task 5: Thanh phát vẽ lại

**Files:**
- Modify: `src/musicplayer/ui/player_bar.py`
- Test: `tests/test_player_bar.py`

**Interfaces:**
- Consumes: `musicplayer.ui.icons.nhan`, `musicplayer.ui.icons.font_icon`, `musicplayer.ui.theme.SO_DO`
- Produces: `PlayerBar` giữ nguyên mọi tín hiệu và mọi phương thức công khai đang có (`dat_bai`, `dat_trang_thai`, `dat_vi_tri`, `dat_thoi_luong`, `dat_am_luong`, `dat_che_do`). Chỉ đổi vỏ.

- [ ] **Bước 1: Viết test thất bại**

Thêm vào `tests/test_player_bar.py`:

```python
def test_nut_dung_bieu_tuong_khong_dung_ascii(qtbot):
    from musicplayer.ui import icons
    from musicplayer.ui.covers import BoNhoDemAnhBia
    from musicplayer.ui.player_bar import PlayerBar

    thanh = PlayerBar(BoNhoDemAnhBia(None))
    qtbot.addWidget(thanh)
    assert thanh.nut_truoc.text() == icons.nhan("truoc")
    assert thanh.nut_sau.text() == icons.nhan("sau")
    assert thanh.nut_ngau_nhien.text() == icons.nhan("ngau_nhien")


def test_nut_lap_la_bieu_tuong_chu_khong_phai_nhan_chu(qtbot):
    """lap: tat la mot nhan chu - trong nhu thong tin, khong trong nhu thu
    bam duoc. Trang thai the hien bang bieu tuong va trang thai check."""
    from musicplayer.ui import icons
    from musicplayer.ui.covers import BoNhoDemAnhBia
    from musicplayer.ui.player_bar import PlayerBar

    thanh = PlayerBar(BoNhoDemAnhBia(None))
    qtbot.addWidget(thanh)

    thanh.dat_che_do(False, "off")
    assert thanh.nut_lap.text() == icons.nhan("lap")
    assert thanh.nut_lap.isChecked() is False

    thanh.dat_che_do(False, "all")
    assert thanh.nut_lap.text() == icons.nhan("lap")
    assert thanh.nut_lap.isChecked() is True

    thanh.dat_che_do(False, "one")
    assert thanh.nut_lap.text() == icons.nhan("lap_mot")
    assert thanh.nut_lap.isChecked() is True

    assert "lặp" not in thanh.nut_lap.text()


def test_nut_phat_doi_bieu_tuong_theo_trang_thai(qtbot):
    from musicplayer.ui import icons
    from musicplayer.ui.covers import BoNhoDemAnhBia
    from musicplayer.ui.player_bar import PlayerBar

    thanh = PlayerBar(BoNhoDemAnhBia(None))
    qtbot.addWidget(thanh)
    thanh.dat_trang_thai("playing")
    assert thanh.nut_phat.text() == icons.nhan("pause")
    thanh.dat_trang_thai("paused")
    assert thanh.nut_phat.text() == icons.nhan("play")


def test_co_nut_loa(qtbot):
    from musicplayer.ui import icons
    from musicplayer.ui.covers import BoNhoDemAnhBia
    from musicplayer.ui.player_bar import PlayerBar

    thanh = PlayerBar(BoNhoDemAnhBia(None))
    qtbot.addWidget(thanh)
    assert thanh.nhan_loa.text() == icons.nhan("loa")
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_player_bar.py -q`
Mong đợi: FAIL — `nut_truoc.text()` đang là `"|<"`, và `nhan_loa` chưa tồn tại.

- [ ] **Bước 3: Sửa player_bar.py**

Thay phần tạo nút và bố cục trong `__init__`. Giữ nguyên tín hiệu và mọi phương thức khác.

```python
from musicplayer.ui.icons import font_icon, nhan as nhan_icon
from musicplayer.ui.theme import CO_CHU, SO_DO
```

Phần tạo nút:

```python
        def _nut_phang(ten_icon: str, co: int = 13) -> QPushButton:
            n = QPushButton(nhan_icon(ten_icon))
            n.setObjectName("nut_phang")
            n.setFont(font_icon(co))
            n.setCursor(Qt.CursorShape.PointingHandCursor)
            return n

        self.nut_truoc = _nut_phang("truoc")
        self.nut_phat = QPushButton(nhan_icon("play"))
        self.nut_phat.setObjectName("nut_phat")
        self.nut_phat.setFont(font_icon(12))
        self.nut_phat.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_sau = _nut_phang("sau")

        self.nut_ngau_nhien = _nut_phang("ngau_nhien", 12)
        self.nut_ngau_nhien.setCheckable(True)
        self.nut_ngau_nhien.setToolTip("Phát ngẫu nhiên")
        self.nut_lap = _nut_phang("lap", 12)
        self.nut_lap.setCheckable(True)
        self.nut_lap.setToolTip("Lặp")

        # Nhan loa la nhan chu khong bam duoc: no chi de nguoi dung nhan ra
        # thanh truot ben canh la am luong chu khong phai thanh tua thu hai.
        self.nhan_loa = QLabel(nhan_icon("loa"))
        self.nhan_loa.setFont(font_icon(12))
        self.nhan_loa.setObjectName("chu_vua")
```

Nhãn thời gian dùng cỡ nhỏ nhất:

```python
        self.nhan_vi_tri = QLabel("0:00")
        self.nhan_vi_tri.setObjectName("chu_mo")
        self.nhan_tong = QLabel("0:00")
        self.nhan_tong.setObjectName("chu_mo")
        for n in (self.nhan_vi_tri, self.nhan_tong):
            f = n.font()
            f.setPointSize(CO_CHU["rat_nho"])
            n.setFont(f)
            n.setFixedWidth(38)
        self.nhan_vi_tri.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
```

Bố cục: cụm điều khiển và thanh tua xếp dọc ở giữa, không dàn ngang một hàng như cũ.

```python
        cum_nut = QHBoxLayout()
        cum_nut.setContentsMargins(0, 0, 0, 0)
        cum_nut.setSpacing(SO_DO["le_nho"])
        cum_nut.addStretch(1)
        cum_nut.addWidget(self.nut_truoc)
        cum_nut.addWidget(self.nut_phat)
        cum_nut.addWidget(self.nut_sau)
        cum_nut.addStretch(1)

        hang_tua = QHBoxLayout()
        hang_tua.setContentsMargins(0, 0, 0, 0)
        hang_tua.setSpacing(SO_DO["le_nho"])
        hang_tua.addWidget(self.nhan_vi_tri)
        hang_tua.addWidget(self.thanh_tua, 1)
        hang_tua.addWidget(self.nhan_tong)

        cot_giua = QVBoxLayout()
        cot_giua.setContentsMargins(0, 0, 0, 0)
        cot_giua.setSpacing(2)
        cot_giua.addLayout(cum_nut)
        cot_giua.addLayout(hang_tua)

        cum_phai = QHBoxLayout()
        cum_phai.setContentsMargins(0, 0, 0, 0)
        cum_phai.setSpacing(SO_DO["le_nho"])
        cum_phai.addStretch(1)
        cum_phai.addWidget(self.nut_ngau_nhien)
        cum_phai.addWidget(self.nut_lap)
        cum_phai.addWidget(self.nhan_loa)
        cum_phai.addWidget(self.thanh_am_luong)

        hang = QHBoxLayout(self)
        hang.setContentsMargins(
            SO_DO["le"], SO_DO["le_nho"], SO_DO["le"], SO_DO["le_nho"]
        )
        hang.setSpacing(SO_DO["le"])
        hang.addWidget(self.anh_bia)
        hang.addLayout(cot_ten, 0)
        hang.addStretch(1)
        hang.addLayout(cot_giua, 4)
        hang.addStretch(1)
        hang.addLayout(cum_phai, 0)
        self.setFixedHeight(SO_DO["thanh_duoi_cao"])
```

Ảnh bìa bo góc — hiện đang là `QLabel` vuông dán sát mép:

```python
        self.anh_bia = QLabel()
        cd = SO_DO["bia_lon"]
        self.anh_bia.setFixedSize(cd, cd)
        self.anh_bia.setScaledContents(True)
```

Đổi `dat_trang_thai` và `dat_che_do`:

```python
    def dat_trang_thai(self, trang_thai: str) -> None:
        self.nut_phat.setText(
            nhan_icon("pause") if trang_thai == "playing" else nhan_icon("play")
        )

    def dat_che_do(self, shuffle: bool, repeat: str) -> None:
        self.nut_ngau_nhien.blockSignals(True)
        self.nut_ngau_nhien.setChecked(bool(shuffle))
        self.nut_ngau_nhien.blockSignals(False)

        self.nut_lap.blockSignals(True)
        self.nut_lap.setText(
            nhan_icon("lap_mot") if repeat == "one" else nhan_icon("lap")
        )
        self.nut_lap.setChecked(repeat in ("one", "all"))
        self.nut_lap.setToolTip(
            {"off": "Lặp: tắt", "one": "Lặp một bài", "all": "Lặp tất cả"}.get(
                repeat, f"Lặp: {repeat}"
            )
        )
        self.nut_lap.blockSignals(False)
```

Thêm import `Qt` nếu chưa có, và `CO_CHU`.

- [ ] **Bước 4: Chạy test player_bar**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_player_bar.py -q`
Mong đợi: PASS. Test cũ nào khẳng định `nut_lap.text() == "lặp: tắt"` thì xoá — hành vi đó cố ý bị thay, và test mới ở Bước 1 đã phủ chỗ đó.

- [ ] **Bước 5: Chạy toàn bộ test**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/ -q`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 6: Commit**

```bash
git add src/musicplayer/ui/player_bar.py tests/test_player_bar.py
git commit -m "feat: thanh phat dung bieu tuong that thay ky tu ASCII"
```

---

### Task 6: Hàng đợi tải và lỗi mã video

**Files:**
- Modify: `src/musicplayer/ui/download_panel.py`
- Modify: `src/musicplayer/cli.py`
- Test: `tests/test_download_panel.py`

**Interfaces:**
- Consumes: `musicplayer.ui.row.DuLieuDong`, `musicplayer.ui.row.ve_dong`
- Produces: `DownloadPanel` giữ nguyên `yeu_cau_thu_lai`, `yeu_cau_xoa`, `dat_muc`, `dat_tien_trinh`, và hàm `mo_ta_trang_thai`. Thêm hằng `NHAN_CHUA_BIET_TEN = "Đang lấy tên…"`.

- [ ] **Bước 1: Viết test thất bại**

Thêm vào `tests/test_download_panel.py`:

```python
def test_muc_khong_co_ten_thi_hien_dang_lay_ten(qtbot):
    """Bai them tu extension chi co ma video, chua biet ten.

    Truoc ban nay hang doi hien thang ma tho jNQXAC9IVRw - moi bai them tu
    extension deu vay.
    """
    from musicplayer.ui.download_panel import NHAN_CHUA_BIET_TEN, DownloadPanel

    bang = DownloadPanel()
    qtbot.addWidget(bang)
    bang.dat_muc([_muc(1, "jNQXAC9IVRw", video_id="jNQXAC9IVRw")])
    assert bang.ten_hien_thi(bang._muc[0]) == NHAN_CHUA_BIET_TEN


def test_muc_co_ten_that_thi_hien_ten(qtbot):
    from musicplayer.ui.download_panel import DownloadPanel

    bang = DownloadPanel()
    qtbot.addWidget(bang)
    bang.dat_muc([_muc(1, "Me at the zoo", video_id="jNQXAC9IVRw")])
    assert bang.ten_hien_thi(bang._muc[0]) == "Me at the zoo"
```

Hàm `_muc` là hàm dựng `MucHangDoi` giả — `tests/test_download_panel.py` đã có sẵn cách dựng; dùng lại đúng cách đang có trong file đó thay vì viết mới.

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_download_panel.py -q`
Mong đợi: FAIL với `ImportError: cannot import name 'NHAN_CHUA_BIET_TEN'`.

- [ ] **Bước 3: Sửa download_panel.py**

Thêm hằng và hàm, ngay dưới `mo_ta_trang_thai`:

```python
NHAN_CHUA_BIET_TEN = "Đang lấy tên…"


def ten_hien_thi(muc: MucHangDoi) -> str:
    """Bai them tu URL chi co ma video lam ten - khong phai ten that.

    Khong goi them API chi de lay ten: them mot lan goi mang co the hong, de
    doi lay vai giay hien nhan dep hon. Downloader biet ten that khi metadata
    ve, va dat_muc se hien no luc do.
    """
    if not muc.title_hint or muc.title_hint == muc.video_id:
        return NHAN_CHUA_BIET_TEN
    return muc.title_hint
```

Đưa `ten_hien_thi` thành phương thức của `DownloadPanel` gọi xuống hàm module (để test gọi được cả hai cách):

```python
    def ten_hien_thi(self, muc: MucHangDoi) -> str:
        return ten_hien_thi(muc)
```

Thay `QListWidget` bằng `QListView` + model + delegate dùng `row.ve_dong`:

```python
class _ModelHangDoi(QAbstractListModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._muc: list[MucHangDoi] = []
        self._phan_tram: dict[int, int] = {}

    def rowCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._muc)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not 0 <= index.row() < len(self._muc):
            return None
        muc = self._muc[index.row()]
        if role == VAI_TRO_MUC:
            return muc
        if role == VAI_TRO_PHAN_TRAM:
            return self._phan_tram.get(muc.id)
        if role == Qt.ItemDataRole.DisplayRole:
            return ten_hien_thi(muc)
        return None

    def dat_muc(self, danh_sach: list[MucHangDoi]) -> None:
        self.beginResetModel()
        self._muc = list(danh_sach)
        self.endResetModel()

    def dat_tien_trinh(self, muc_id: int, phan_tram: int) -> None:
        self._phan_tram[muc_id] = phan_tram
        for hang, muc in enumerate(self._muc):
            if muc.id == muc_id:
                self.dataChanged.emit(self.index(hang, 0), self.index(hang, 0))
                return


class _DelegateHangDoi(QStyledItemDelegate):
    def sizeHint(self, option, index) -> QSize:
        return QSize(0, SO_DO["dong_cao"])

    def paint(self, painter, option, index) -> None:
        muc = index.data(VAI_TRO_MUC)
        if muc is None:
            return
        phan_tram = index.data(VAI_TRO_PHAN_TRAM)
        dang_tai = muc.status == TrangThai.DANG_TAI
        ve_dong(
            painter,
            option.rect,
            DuLieuDong(
                ten=ten_hien_thi(muc),
                phu=mo_ta_trang_thai(muc, phan_tram),
                chu_dau=(ten_hien_thi(muc) or "?")[:1].upper(),
                phan_tram=phan_tram if dang_tai else None,
                mau_chu_phai="loi" if muc.status == TrangThai.THAT_BAI else "chu_mo",
            ),
            di_qua=bool(option.state & QStyle.StateFlag.State_MouseOver),
            dang_chon=bool(option.state & QStyle.StateFlag.State_Selected),
        )
```

`VAI_TRO_MUC = Qt.ItemDataRole.UserRole + 1` và `VAI_TRO_PHAN_TRAM = Qt.ItemDataRole.UserRole + 2`. Giữ `VAI_TRO_ID` nếu test cũ còn dùng.

Nút đổi sang có nền và có biểu tượng:

```python
        self.nut_thu_lai = QPushButton(nhan_icon("thu_lai") + "  Thử lại")
        self.nut_xoa = QPushButton(nhan_icon("xoa") + "  Xoá khỏi danh sách")
```

Lưu ý: ghép glyph icon với chữ thường trong cùng một `QPushButton` chỉ ra hình khi widget dùng font có cả hai. `Segoe UI` không có glyph MDL2. Nên **không ghép** — đặt icon vào `setIcon` thì phức tạp hơn, nên ở đây để nút chỉ có chữ:

```python
        self.nut_thu_lai = QPushButton("Thử lại")
        self.nut_xoa = QPushButton("Xoá khỏi danh sách")
```

`_id_dang_chon` đọc từ view mới:

```python
    def _id_dang_chon(self) -> int | None:
        index = self.danh_sach.currentIndex()
        if not index.isValid():
            return None
        muc = index.data(VAI_TRO_MUC)
        return None if muc is None else muc.id
```

- [ ] **Bước 4: Sửa cli.py cho nhãn hàng đợi**

Trong `src/musicplayer/cli.py`, hàm `xep_tu_url` đang gọi `tai_ve.them(video_id, video_id)`. Giữ nguyên lời gọi đó — `ten_hien_thi` ở Bước 3 đã nhận ra `title_hint == video_id` và hiện "Đang lấy tên…". Không sửa gì ở đây.

Xác nhận `MucHangDoi` có trường `video_id`: `grep -n "video_id" src/musicplayer/queue_store.py`. Nếu không có thì `ten_hien_thi` phải đổi điều kiện thành "title_hint trông như một mã video": đúng 11 ký tự, chỉ gồm chữ, số, gạch ngang và gạch dưới.

- [ ] **Bước 5: Chạy test download_panel**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_download_panel.py -q`
Mong đợi: PASS. Test cũ nào gọi `self.danh_sach.item(...)` (API của `QListWidget`) phải viết lại theo model mới.

- [ ] **Bước 6: Chạy toàn bộ test**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/ -q`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 7: Commit**

```bash
git add src/musicplayer/ui/download_panel.py tests/test_download_panel.py
git commit -m "feat: hang doi tai dung cach ve chung, het hien ma video tho"
```

---

### Task 7: Tìm nhạc thành một trang

**Files:**
- Create: `src/musicplayer/ui/search_page.py`
- Delete: `src/musicplayer/ui/search_dialog.py`
- Modify: `src/musicplayer/ui/main_window.py`
- Create: `tests/test_search_page.py`
- Delete: `tests/test_search_dialog.py`

**Interfaces:**
- Consumes: `musicplayer.ui.row.DuLieuDong`, `ve_dong`
- Produces: `SearchPage(library, tao_source=None, xep_hang=None, parent=None)` với tín hiệu `da_xep_hang = Signal()` và `yeu_cau_tim = Signal(str)`; giữ nguyên `YouTubeWorker` và `_tao_source_that` chuyển sang file mới

- [ ] **Bước 1: Tạo file mới từ file cũ**

```bash
git mv src/musicplayer/ui/search_dialog.py src/musicplayer/ui/search_page.py
git mv tests/test_search_dialog.py tests/test_search_page.py
```

Giữ `_tao_source_that` và `YouTubeWorker` nguyên vẹn — phần luồng và worker không đổi, chỉ đổi vỏ.

- [ ] **Bước 2: Viết test thất bại**

Sửa `tests/test_search_page.py`: đổi mọi `SearchDialog` thành `SearchPage`, đổi import. Thêm:

```python
def test_la_widget_khong_phai_hop_thoai(qtbot, library):
    """Hop thoai duoc Windows cap cho mot thanh tieu de rieng - hai lop chrome
    long nhau. Trang thi khong."""
    from PySide6.QtWidgets import QDialog, QWidget

    from musicplayer.ui.search_page import SearchPage

    trang = SearchPage(library, tao_source=lambda: None)
    qtbot.addWidget(trang)
    assert isinstance(trang, QWidget)
    assert not isinstance(trang, QDialog)
```

- [ ] **Bước 3: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_search_page.py -q`
Mong đợi: FAIL với `ImportError: cannot import name 'SearchPage'`.

- [ ] **Bước 4: Đổi SearchDialog thành SearchPage**

Trong `src/musicplayer/ui/search_page.py`:

- Đổi `class SearchDialog(QDialog)` thành `class SearchPage(QWidget)`
- Xoá `self.setWindowTitle("Thêm nhạc")` và `self.resize(520, 420)`
- Đổi `QVBoxLayout(self)` giữ nguyên, nhưng `setContentsMargins(0, 0, 0, 0)`
- Xoá `closeEvent`; thay bằng phương thức `dung()` gọi từ `MainWindow.closeEvent`:

```python
    def dung(self) -> None:
        """Dung luong worker. Goi tu MainWindow luc dong app.

        Truoc day viec nay nam trong closeEvent cua hop thoai. Trang khong co
        closeEvent rieng nen cua so chinh phai goi thay.
        """
        self.luong.quit()
        self.luong.wait(2000)
```

- Đổi `QListWidget` kết quả thành `QListView` + model + delegate giống Task 6, với `DuLieuDong(ten=r.title, phu=r.channel, chu_phai=f"{phut}:{giay:02d}")`
- Đổi `self.nut_tai` thành nút chính: `self.nut_tai.setObjectName("nut_chinh")`
- Đổi `self.nut_tim` thành nút chính phụ, hoặc bỏ hẳn vì `returnPressed` đã chạy — giữ lại, đặt `setObjectName("nut_chinh")`

- [ ] **Bước 5: Nối vào MainWindow**

Trong `src/musicplayer/ui/main_window.py`:

```python
        self.trang_tim = SearchPage(
            library, xep_hang=None
        )
        self.chong.addWidget(self.danh_sach)
        self.chong.addWidget(self.bang_tai)
        self.chong.addWidget(self.trang_tim)
```

`_on_them_nhac` đổi từ mở hộp thoại thành chuyển trang:

```python
    def _on_them_nhac(self) -> None:
        self.muc_hien_tai = "tim"
        self.chong.setCurrentWidget(self.trang_tim)
        self._cap_nhat_hien_o_loc()
        self.trang_tim.o_tim.setFocus()
```

Ẩn ô lọc khi không ở trang danh sách:

```python
    def _cap_nhat_hien_o_loc(self) -> None:
        """O loc chi co nghia o trang danh sach bai.

        Truoc ban nay no van hien o trang Dang tai, noi no khong lam gi ca.
        """
        self.o_tim.setVisible(self.muc_hien_tai in ("tat_ca", "gan_day"))
```

Gọi `_cap_nhat_hien_o_loc()` ở cuối `_on_doi_sidebar` và trong `__init__`.

`closeEvent` gọi thêm `self.trang_tim.dung()`.

- [ ] **Bước 6: Viết test cho ô lọc**

Thêm vào `tests/test_main_window.py`:

```python
def test_o_loc_an_o_trang_dang_tai(cua_so):
    """O loc chi co nghia o trang danh sach bai."""
    cua_so.show()
    cua_so._chon_muc("tat_ca")
    assert cua_so.o_tim.isVisible()
    cua_so._chon_muc("dang_tai")
    assert not cua_so.o_tim.isVisible()
```

Tên phương thức chọn mục: đọc `main_window.py` xem tên thật là gì (`_on_doi_sidebar` nhận `QListWidgetItem`), rồi gọi đúng cách file đó đang dùng — nếu không có phương thức chọn theo khoá thì thêm một phương thức `_chon_muc(khoa: str)` và cho `_on_doi_sidebar` gọi xuống nó.

- [ ] **Bước 7: Chạy toàn bộ test**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/ -q`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 8: Commit**

```bash
git add -A src/musicplayer/ui tests/
git commit -m "feat: tim nhac thanh mot trang, bo hop thoai co chrome rieng"
```

---

### Task 8: Trạng thái rỗng

**Files:**
- Create: `src/musicplayer/ui/empty_state.py`
- Modify: `src/musicplayer/ui/main_window.py`
- Modify: `src/musicplayer/ui/download_panel.py`
- Modify: `src/musicplayer/ui/search_page.py`
- Test: `tests/test_empty_state.py`

**Interfaces:**
- Consumes: `musicplayer.ui.logo.pixmap_logo`, `musicplayer.ui.theme`
- Produces: `TrangThaiRong(tieu_de: str, phu: str = "", nhan_nut: str = "", co_logo: bool = False, parent=None)` với tín hiệu `da_bam = Signal()` và phương thức `dat_chu(tieu_de: str, phu: str = "") -> None`

- [ ] **Bước 1: Viết test thất bại**

Tạo `tests/test_empty_state.py`:

```python
from musicplayer.ui.empty_state import TrangThaiRong


def test_hien_tieu_de_va_phu(qtbot):
    w = TrangThaiRong("Chưa có bài nào", "Thêm bài đầu tiên")
    qtbot.addWidget(w)
    assert w.nhan_tieu_de.text() == "Chưa có bài nào"
    assert w.nhan_phu.text() == "Thêm bài đầu tiên"


def test_khong_co_nhan_nut_thi_an_nut(qtbot):
    w = TrangThaiRong("Trống")
    qtbot.addWidget(w)
    w.show()
    assert not w.nut.isVisible()


def test_co_nhan_nut_thi_bam_duoc(qtbot):
    w = TrangThaiRong("Chưa có bài nào", nhan_nut="Thêm nhạc")
    qtbot.addWidget(w)
    w.show()
    assert w.nut.isVisible()
    with qtbot.waitSignal(w.da_bam, timeout=1000):
        w.nut.click()


def test_doi_chu_duoc_sau_khi_tao(qtbot):
    """Dong bao loc khong khop phai nhac lai chu nguoi dung vua go."""
    w = TrangThaiRong("Trống")
    qtbot.addWidget(w)
    w.dat_chu("Không có bài nào khớp 'abc'", "Thử chữ khác")
    assert "abc" in w.nhan_tieu_de.text()
    assert w.nhan_phu.text() == "Thử chữ khác"


def test_co_logo_thi_ve_ra_hinh(qtbot):
    w = TrangThaiRong("Chưa có bài nào", co_logo=True)
    qtbot.addWidget(w)
    assert w.nhan_logo.pixmap() is not None
    assert not w.nhan_logo.pixmap().isNull()
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_empty_state.py -q`
Mong đợi: FAIL với `ModuleNotFoundError: No module named 'musicplayer.ui.empty_state'`.

- [ ] **Bước 3: Viết empty_state.py**

```python
"""Trang thai rong.

Truoc ban nay khong cho nao co: mo "Them nhac" ra la mot o den rong co vien,
trong nhu hong chu khong trong nhu dang cho go.
"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget

from musicplayer.ui.logo import pixmap_logo
from musicplayer.ui.theme import CO_CHU, SO_DO


class TrangThaiRong(QWidget):
    da_bam = Signal()

    def __init__(
        self,
        tieu_de: str,
        phu: str = "",
        nhan_nut: str = "",
        co_logo: bool = False,
        parent=None,
    ):
        super().__init__(parent)

        self.nhan_logo = QLabel()
        self.nhan_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if co_logo:
            self.nhan_logo.setPixmap(pixmap_logo(64))
        self.nhan_logo.setVisible(co_logo)

        self.nhan_tieu_de = QLabel(tieu_de)
        self.nhan_tieu_de.setObjectName("rong_tieu_de")
        self.nhan_tieu_de.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.nhan_phu = QLabel(phu)
        self.nhan_phu.setObjectName("chu_mo")
        self.nhan_phu.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.nhan_phu.setVisible(bool(phu))

        self.nut = QPushButton(nhan_nut)
        self.nut.setObjectName("nut_chinh")
        self.nut.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut.clicked.connect(self.da_bam)
        self.nut.setVisible(bool(nhan_nut))

        goc = QVBoxLayout(self)
        goc.setContentsMargins(SO_DO["le_lon"], SO_DO["le_lon"], SO_DO["le_lon"], SO_DO["le_lon"])
        goc.setSpacing(SO_DO["le"])
        goc.addStretch(1)
        goc.addWidget(self.nhan_logo)
        goc.addWidget(self.nhan_tieu_de)
        goc.addWidget(self.nhan_phu)
        goc.addWidget(self.nut, 0, Qt.AlignmentFlag.AlignCenter)
        goc.addStretch(1)

    def dat_chu(self, tieu_de: str, phu: str = "") -> None:
        self.nhan_tieu_de.setText(tieu_de)
        self.nhan_phu.setText(phu)
        self.nhan_phu.setVisible(bool(phu))
```

- [ ] **Bước 4: Chạy test empty_state**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_empty_state.py -q`
Mong đợi: PASS toàn bộ (5 test).

- [ ] **Bước 5: Cắm vào bốn chỗ còn lại**

Mỗi chỗ dùng một `QStackedWidget` nhỏ: trang 0 là danh sách, trang 1 là `TrangThaiRong`; đổi trang khi số dòng bằng 0.

Trong `main_window.py`, bọc `self.danh_sach`:

```python
        self.rong_thu_vien = TrangThaiRong(
            "Chưa có bài nào",
            "Thêm bài đầu tiên từ YouTube",
            nhan_nut="Thêm nhạc",
            co_logo=True,
        )
        self.rong_thu_vien.da_bam.connect(self._on_them_nhac)
        self.chong_danh_sach = QStackedWidget()
        self.chong_danh_sach.addWidget(self.danh_sach)
        self.chong_danh_sach.addWidget(self.rong_thu_vien)
```

Và sau mỗi lần `dat_tracks`:

```python
    def _cap_nhat_rong(self, so_bai: int, chu_loc: str) -> None:
        if so_bai:
            self.chong_danh_sach.setCurrentWidget(self.danh_sach)
            return
        if chu_loc:
            self.rong_thu_vien.dat_chu(
                f"Không có bài nào khớp “{chu_loc}”", "Thử chữ khác"
            )
            self.rong_thu_vien.nut.setVisible(False)
        else:
            self.rong_thu_vien.dat_chu(
                "Chưa có bài nào", "Thêm bài đầu tiên từ YouTube"
            )
            self.rong_thu_vien.nut.setVisible(True)
        self.chong_danh_sach.setCurrentWidget(self.rong_thu_vien)
```

Trong `download_panel.py`, thay `self.nhan_trong` bằng:

```python
        self.rong = TrangThaiRong(
            "Hàng đợi trống", "Bài bạn thêm sẽ hiện ở đây"
        )
```

Trong `search_page.py`, hai trạng thái:

```python
        self.rong = TrangThaiRong(
            "Gõ tên bài hát rồi Enter", "Kết quả sẽ hiện ở đây"
        )
```

và khi tìm xong mà không có kết quả thì `self.rong.dat_chu("Không tìm thấy kết quả nào", "Thử từ khoá khác")`.

- [ ] **Bước 6: Chạy toàn bộ test**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/ -q`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 7: Commit**

```bash
git add -A src/musicplayer/ui tests/
git commit -m "feat: trang thai rong o nam cho truoc day la o den"
```

---

### Task 9: Đổi tên thành Mousike

**Files:**
- Modify: `src/musicplayer/paths.py`
- Modify: `src/musicplayer/cli.py`
- Modify: `src/musicplayer/ui/main_window.py`
- Modify: `extension/manifest.json`
- Modify: `musicplayer.spec`, `scripts/build.py`, `scripts/check_build.py`
- Test: `tests/test_paths.py`

**Interfaces:**
- Consumes: `musicplayer.ui.logo.icon_app`, `luu_ico`
- Produces: `TEN_APP = "Mousike"` và `TEN_CU = "MusicPlayer"` trong `musicplayer.paths`

- [ ] **Bước 1: Viết test thất bại**

Thêm vào `tests/test_paths.py`:

```python
def test_dung_thu_muc_Mousike_trong_appdata(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    paths = resolve_paths(tmp_path / "khong-co-data")
    assert paths.data_dir == tmp_path / "Mousike"


def test_di_tru_thu_muc_cu_sang_ten_moi(tmp_path, monkeypatch):
    """Ai dang chay che do cai dat se mat thu vien neu khong co buoc nay."""
    cu = tmp_path / "MusicPlayer"
    (cu / "logs").mkdir(parents=True)
    (cu / "db.sqlite3").write_bytes(b"du lieu cu")
    monkeypatch.setenv("APPDATA", str(tmp_path))

    paths = resolve_paths(tmp_path / "khong-co-data")

    assert paths.data_dir == tmp_path / "Mousike"
    assert (tmp_path / "Mousike" / "db.sqlite3").read_bytes() == b"du lieu cu"
    assert not cu.exists()


def test_da_co_thu_muc_moi_thi_khong_dong_vao_cai_cu(tmp_path, monkeypatch):
    """Di tru chi chay mot lan. Co ca hai thi ban moi thang, ban cu de nguyen."""
    (tmp_path / "MusicPlayer").mkdir()
    (tmp_path / "MusicPlayer" / "db.sqlite3").write_bytes(b"cu")
    (tmp_path / "Mousike").mkdir()
    (tmp_path / "Mousike" / "db.sqlite3").write_bytes(b"moi")
    monkeypatch.setenv("APPDATA", str(tmp_path))

    paths = resolve_paths(tmp_path / "khong-co-data")

    assert (paths.data_dir / "db.sqlite3").read_bytes() == b"moi"
    assert (tmp_path / "MusicPlayer").exists()
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_paths.py -q`
Mong đợi: FAIL — hiện `data_dir` là `.../MusicPlayer`.

- [ ] **Bước 3: Sửa paths.py**

```python
TEN_APP = "Mousike"
TEN_CU = "MusicPlayer"


def _di_tru_thu_muc_cu(appdata: Path) -> None:
    """Doi ten %APPDATA%\\MusicPlayer thanh %APPDATA%\\Mousike.

    Khong co buoc nay thi ai dang chay che do cai dat se mo app len thay thu
    vien trong - du lieu van con, chi la app khong con nhin vao do nua.

    Co ca hai thi khong dong vao ban cu: ban moi la ban dang dung.
    """
    cu, moi = appdata / TEN_CU, appdata / TEN_APP
    if moi.exists() or not cu.is_dir():
        return
    try:
        cu.rename(moi)
    except OSError:
        pass
```

Trong `resolve_paths`, nhánh không portable:

```python
    else:
        appdata = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
        _di_tru_thu_muc_cu(appdata)
        data_dir = appdata / TEN_APP
        paths = AppPaths(data_dir=data_dir, music_dir=data_dir / "music")
```

- [ ] **Bước 4: Đổi mọi chuỗi hiển thị**

| File | Đổi |
|---|---|
| `src/musicplayer/ui/main_window.py` | `setWindowTitle("MusicPlayer")` → `setWindowTitle("Mousike")`; thêm `self.setWindowIcon(icon_app())` |
| `src/musicplayer/cli.py` (3 chỗ) | `"MusicPlayer"` trong `khay.showMessage` → `"Mousike"` |
| `src/musicplayer/ui/tray.py` | đã đổi ở Task 3 |
| `extension/manifest.json` | `"name": "Mousike - Thêm vào thư viện"`, `"description": "Thêm video YouTube đang xem vào thư viện Mousike."` |

Không đổi `HEADER_TOKEN = "X-MusicPlayer-Token"` trong `local_server.py`.

- [ ] **Bước 5: Đổi tên exe và thư mục build**

`musicplayer.spec`: `name="Mousike"` ở cả `EXE` và `COLLECT`; thêm icon:

```python
from musicplayer.ui.logo import luu_ico  # KHONG lam duoc: spec chay truoc khi
# co QApplication. Sinh .ico o scripts/build.py roi tro toi day.

exe = EXE(
    ...
    name="Mousike",
    console=False,
    icon=str(GOC / "build" / "mousike.ico"),
)
```

`scripts/build.py`: sinh `.ico` trước khi gọi PyInstaller.

```python
def sinh_icon() -> bool:
    """Sinh build/mousike.ico. Phai co QApplication nen khong lam trong .spec."""
    ma = (
        "from PySide6.QtWidgets import QApplication;"
        "app = QApplication([]);"
        "import sys; sys.path.insert(0, r'" + str(GOC / "src") + "');"
        "from musicplayer.ui.logo import luu_ico;"
        "print(luu_ico(r'" + str(GOC / "build" / "mousike.ico") + "'))"
    )
    return chay([sys.executable, "-c", ma], "Sinh icon exe")
```

Gọi `sinh_icon()` sau bước vá nodriver và **trước** khi xoá `build/` — hoặc tạo lại `build/` sau khi xoá. Thứ tự đúng: xoá `build/` và `dist/` trước, rồi `sinh_icon()`, rồi PyInstaller.

Đổi mọi `"MusicPlayer.exe"` và `dist / "MusicPlayer"` trong `scripts/build.py` và `scripts/check_build.py` thành `Mousike`.

- [ ] **Bước 6: Chạy toàn bộ test**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/ -q`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 7: Build lại và kiểm**

```bash
./.venv/Scripts/python.exe scripts/build.py
./.venv/Scripts/python.exe scripts/check_build.py
```

Mong đợi: dòng cuối in `DU MANH`, và `dist/Mousike/Mousike.exe` tồn tại.

- [ ] **Bước 8: Chạy thật và chụp ba màn hình**

Mở `dist/Mousike/Mousike.exe`, chụp màn danh sách bài, màn Đang tải, màn Tìm nhạc. Đặt cạnh nhau — tiêu chí thành công của spec là ba cái trông như một sản phẩm.

- [ ] **Bước 9: Commit**

```bash
git add -A
git commit -m "feat: doi ten san pham thanh Mousike, icon exe, di tru APPDATA"
```

---

## Tự soát kế hoạch

**Phủ spec.** Mục 5 → Task 1. Mục 6 → Task 2. Mục 7.1 → Task 4. Mục 7.2 → Task 7. Mục 7.3 → Task 5. Mục 8 → Task 8. Mục 9 → Task 3 và Task 9. Mục 10 → Task 6 (mã video) và Task 7 (ô lọc). Mục 11 → test nằm rải trong từng task. Không còn mục nào không có task.

**Chỗ trống.** Không có "TBD" hay "xử lý lỗi cho phù hợp". Hai chỗ bảo người thực hiện đọc file trước khi sửa (`_muc` trong Task 6 Bước 1, tên phương thức chọn mục trong Task 7 Bước 6) là cố ý — kế hoạch không được bịa ra tên hàm chưa kiểm chứng trong file mình chưa đọc hết.

**Nhất quán kiểu.** `DuLieuDong` định nghĩa ở Task 4 và dùng nguyên tên trường đó ở Task 6 và Task 7. `nhan()` của `icons.py` định nghĩa ở Task 2, import dưới bí danh `nhan_icon` ở Task 5 và Task 6 để không đè lên biến `nhan` vốn hay dùng làm tên nhãn trong dự án này.

**Một mâu thuẫn đã sửa.** Task 6 Bước 3 ban đầu ghép glyph MDL2 với chữ thường trong một `QPushButton`; `Segoe UI` không có glyph MDL2 nên sẽ ra ô vuông. Đã đổi thành nút chỉ có chữ.


---

## Thực tế khác kế hoạch ở đâu

Ghi lại để lần sau đỡ vấp, không phải để biện minh.

**Kế hoạch thiếu hẳn một task: dựng lại thanh bên.** QSS mới đổi selector từ
`QListWidget#sidebar` sang `QWidget#sidebar` + `QPushButton#muc_sidebar`, nhưng
không task nào dựng widget khớp với selector đó. Hậu quả: sau Task 1 thanh bên
mất sạch kiểu dáng, và chỉ lộ ra khi chụp ảnh. Đã thêm `ui/sidebar.py` vào
Task 7.

**Task 8 phải làm trước Task 7.** `SearchPage` cần `TrangThaiRong`, nên làm
theo thứ tự trong kế hoạch sẽ phải viết tạm một trạng thái rỗng rồi thay.

**Sáu lỗi chỉ lộ khi chạy thật, không test nào bắt được:**

1. **QSS đè lên `setFont`.** Chữ trong nút vẫn đúng là glyph MDL2 nhưng luật
   `QWidget { font-family: "Segoe UI" }` đè lên font đặt bằng `setFont`, nên
   glyph vùng dùng riêng vẽ ra ô vuông rỗng. Mọi test của Task 5 đều xanh vì
   chúng so `text()` với `icons.nhan()` ở cả hai vế — mà `text()` thì đúng.
   Sửa: font biểu tượng đi qua QSS.
2. **`QLabel` con tô nền đè lên nền nút.** Luật `QWidget` đặt
   `background-color` cho mọi widget kể cả `QLabel`, nên nhãn trong nút thanh
   bên vẽ một ô tối hình chữ nhật quanh chữ. Sửa: `QLabel` trong suốt.
3. **`max-width` của QSS áp lên vùng nội dung, không lên widget.** Nút phát ra
   62×52 thay vì 38×38 vì `padding` của luật `QPushButton` chung cộng thêm
   vào, và bo góc 19px trên hộp đó thành hình chữ nhật bo tròn.
4. **`SearchPage` dựng `YouTubeSource` ngay trong `__init__`** nên cửa sổ chính
   gọi mạng lúc mở. Cả bộ test dừng 94 giây rồi đỏ hàng loạt với
   `google.auth.exceptions`. Sửa: nguồn dựng ở lần tìm đầu tiên, trên luồng nền.
5. **Luồng tìm dựng ngay trong `__init__`** nên mỗi cửa sổ để lại một `QThread`
   không ai dừng; một test dựng hai `MainWindow` treo vĩnh viễn. Sửa: luồng
   cũng dựng muộn.
6. **Import nạp muộn trong thân hàm là điểm mù của cả bộ test.**
   `cli.py` giữ `from musicplayer.ui.search_dialog import _tao_source_that`
   trong thân `command_gui`. 447 test xanh, mà bản đóng gói sập ngay khi mở với
   `No module named 'musicplayer.ui.search_dialog'`. Đã thêm
   `tests/test_import_hop_le.py` quét `ast` mọi import trong `src/` và khẳng
   định mô đun tồn tại — 89 import được canh.

**Một phép canh từng chết mà không ai biết.** `test_moi_ma_deu_co_trong_font`
hỏi `QFontDatabase`, nhưng nhiều module test đặt `QT_QPA_PLATFORM=offscreen`
lúc import và pytest import mọi module lúc thu thập — nên cả bộ test chạy
offscreen, nơi `QFontDatabase` trả về 0 họ chữ. Chạy riêng file đó thì test
chạy và đạt; chạy cả bộ thì nó bị bỏ qua im lặng. Sửa: đọc thẳng
`segmdl2.ttf` bằng `QRawFont`.

**Bề rộng tối thiểu của cửa sổ tăng lên 719px** sau khi thanh bên rộng thêm
30px, làm mất khả năng snap nửa màn hình 1366. Dựng lại thanh phát kéo nó
xuống dưới 683px. Có test canh.
