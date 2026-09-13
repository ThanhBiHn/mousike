# Kế hoạch 2b-2: Khay hệ thống và phím media

> **Dành cho worker tự động:** SUB-SKILL BẮT BUỘC: dùng superpowers:subagent-driven-development (khuyến nghị) hoặc superpowers:executing-plans để làm theo từng task. Các bước dùng cú pháp checkbox (`- [ ]`) để theo dõi.

**Mục tiêu:** App chạy nền dưới khay hệ thống — bấm X thì cửa sổ ẩn đi chứ nhạc vẫn phát, và điều khiển được bằng phím media trên bàn phím kể cả khi cửa sổ đang ẩn.

**Kiến trúc:** Hai khối mới (`TrayIcon`, `MediaHotkeys`) đặt cạnh `MainWindow`, cả ba đều chỉ gọi xuống `Playback` của 2a. `MediaHotkeys` tách làm hai tầng: một hàm ánh xạ thuần test được đầy đủ, và một lớp vỏ mỏng bắt sự kiện native của Windows.

**Tech Stack:** Python 3.14, PySide6 6.11.2, ctypes (user32), pytest, pytest-qt

**Spec:** `docs/superpowers/specs/2026-09-13-khay-va-phim-media-design.md`

## Ràng buộc toàn cục

- Python 3.14.x. Gọi bằng `./.venv/Scripts/python.exe` — `python` không có trên PATH máy này.
- Chạy test bằng `./.venv/Scripts/python.exe -m pytest`. Test widget cần `QT_QPA_PLATFORM=offscreen`.
- **Giao diện chỉ được gọi `Playback`.** Không gọi `playback.player.*` hay `playback.queue.*` để thay đổi trạng thái.
- **Widget phát tín hiệu, tầng nối mới quyết định gọi xuống đâu.** Đúng khuôn `PlayerBar` ở 2b-1. Không cho widget cầm thẳng `Playback`.
- **Thứ tự kế thừa của `MediaHotkeys`: `QObject` phải đứng TRƯỚC** `QAbstractNativeEventFilter`. Viết ngược lại sẽ ném `RuntimeError: Signal source has been deleted` ngay khi phát tín hiệu đầu tiên. Đã kiểm chứng cả hai thứ tự.
- Tín hiệu mang số mili giây phải khai báo `Signal("qlonglong")`. `Signal(int)` và `Signal("qint64")` đều bị PySide6 từ chối.
- **Worker và bộ lọc native không được chạm database.** Kết nối SQLite bị ràng vào luồng tạo ra nó.
- Bảng màu chỉ được khai báo ở `theme.py`. Không hardcode mã màu ở chỗ nào khác.
- **Cảnh báo về heredoc:** khi viết file bằng `cat <<'EOF'` trong bash, dấu gạch ngược đôi bị nuốt mất một cái. Với file có dấu gạch ngược hoặc nháy, dùng công cụ ghi file thay vì heredoc.

## Cấu trúc file

| File | Trách nhiệm |
|---|---|
| `src/musicplayer/ui/geometry.py` | Lưu và khôi phục hình học cửa sổ |
| `src/musicplayer/ui/tray.py` | `TrayIcon` và hàm vẽ icon |
| `src/musicplayer/ui/hotkeys.py` | `MediaHotkeys` và ánh xạ mã phím |
| `src/musicplayer/config.py` | Sửa: `save_config`, hai khoá mới |
| `src/musicplayer/ui/main_window.py` | Sửa: `closeEvent`, khôi phục hình học |
| `src/musicplayer/cli.py` | Sửa: nối khay và phím media vào lệnh `gui` |

---

### Task 1: Cấu hình và hình học cửa sổ

Kế hoạch này không có task kiểm chứng môi trường như ba kế hoạch trước — bốn giả định rủi ro nhất đã dò xong trước khi viết spec (khay dùng được, `RegisterHotKey` đăng ký được, Qt bơm sự kiện native vào bộ lọc, `hide()` đủ để gỡ khỏi thanh tác vụ).

**Files:**
- Create: `src/musicplayer/ui/geometry.py`
- Modify: `src/musicplayer/config.py`
- Test: `tests/test_geometry.py`

**Interfaces:**
- Consumes: `musicplayer.paths.AppPaths`
- Produces: `luu_hinh_hoc(cua_so) -> str` và `khoi_phuc_hinh_hoc(cua_so, chuoi: str | None) -> bool` trong `ui/geometry.py`; `save_config(paths: AppPaths, config: dict) -> None` trong `config.py`; hai khoá mới trong `DEFAULTS`: `global_media_keys` (mặc định `True`) và `da_bao_thu_gon_khay` (mặc định `False`)

- [ ] **Bước 1: Viết test thất bại**

Tạo `tests/test_geometry.py`:

```python
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PySide6.QtWidgets import QMainWindow  # noqa: E402

from musicplayer.config import DEFAULTS, load_config, save_config  # noqa: E402
from musicplayer.paths import resolve_paths  # noqa: E402
from musicplayer.ui.geometry import khoi_phuc_hinh_hoc, luu_hinh_hoc  # noqa: E402


@pytest.fixture
def cua_so(qtbot):
    w = QMainWindow()
    qtbot.addWidget(w)
    return w


def test_luu_ra_chuoi_khong_rong(cua_so):
    cua_so.resize(800, 500)
    assert luu_hinh_hoc(cua_so)


def test_luu_roi_khoi_phuc_ra_dung_kich_thuoc(qtbot, cua_so):
    cua_so.resize(820, 540)
    chuoi = luu_hinh_hoc(cua_so)

    khac = QMainWindow()
    qtbot.addWidget(khac)
    assert khoi_phuc_hinh_hoc(khac, chuoi) is True
    assert khac.size().width() == 820
    assert khac.size().height() == 540


def test_chuoi_rong_thi_bao_that_bai(cua_so):
    assert khoi_phuc_hinh_hoc(cua_so, None) is False
    assert khoi_phuc_hinh_hoc(cua_so, "") is False


def test_chuoi_hong_khong_lam_sap(cua_so):
    """Nguoi dung co the sua tay database, hoac chuoi duoc luu tu mot cau hinh
    man hinh khac."""
    assert khoi_phuc_hinh_hoc(cua_so, "khong-phai-base64-@@@") is False
    assert khoi_phuc_hinh_hoc(cua_so, "YWJjZA==") is False


def test_config_co_hai_khoa_moi():
    assert DEFAULTS["global_media_keys"] is True
    assert DEFAULTS["da_bao_thu_gon_khay"] is False


def test_ghi_config_roi_doc_lai(tmp_path):
    (tmp_path / "data").mkdir()
    paths = resolve_paths(tmp_path)
    config = load_config(paths)
    config["da_bao_thu_gon_khay"] = True
    save_config(paths, config)
    assert load_config(paths)["da_bao_thu_gon_khay"] is True


def test_ghi_config_khong_lam_mat_khoa_khac(tmp_path):
    (tmp_path / "data").mkdir()
    paths = resolve_paths(tmp_path)
    config = load_config(paths)
    config["youtube_api_key"] = "khoa-cua-toi"
    save_config(paths, config)

    config2 = load_config(paths)
    config2["global_media_keys"] = False
    save_config(paths, config2)

    cuoi = load_config(paths)
    assert cuoi["youtube_api_key"] == "khoa-cua-toi"
    assert cuoi["global_media_keys"] is False
    assert cuoi["player_clients"] == DEFAULTS["player_clients"]
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_geometry.py -v`
Mong đợi: FAIL với `ModuleNotFoundError: No module named 'musicplayer.ui.geometry'`

- [ ] **Bước 3: Thêm hai khoá và save_config**

Trong `src/musicplayer/config.py`, thêm hai dòng vào `DEFAULTS` (giữ nguyên các khoá đã có):

```python
    # RegisterHotKey chiem phim media doc quyen toan may: khi app nay chay,
    # bam play/pause se khong toi duoc Spotify hay trinh duyet nua. Dat false
    # roi mo lai app la tra phim ve cho cac app khac.
    "global_media_keys": True,
    "da_bao_thu_gon_khay": False,
```

Và thêm hàm này vào cuối file:

```python
def save_config(paths: AppPaths, config: dict) -> None:
    paths.config_path.write_text(
        json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8"
    )
```

- [ ] **Bước 4: Viết geometry.py**

Tạo `src/musicplayer/ui/geometry.py`:

```python
import base64
import binascii

from PySide6.QtCore import QByteArray


def luu_hinh_hoc(cua_so) -> str:
    """Tra ve hinh hoc cua so dang chuoi base64.

    Dung QWidget.saveGeometry chu khong tu ghi "x,y,w,h": no con giu trang
    thai phong to va xu ly dung truong hop nhieu man hinh.
    """
    return base64.b64encode(bytes(cua_so.saveGeometry())).decode("ascii")


def khoi_phuc_hinh_hoc(cua_so, chuoi: str | None) -> bool:
    """Khoi phuc hinh hoc. Tra False neu chuoi rong hoac hong.

    Chuoi hong khong duoc lam sap app: nguoi dung co the sua tay database,
    hoac chuoi duoc luu tu mot cau hinh man hinh khac.
    """
    if not chuoi:
        return False
    try:
        tho = base64.b64decode(chuoi, validate=True)
    except (binascii.Error, ValueError):
        return False
    return bool(cua_so.restoreGeometry(QByteArray(tho)))
```

- [ ] **Bước 5: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_geometry.py -v`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 6: Commit**

```bash
git add src/musicplayer/ui/geometry.py src/musicplayer/config.py tests/test_geometry.py
git commit -m "feat: luu hinh hoc cua so va ghi duoc config"
```

---

### Task 2: Icon khay hệ thống

**Files:**
- Create: `src/musicplayer/ui/tray.py`
- Test: `tests/test_tray.py`

**Interfaces:**
- Consumes: `musicplayer.ui.theme.MAU`, `musicplayer.library.Track`
- Produces: `ve_icon(kich_thuoc: int = 64) -> QIcon`; lớp `TrayIcon(QSystemTrayIcon)` với các tín hiệu `yeu_cau_phat_dung()`, `yeu_cau_bai_sau()`, `yeu_cau_bai_truoc()`, `yeu_cau_hien_cua_so()`, `yeu_cau_thoat()`; các hàm `cap_nhat_bai(track) -> None`, `cap_nhat_trang_thai(trang_thai: str) -> None`; các thuộc tính `hanh_dong_phat`, `hanh_dong_sau`, `hanh_dong_truoc`, `hanh_dong_hien`, `hanh_dong_thoat`

- [ ] **Bước 1: Viết test thất bại**

Tạo `tests/test_tray.py`:

```python
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PySide6.QtWidgets import QSystemTrayIcon  # noqa: E402

from musicplayer.library import Track  # noqa: E402
from musicplayer.ui.tray import TrayIcon, ve_icon  # noqa: E402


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
def khay(qtbot):
    t = TrayIcon()
    yield t
    t.hide()


def test_icon_ve_ra_khong_rong():
    icon = ve_icon()
    assert icon.isNull() is False


def test_icon_co_kich_thuoc_dung():
    icon = ve_icon(32)
    assert icon.pixmap(32, 32).width() == 32


def test_khay_co_icon(khay):
    assert khay.icon().isNull() is False


def test_tooltip_mac_dinh_khi_chua_phat_gi(khay):
    assert khay.toolTip() == "MusicPlayer"


def test_tooltip_doi_theo_bai(khay):
    khay.cap_nhat_bai(make_track())
    assert "Noi nay co anh" in khay.toolTip()
    assert "Son Tung M-TP" in khay.toolTip()


def test_tooltip_ve_mac_dinh_khi_khong_con_bai(khay):
    khay.cap_nhat_bai(make_track())
    khay.cap_nhat_bai(None)
    assert khay.toolTip() == "MusicPlayer"


def test_nhan_nut_phat_doi_theo_trang_thai(khay):
    khay.cap_nhat_trang_thai("playing")
    dang_phat = khay.hanh_dong_phat.text()
    khay.cap_nhat_trang_thai("paused")
    assert khay.hanh_dong_phat.text() != dang_phat


def test_menu_co_du_nam_muc(khay):
    assert len(khay.contextMenu().actions()) >= 5


def test_bam_phat_trong_menu_phat_tin_hieu(khay, qtbot):
    with qtbot.waitSignal(khay.yeu_cau_phat_dung, timeout=1000):
        khay.hanh_dong_phat.trigger()


def test_bam_bai_sau_va_bai_truoc(khay, qtbot):
    with qtbot.waitSignal(khay.yeu_cau_bai_sau, timeout=1000):
        khay.hanh_dong_sau.trigger()
    with qtbot.waitSignal(khay.yeu_cau_bai_truoc, timeout=1000):
        khay.hanh_dong_truoc.trigger()


def test_bam_hien_cua_so_va_thoat(khay, qtbot):
    with qtbot.waitSignal(khay.yeu_cau_hien_cua_so, timeout=1000):
        khay.hanh_dong_hien.trigger()
    with qtbot.waitSignal(khay.yeu_cau_thoat, timeout=1000):
        khay.hanh_dong_thoat.trigger()


def test_bam_chuot_trai_vao_icon_thi_hien_cua_so(khay, qtbot):
    with qtbot.waitSignal(khay.yeu_cau_hien_cua_so, timeout=1000):
        khay.activated.emit(QSystemTrayIcon.ActivationReason.Trigger)


def test_bam_chuot_phai_khong_hien_cua_so(khay):
    """Chuot phai la de mo menu, khong duoc keo ca cua so len."""
    nhan = []
    khay.yeu_cau_hien_cua_so.connect(lambda: nhan.append(1))
    khay.activated.emit(QSystemTrayIcon.ActivationReason.Context)
    assert nhan == []
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_tray.py -v`
Mong đợi: FAIL với `ModuleNotFoundError: No module named 'musicplayer.ui.tray'`

- [ ] **Bước 3: Viết code tối thiểu**

Tạo `src/musicplayer/ui/tray.py`:

```python
from PySide6.QtCore import QPointF, Qt, Signal
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPixmap, QPolygonF
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from musicplayer.ui.theme import MAU

TOOLTIP_MAC_DINH = "MusicPlayer"


def ve_icon(kich_thuoc: int = 64) -> QIcon:
    """Ve icon khay bang code, khong kem file anh.

    Ba ly do: dung bang mau san co trong theme.py, khong phai lo duong dan
    file luc dong goi portable o Ke hoach 3, va khong them tai san nao vao
    repo. Hinh don gian: mot hinh tron mau nhan voi tam giac phat o giua.
    """
    pm = QPixmap(kich_thuoc, kich_thuoc)
    pm.fill(QColor(0, 0, 0, 0))

    ho = QPainter(pm)
    ho.setRenderHint(QPainter.RenderHint.Antialiasing)
    ho.setPen(Qt.PenStyle.NoPen)

    ho.setBrush(QColor(MAU["nhan"]))
    le = kich_thuoc * 0.06
    ho.drawEllipse(le, le, kich_thuoc - 2 * le, kich_thuoc - 2 * le)

    ho.setBrush(QColor(MAU["nen"]))
    c = kich_thuoc
    tam_giac = QPolygonF(
        [
            QPointF(c * 0.40, c * 0.30),
            QPointF(c * 0.40, c * 0.70),
            QPointF(c * 0.72, c * 0.50),
        ]
    )
    ho.drawPolygon(tam_giac)
    ho.end()

    return QIcon(pm)


class TrayIcon(QSystemTrayIcon):
    """Icon khay he thong.

    Chi phat tin hieu, khong nhan Playback - dung khuon PlayerBar da dung o
    2b-1. Cho no cam thang Playback se thanh hai kieu noi day khac nhau trong
    cung mot du an, va kho test hon vi phai dung Playback that moi thu duoc
    cai menu.
    """

    yeu_cau_phat_dung = Signal()
    yeu_cau_bai_sau = Signal()
    yeu_cau_bai_truoc = Signal()
    yeu_cau_hien_cua_so = Signal()
    yeu_cau_thoat = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setIcon(ve_icon())
        self.setToolTip(TOOLTIP_MAC_DINH)

        menu = QMenu()
        self.hanh_dong_phat = QAction("Phát", menu)
        self.hanh_dong_truoc = QAction("Bài trước", menu)
        self.hanh_dong_sau = QAction("Bài sau", menu)
        self.hanh_dong_hien = QAction("Hiện cửa sổ", menu)
        self.hanh_dong_thoat = QAction("Thoát", menu)

        menu.addAction(self.hanh_dong_phat)
        menu.addAction(self.hanh_dong_truoc)
        menu.addAction(self.hanh_dong_sau)
        menu.addSeparator()
        menu.addAction(self.hanh_dong_hien)
        menu.addAction(self.hanh_dong_thoat)
        self.setContextMenu(menu)
        self._menu = menu

        self.hanh_dong_phat.triggered.connect(self.yeu_cau_phat_dung)
        self.hanh_dong_truoc.triggered.connect(self.yeu_cau_bai_truoc)
        self.hanh_dong_sau.triggered.connect(self.yeu_cau_bai_sau)
        self.hanh_dong_hien.triggered.connect(self.yeu_cau_hien_cua_so)
        self.hanh_dong_thoat.triggered.connect(self.yeu_cau_thoat)
        self.activated.connect(self._on_bam_icon)

    def _on_bam_icon(self, ly_do) -> None:
        # Chuot phai la de mo menu, khong duoc keo ca cua so len.
        if ly_do == QSystemTrayIcon.ActivationReason.Trigger:
            self.yeu_cau_hien_cua_so.emit()

    def cap_nhat_bai(self, track) -> None:
        if track is None:
            self.setToolTip(TOOLTIP_MAC_DINH)
            return
        self.setToolTip(f"{track.artist} — {track.title}")

    def cap_nhat_trang_thai(self, trang_thai: str) -> None:
        self.hanh_dong_phat.setText("Dừng" if trang_thai == "playing" else "Phát")
```

- [ ] **Bước 4: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_tray.py -v`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 5: Commit**

```bash
git add src/musicplayer/ui/tray.py tests/test_tray.py
git commit -m "feat: icon khay he thong ve bang code"
```

---

### Task 3: Phím media toàn cục

**Files:**
- Create: `src/musicplayer/ui/hotkeys.py`
- Test: `tests/test_hotkeys.py`

**Interfaces:**
- Consumes: không có
- Produces: hằng `MA_PHIM: dict[str, int]` với các khoá `phat_dung`, `bai_sau`, `bai_truoc`; hằng `ID_PHIM: dict[str, int]`; hàm `hanh_dong_cho_id(hotkey_id: int) -> str | None`; lớp `MediaHotkeys(QObject, QAbstractNativeEventFilter)` với các tín hiệu `phat_dung()`, `bai_sau()`, `bai_truoc()` và các hàm `bat_dau() -> list[str]`, `dung() -> None`, `kich_hoat(ten: str) -> None`

- [ ] **Bước 1: Viết test thất bại**

Tạo `tests/test_hotkeys.py`:

```python
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

from musicplayer.ui.hotkeys import (  # noqa: E402
    ID_PHIM,
    MA_PHIM,
    MediaHotkeys,
    hanh_dong_cho_id,
)


def test_co_du_ba_phim():
    assert set(MA_PHIM) == {"phat_dung", "bai_sau", "bai_truoc"}


def test_ma_phim_dung_gia_tri_windows():
    assert MA_PHIM["phat_dung"] == 0xB3  # VK_MEDIA_PLAY_PAUSE
    assert MA_PHIM["bai_sau"] == 0xB0  # VK_MEDIA_NEXT_TRACK
    assert MA_PHIM["bai_truoc"] == 0xB1  # VK_MEDIA_PREV_TRACK


def test_moi_phim_mot_id_rieng():
    assert len(set(ID_PHIM.values())) == 3


def test_id_da_dang_ky_tra_dung_hanh_dong():
    for ten, ma_id in ID_PHIM.items():
        assert hanh_dong_cho_id(ma_id) == ten


def test_id_la_tra_none():
    assert hanh_dong_cho_id(9999) is None
    assert hanh_dong_cho_id(-1) is None


@pytest.fixture
def phim(qtbot):
    """Dang ky gia: khong goi that vao Windows."""
    da_dang_ky = []

    def dang_ky(ma_id, ma_phim):
        da_dang_ky.append((ma_id, ma_phim))
        return True

    def go(ma_id):
        return True

    h = MediaHotkeys(dang_ky=dang_ky, go_dang_ky=go)
    h._da_dang_ky_gia = da_dang_ky
    yield h
    h.dung()


def test_dang_ky_duoc_ca_ba_phim(phim):
    assert sorted(phim.bat_dau()) == ["bai_sau", "bai_truoc", "phat_dung"]
    assert len(phim._da_dang_ky_gia) == 3


def test_mot_phim_that_bai_thi_van_dang_ky_cac_phim_con_lai(qtbot):
    """App khac co the da chiem phim tu truoc. Khong duoc lam sap app."""

    def dang_ky(ma_id, ma_phim):
        return ma_phim != MA_PHIM["bai_sau"]

    h = MediaHotkeys(dang_ky=dang_ky, go_dang_ky=lambda ma_id: True)
    duoc = h.bat_dau()
    assert "bai_sau" not in duoc
    assert "phat_dung" in duoc
    assert "bai_truoc" in duoc
    h.dung()


def test_ca_ba_that_bai_cung_khong_sap(qtbot):
    h = MediaHotkeys(dang_ky=lambda a, b: False, go_dang_ky=lambda a: True)
    assert h.bat_dau() == []
    h.dung()


def test_kich_hoat_phat_tin_hieu_dung(phim, qtbot):
    with qtbot.waitSignal(phim.phat_dung, timeout=1000):
        phim.kich_hoat("phat_dung")
    with qtbot.waitSignal(phim.bai_sau, timeout=1000):
        phim.kich_hoat("bai_sau")
    with qtbot.waitSignal(phim.bai_truoc, timeout=1000):
        phim.kich_hoat("bai_truoc")


def test_kich_hoat_ten_la_thi_khong_no(phim):
    phim.kich_hoat("khong-co-thuc")


def test_dung_thi_go_het_dang_ky(qtbot):
    da_go = []
    h = MediaHotkeys(
        dang_ky=lambda a, b: True, go_dang_ky=lambda ma_id: da_go.append(ma_id) or True
    )
    h.bat_dau()
    h.dung()
    assert len(da_go) == 3


def test_dung_hai_lan_khong_no(qtbot):
    h = MediaHotkeys(dang_ky=lambda a, b: True, go_dang_ky=lambda a: True)
    h.bat_dau()
    h.dung()
    h.dung()


def test_thu_tu_ke_thua_cho_phep_phat_tin_hieu(qtbot):
    """QObject phai dung TRUOC QAbstractNativeEventFilter.

    Viet nguoc lai se nem RuntimeError: Signal source has been deleted ngay
    khi phat tin hieu dau tien.
    """
    from PySide6.QtCore import QAbstractNativeEventFilter, QObject

    mro = MediaHotkeys.__mro__
    assert mro.index(QObject) < mro.index(QAbstractNativeEventFilter)
    h = MediaHotkeys(dang_ky=lambda a, b: True, go_dang_ky=lambda a: True)
    nhan = []
    h.phat_dung.connect(lambda: nhan.append(1))
    h.phat_dung.emit()
    assert nhan == [1]
    h.dung()
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_hotkeys.py -v`
Mong đợi: FAIL với `ModuleNotFoundError: No module named 'musicplayer.ui.hotkeys'`

- [ ] **Bước 3: Viết code tối thiểu**

Tạo `src/musicplayer/ui/hotkeys.py`:

```python
import ctypes
import ctypes.wintypes

from PySide6.QtCore import QAbstractNativeEventFilter, QObject, Signal

# Ma phim media cua Windows
MA_PHIM = {
    "phat_dung": 0xB3,  # VK_MEDIA_PLAY_PAUSE
    "bai_sau": 0xB0,  # VK_MEDIA_NEXT_TRACK
    "bai_truoc": 0xB1,  # VK_MEDIA_PREV_TRACK
}

# Moi phim mot id rieng de nhan ra khi WM_HOTKEY toi
ID_PHIM = {
    "phat_dung": 0xB001,
    "bai_sau": 0xB002,
    "bai_truoc": 0xB003,
}

MOD_NOREPEAT = 0x4000
WM_HOTKEY = 0x0312


def hanh_dong_cho_id(hotkey_id: int) -> str | None:
    """Tang thuan: doi id da dang ky thanh ten hanh dong.

    Tach rieng ra khoi lop vo vi nativeEventFilter nhan con tro toi cau truc
    MSG cua Windows - thu gan nhu khong dung gia duoc trong test.
    """
    for ten, ma_id in ID_PHIM.items():
        if ma_id == hotkey_id:
            return ten
    return None


def _dang_ky_that(ma_id: int, ma_phim: int) -> bool:
    return bool(ctypes.windll.user32.RegisterHotKey(None, ma_id, MOD_NOREPEAT, ma_phim))


def _go_dang_ky_that(ma_id: int) -> bool:
    return bool(ctypes.windll.user32.UnregisterHotKey(None, ma_id))


class MediaHotkeys(QObject, QAbstractNativeEventFilter):
    """Bat phim media toan cuc.

    THU TU KE THUA QUAN TRONG: QObject phai dung TRUOC
    QAbstractNativeEventFilter. Viet nguoc lai se nem
    "RuntimeError: Signal source has been deleted" ngay khi phat tin hieu
    dau tien. Da kiem chung ca hai thu tu.

    Tiem dang_ky va go_dang_ky de test duoc nhanh that bai ma khong phai goi
    that vao Windows.
    """

    phat_dung = Signal()
    bai_sau = Signal()
    bai_truoc = Signal()

    def __init__(self, dang_ky=None, go_dang_ky=None, parent=None):
        super().__init__(parent)
        self._dang_ky = dang_ky or _dang_ky_that
        self._go_dang_ky = go_dang_ky or _go_dang_ky_that
        self._da_dang_ky: list[str] = []

    def bat_dau(self) -> list[str]:
        """Dang ky cac phim. Tra ve danh sach phim dang ky duoc.

        Mot app khac co the da chiem phim tu truoc. Bo qua phim do va chay
        tiep, khong duoc lam sap app.
        """
        self._da_dang_ky = []
        for ten, ma_phim in MA_PHIM.items():
            if self._dang_ky(ID_PHIM[ten], ma_phim):
                self._da_dang_ky.append(ten)
        return list(self._da_dang_ky)

    def dung(self) -> None:
        for ten in self._da_dang_ky:
            self._go_dang_ky(ID_PHIM[ten])
        self._da_dang_ky = []

    def kich_hoat(self, ten: str) -> None:
        tin_hieu = {
            "phat_dung": self.phat_dung,
            "bai_sau": self.bai_sau,
            "bai_truoc": self.bai_truoc,
        }.get(ten)
        if tin_hieu is not None:
            tin_hieu.emit()

    def nativeEventFilter(self, loai, tin_nhan) -> tuple[bool, int]:
        # Lop vo mong: chi doc id roi giao cho tang thuan. Khong the test tu
        # dong duoc vi can mot phim that duoc bam that.
        try:
            msg = ctypes.wintypes.MSG.from_address(int(tin_nhan))
        except Exception:
            return False, 0
        if msg.message == WM_HOTKEY:
            ten = hanh_dong_cho_id(int(msg.wParam))
            if ten is not None:
                self.kich_hoat(ten)
        return False, 0
```

- [ ] **Bước 4: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_hotkeys.py -v`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 5: Commit**

```bash
git add src/musicplayer/ui/hotkeys.py tests/test_hotkeys.py
git commit -m "feat: phim media toan cuc"
```

---

### Task 4: Nối vào cửa sổ và lệnh gui

**Files:**
- Modify: `src/musicplayer/ui/main_window.py`
- Modify: `src/musicplayer/cli.py`
- Test: `tests/test_chay_nen.py`

**Interfaces:**
- Consumes: `luu_hinh_hoc`, `khoi_phuc_hinh_hoc`, `TrayIcon`, `MediaHotkeys`, `save_config`, `Playback`
- Produces: `MainWindow` có thêm `dat_config(config: dict, paths) -> None`, `closeEvent`, và tín hiệu `da_an_cua_so()`; `command_gui` nối cả ba khối

- [ ] **Bước 1: Viết test thất bại**

Tạo `tests/test_chay_nen.py`:

```python
import os
import random

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PySide6.QtGui import QCloseEvent  # noqa: E402

from musicplayer.config import load_config, save_config  # noqa: E402
from musicplayer.library import AppState, Library, NewTrack  # noqa: E402
from musicplayer.paths import resolve_paths  # noqa: E402
from musicplayer.playback import Playback  # noqa: E402
from musicplayer.queue import Queue  # noqa: E402
from musicplayer.ui.main_window import MainWindow  # noqa: E402
from tests.fakes import PlayerGia  # noqa: E402


@pytest.fixture
def library(tmp_path):
    (tmp_path / "data").mkdir()
    lib = Library(resolve_paths(tmp_path))
    for i in range(2):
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
    pb = Playback(
        library, PlayerGia(), Queue(library.all_tracks(), rng=random.Random(1))
    )
    w = MainWindow(library, pb)
    w.dat_config(load_config(library.paths), library.paths)
    qtbot.addWidget(w)
    return w


def test_bam_X_thi_an_chu_khong_dong(cua_so):
    cua_so.show()
    su_kien = QCloseEvent()
    cua_so.closeEvent(su_kien)
    assert cua_so.isVisible() is False
    assert su_kien.isAccepted() is False


def test_bam_X_thi_luu_hinh_hoc(cua_so, library):
    cua_so.show()
    cua_so.resize(820, 540)
    cua_so.closeEvent(QCloseEvent())
    assert library.load_state().window_geometry


def test_hien_lai_thi_dung_kich_thuoc_cu(qtbot, library):
    pb = Playback(
        library, PlayerGia(), Queue(library.all_tracks(), rng=random.Random(1))
    )
    w1 = MainWindow(library, pb)
    w1.dat_config(load_config(library.paths), library.paths)
    qtbot.addWidget(w1)
    w1.show()
    w1.resize(820, 540)
    w1.closeEvent(QCloseEvent())

    pb2 = Playback(
        library, PlayerGia(), Queue(library.all_tracks(), rng=random.Random(1))
    )
    w2 = MainWindow(library, pb2)
    w2.dat_config(load_config(library.paths), library.paths)
    qtbot.addWidget(w2)
    w2.khoi_phuc_hinh_hoc_da_luu()
    assert w2.size().width() == 820
    assert w2.size().height() == 540


def test_hinh_hoc_hong_khong_lam_sap(qtbot, library):
    library.save_state(AppState(window_geometry="rac-@@@"))
    pb = Playback(
        library, PlayerGia(), Queue(library.all_tracks(), rng=random.Random(1))
    )
    w = MainWindow(library, pb)
    w.dat_config(load_config(library.paths), library.paths)
    qtbot.addWidget(w)
    w.khoi_phuc_hinh_hoc_da_luu()


def test_lan_dau_bam_X_thi_bao_mot_lan(cua_so, library):
    assert load_config(library.paths)["da_bao_thu_gon_khay"] is False
    cua_so.show()
    cua_so.closeEvent(QCloseEvent())
    assert load_config(library.paths)["da_bao_thu_gon_khay"] is True


def test_lan_sau_khong_bao_nua(cua_so, library):
    config = load_config(library.paths)
    config["da_bao_thu_gon_khay"] = True
    save_config(library.paths, config)
    cua_so.dat_config(load_config(library.paths), library.paths)

    da_bao = []
    cua_so.can_bao_thu_gon.connect(lambda: da_bao.append(1))
    cua_so.show()
    cua_so.closeEvent(QCloseEvent())
    assert da_bao == []


def test_luu_hinh_hoc_khong_xoa_mat_bai_dang_nghe(cua_so, library):
    cua_so.playback.play_index(0)
    cua_so.playback.save_state()
    truoc = library.load_state().current_track_id
    assert truoc is not None

    cua_so.show()
    cua_so.closeEvent(QCloseEvent())
    assert library.load_state().current_track_id == truoc
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_chay_nen.py -v`
Mong đợi: FAIL với `AttributeError: 'MainWindow' object has no attribute 'dat_config'`

- [ ] **Bước 3: Thêm vào MainWindow**

Trong `src/musicplayer/ui/main_window.py`, thêm các import này lên đầu file:

```python
from PySide6.QtCore import Qt, Signal

from musicplayer.config import save_config
from musicplayer.ui.geometry import khoi_phuc_hinh_hoc, luu_hinh_hoc
```

`Qt` đã được import sẵn ở file này từ 2b-1; chỉ cần thêm `Signal` vào cùng dòng đó. Không import `AppState` — `closeEvent` sửa tại chỗ đối tượng đọc ra chứ không dựng cái mới.

Thêm một tín hiệu vào lớp `MainWindow`, ngay dưới dòng docstring của lớp:

```python
    can_bao_thu_gon = Signal()
```

Thêm ba phương thức vào cuối lớp `MainWindow`:

```python
    def dat_config(self, config: dict, paths) -> None:
        self._config = config
        self._paths = paths

    def khoi_phuc_hinh_hoc_da_luu(self) -> None:
        khoi_phuc_hinh_hoc(self, self.library.load_state().window_geometry)

    def closeEvent(self, event) -> None:
        """Bam X thi an cua so, khong thoat app.

        hide() mot minh da du de go khoi thanh tac vu va giu nguyen hinh hoc -
        khong can dong cham gi toi co cua so.
        """
        # Ghi hinh hoc truoc, roi de playback.save_state() lam phan con lai.
        # save_state doc window_geometry dang co roi giu nguyen, nen thu tu nay
        # cho ca hai thu deu moi. Chep tay nam truong cua AppState o day se sot
        # ngay khi co ai them truong thu sau.
        cu = self.library.load_state()
        cu.window_geometry = luu_hinh_hoc(self)
        self.library.save_state(cu)
        self.playback.save_state()

        config = getattr(self, "_config", None)
        if config is not None and not config.get("da_bao_thu_gon_khay"):
            config["da_bao_thu_gon_khay"] = True
            save_config(self._paths, config)
            self.can_bao_thu_gon.emit()

        self.hide()
        event.ignore()
```

Lưu ý: `closeEvent` đọc `app_state` cũ rồi ghi lại kèm hình học, thay vì gọi `playback.save_state()`. Lý do: `playback.save_state()` sẽ ghi đè `window_geometry` bằng giá trị nó đọc được, và ta đang muốn ghi giá trị mới.

- [ ] **Bước 4: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_chay_nen.py -v`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 5: Nối cả ba khối vào lệnh gui**

Trong `src/musicplayer/cli.py`, thay toàn bộ thân hàm `command_gui` bằng:

```python
def command_gui(library: Library, config: dict) -> int:
    import random

    from PySide6.QtWidgets import QApplication, QSystemTrayIcon

    from musicplayer.playback import Playback
    from musicplayer.player import Player
    from musicplayer.queue import Queue
    from musicplayer.ui.hotkeys import MediaHotkeys
    from musicplayer.ui.main_window import MainWindow
    from musicplayer.ui.tray import TrayIcon

    app = QApplication.instance() or QApplication([])
    # Bat buoc: thieu dong nay thi app chet ngay khi bam X va toan bo phan
    # chay nen thanh vo nghia.
    app.setQuitOnLastWindowClosed(False)

    playback = Playback(
        library, Player(), Queue(library.all_tracks(), rng=random.Random())
    )
    playback.restore_state()

    cua_so = MainWindow(library, playback)
    cua_so.dat_config(config, library.paths)
    cua_so.khoi_phuc_hinh_hoc_da_luu()

    khay = TrayIcon()
    khay.yeu_cau_phat_dung.connect(playback.toggle_pause)
    khay.yeu_cau_bai_sau.connect(playback.next)
    khay.yeu_cau_bai_truoc.connect(playback.previous)
    khay.yeu_cau_hien_cua_so.connect(cua_so.show)
    khay.yeu_cau_hien_cua_so.connect(cua_so.raise_)
    khay.yeu_cau_hien_cua_so.connect(cua_so.activateWindow)
    playback.track_changed.connect(khay.cap_nhat_bai)
    playback.state_changed.connect(khay.cap_nhat_trang_thai)
    khay.show()

    def bao_thu_gon():
        if QSystemTrayIcon.supportsMessages():
            khay.showMessage(
                "MusicPlayer",
                "App vẫn đang chạy dưới khay hệ thống.",
                khay.icon(),
                4000,
            )

    cua_so.can_bao_thu_gon.connect(bao_thu_gon)

    phim = None
    if config.get("global_media_keys", True):
        phim = MediaHotkeys()
        duoc = phim.bat_dau()
        if duoc:
            app.installNativeEventFilter(phim)
            phim.phat_dung.connect(playback.toggle_pause)
            phim.bai_sau.connect(playback.next)
            phim.bai_truoc.connect(playback.previous)

    def thoat():
        playback.save_state()
        if phim is not None:
            phim.dung()
        khay.hide()
        app.quit()

    khay.yeu_cau_thoat.connect(thoat)

    cua_so.show()
    ma = app.exec()
    playback.save_state()
    if phim is not None:
        phim.dung()
    return ma
```

- [ ] **Bước 6: Mở rộng test offline**

Thêm vào cuối `tests/test_offline.py`:

```python
def test_bat_khay_he_thong_khong_cham_mang(library, khong_co_mang, qtbot):
    """Bat khay he thong phai chay duoc ke ca khi mat mang hoan toan."""
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    from musicplayer.ui.tray import TrayIcon

    khay = TrayIcon()
    khay.cap_nhat_bai(library.all_tracks()[0])
    assert "Nơi này có anh" in khay.toolTip()
    khay.hide()
```

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_offline.py -v`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 7: Chạy toàn bộ test**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/ -q`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 8: Commit**

```bash
git add src/musicplayer/ui/main_window.py src/musicplayer/cli.py tests/test_chay_nen.py tests/test_offline.py
git commit -m "feat: noi khay he thong va phim media vao lenh gui"
```

---

### Task 5: Chạy thử đầu cuối

Task này không có test tự động — nó là bước bấm phím thật và nhìn bằng mắt.

**Files:** không sửa file nào, trừ khi phát hiện lỗi.

**Interfaces:**
- Consumes: toàn bộ
- Produces: không có

- [ ] **Bước 1: Mở app**

```bash
PYTHONPATH=src PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m musicplayer.cli gui
```

Kiểm: icon xuất hiện dưới khay hệ thống.

- [ ] **Bước 2: Thử thu về khay**

Phát một bài, bấm X. Kiểm:
- Cửa sổ biến mất khỏi màn hình **và khỏi thanh tác vụ**
- Nhạc vẫn phát tiếp
- Hiện bong bóng "App vẫn đang chạy dưới khay hệ thống", và chỉ lần đầu
- Rê chuột lên icon khay: tooltip hiện đúng tên bài đang phát

- [ ] **Bước 3: Thử menu khay**

Chuột phải vào icon. Kiểm: Phát/Dừng đổi nhãn theo trạng thái; Bài trước và Bài sau chạy đúng; Hiện cửa sổ mở lại **đúng vị trí và kích thước lúc đóng**.

Chuột trái vào icon cũng phải mở lại cửa sổ.

- [ ] **Bước 4: Thử phím media**

Bấm nút play/pause trên bàn phím, cả khi cửa sổ đang ẩn. Kiểm: nhạc dừng rồi tiếp. Bấm nút next và previous: chuyển bài đúng.

Nếu bàn phím không có phím media, bỏ qua bước này và ghi rõ vào ghi chép rằng chưa kiểm chứng được.

- [ ] **Bước 5: Thử tắt phím media**

Sửa `data/config.json`, đặt `"global_media_keys": false`. Mở lại app. Kiểm: phím media trên bàn phím giờ điều khiển được Spotify hoặc trình duyệt như bình thường, app này không giành nữa.

Đặt lại thành `true` nếu bạn muốn dùng.

- [ ] **Bước 6: Thử thoát hẳn**

Chuột phải vào icon, chọn Thoát. Kiểm: icon biến mất, nhạc tắt, tiến trình kết thúc (không còn python.exe nào của app trong Task Manager).

- [ ] **Bước 7: Xác nhận nhớ đúng chỗ đang dở**

Mở lại app. Kiểm: đúng bài đó, đúng khoảng giây đó, cửa sổ đúng vị trí cũ, và đang ở trạng thái tạm dừng chứ không tự phát.

- [ ] **Bước 8: Chạy lại toàn bộ test lần cuối**

```bash
./.venv/Scripts/python.exe -m pytest tests/ -q
./.venv/Scripts/python.exe -m pytest -m "not audio" -q
```

- [ ] **Bước 9: Cập nhật ghi chép**

Ghi vào `docs/superpowers/notes/moi-truong.md` bất cứ điều bất ngờ nào phát hiện được, và ghi rõ phím media có kiểm chứng được hay không.

- [ ] **Bước 10: Commit nếu có sửa**

```bash
git add -A
git commit -m "chore: chay thu dau cuoi ke hoach 2b-2"
```

---

## Sau kế hoạch này

Kế hoạch 3 là phần cuối: hàng đợi tải với thử lại và giới hạn hai bài song song, `LocalServer` cổng 47823, extension Chrome, theo dõi clipboard, tự cập nhật yt-dlp lúc chạy, và đóng gói portable bằng PyInstaller. Mục sidebar "Đang tải" thuộc về lúc đó.
