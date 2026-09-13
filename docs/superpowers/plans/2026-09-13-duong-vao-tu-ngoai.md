# Kế hoạch 3b: Đường vào từ ngoài

> **Dành cho worker tự động:** SUB-SKILL BẮT BUỘC: dùng superpowers:subagent-driven-development (khuyến nghị) hoặc superpowers:executing-plans để làm theo từng task. Các bước dùng cú pháp checkbox (`- [ ]`) để theo dõi.

**Mục tiêu:** Thêm nhạc mà không phải mở app — bấm một nút ngay trên trang YouTube, hoặc copy link rồi bấm vào thông báo ở khay.

**Kiến trúc:** Ba đường vào (extension, server, clipboard) chỉ làm một việc: đẩy URL vào `DownloadManager.them` của 3a. Việc bóc video ID dồn hết về một hàm Python duy nhất, nên phần JavaScript mỏng tới mức gần như không có logic nào đáng test.

**Tech Stack:** Python 3.14, PySide6 6.11.2, `http.server` (stdlib), Chrome Manifest v3, pytest

**Spec:** `docs/superpowers/specs/2026-09-13-duong-vao-tu-ngoai-design.md`

## Ràng buộc toàn cục

- Python 3.14.x. Gọi bằng `./.venv/Scripts/python.exe`. Test: `./.venv/Scripts/python.exe -m pytest`, widget cần `QT_QPA_PLATFORM=offscreen`.
- **Bộ xử lý HTTP nằm ở luồng server: không được chạm database, không được chạm widget, không được gọi thẳng `DownloadManager`.** Chỉ phát tín hiệu Qt.
- **Widget phát tín hiệu, tầng nối mới quyết định gọi xuống đâu.** `TrayIcon` không được tự đọc config.
- **Token là cửa thật**, so sánh bằng `hmac.compare_digest`. `Origin` là lớp phụ, chấp nhận thêm tiền tố `chrome-extension://`.
- Tín hiệu phải khai báo đúng tên kiểu: `Signal(int)` cho số nhỏ, `Signal("qlonglong")` cho mili giây. Lệch kiểu thì Qt từ chối nối tín hiệu sang tín hiệu.
- Lớp vừa cần `Signal` vừa kế thừa lớp Qt không phải `QObject`: **`QObject` đứng trước**.
- **Guard test đọc cú pháp bằng `ast`, không quét chữ.** Dự án đã nhiều lần dính báo động giả vì grep khớp chữ trong docstring.
- **Cảnh báo heredoc:** `cat <<'EOF'` nuốt mất một dấu gạch ngược khi gặp `\\`. File có gạch ngược hoặc nháy thì dùng công cụ ghi file.

## Cấu trúc file

| File | Trách nhiệm |
|---|---|
| `src/musicplayer/url_parse.py` | `video_id_tu_url`. Python thuần. |
| `src/musicplayer/local_server.py` | `LocalServer`, `CauNoi` |
| `src/musicplayer/ui/clipboard_watcher.py` | `ClipboardWatcher` |
| `extension/manifest.json` | Manifest v3 |
| `extension/background.js` | Service worker gọi HTTP |
| `extension/content.js` | Chèn nút vào trang YouTube |
| `extension/options.html`, `extension/options.js` | Trang dán token |
| `src/musicplayer/config.py` | Sửa: ba khoá mới, `lay_token` |
| `src/musicplayer/ui/tray.py` | Sửa: mục "Sao chép token" |
| `src/musicplayer/cli.py` | Sửa: khởi tạo server và clipboard |

---

### Task 1: Token và mục khay

**Files:**
- Modify: `src/musicplayer/config.py`
- Modify: `src/musicplayer/ui/tray.py`
- Test: `tests/test_token.py`

**Interfaces:**
- Consumes: `musicplayer.paths.AppPaths`, `musicplayer.config.load_config`, `musicplayer.config.save_config`
- Produces: ba khoá mới trong `DEFAULTS` (`server_token=""`, `local_server_enabled=True`, `clipboard_watch_enabled=True`); hàm `lay_token(paths: AppPaths) -> str`; tín hiệu `TrayIcon.yeu_cau_sao_chep_token()` và thuộc tính `TrayIcon.hanh_dong_token`

- [ ] **Bước 1: Viết test thất bại**

Tạo `tests/test_token.py`:

```python
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

from musicplayer.config import DEFAULTS, lay_token, load_config  # noqa: E402
from musicplayer.paths import resolve_paths  # noqa: E402
from musicplayer.ui.tray import TrayIcon  # noqa: E402


@pytest.fixture
def paths(tmp_path):
    (tmp_path / "data").mkdir()
    return resolve_paths(tmp_path)


def test_config_co_ba_khoa_moi():
    assert DEFAULTS["server_token"] == ""
    assert DEFAULTS["local_server_enabled"] is True
    assert DEFAULTS["clipboard_watch_enabled"] is True


def test_sinh_token_lan_dau(paths):
    token = lay_token(paths)
    assert len(token) >= 32
    assert load_config(paths)["server_token"] == token


def test_lan_sau_tra_dung_token_cu(paths):
    lan_dau = lay_token(paths)
    assert lay_token(paths) == lan_dau


def test_token_khac_nhau_giua_hai_may(tmp_path):
    """Token phai ngau nhien, khong duoc la hang so trong ma nguon."""
    a = tmp_path / "a"
    b = tmp_path / "b"
    for d in (a, b):
        (d / "data").mkdir(parents=True)
    assert lay_token(resolve_paths(a)) != lay_token(resolve_paths(b))


def test_khay_co_muc_sao_chep_token(qtbot):
    khay = TrayIcon()
    nhan = [h.text() for h in khay.contextMenu().actions() if h.text()]
    assert any("token" in t.lower() for t in nhan)
    khay.hide()


def test_bam_sao_chep_token_phat_tin_hieu(qtbot):
    khay = TrayIcon()
    with qtbot.waitSignal(khay.yeu_cau_sao_chep_token, timeout=1000):
        khay.hanh_dong_token.trigger()
    khay.hide()


def test_khay_khong_tu_doc_config():
    """TrayIcon chi phat y dinh, tang noi moi quyet dinh lam gi."""
    import ast
    import inspect
    import textwrap

    cay = ast.parse(textwrap.dedent(inspect.getsource(TrayIcon)))
    ten = {n.id for n in ast.walk(cay) if isinstance(n, ast.Name)}
    ten |= {n.attr for n in ast.walk(cay) if isinstance(n, ast.Attribute)}
    for cam in ("load_config", "lay_token", "config"):
        assert cam not in ten, f"TrayIcon dang tu doc config: {cam}"
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_token.py -v`
Mong đợi: FAIL với `ImportError: cannot import name 'lay_token'`

- [ ] **Bước 3: Thêm ba khoá và lay_token**

Trong `src/musicplayer/config.py`, thêm `import secrets` lên đầu file và ba dòng vào `DEFAULTS` (giữ nguyên các khoá đã có):

```python
    # Token cho LocalServer. Sinh lan dau chay, lay qua muc khay "Sao chep token".
    "server_token": "",
    "local_server_enabled": True,
    "clipboard_watch_enabled": True,
```

Thêm hàm này vào cuối file:

```python
def lay_token(paths: AppPaths) -> str:
    """Tra ve token cua LocalServer, sinh lan dau neu chua co.

    Token la cua that de chi extension cua nguoi dung moi day duoc bai vao
    hang doi: moi trang web trong trinh duyet deu goi duoc localhost.
    """
    config = load_config(paths)
    token = config.get("server_token") or ""
    if not token:
        token = secrets.token_urlsafe(32)
        config["server_token"] = token
        save_config(paths, config)
    return token
```

- [ ] **Bước 4: Thêm mục khay**

Trong `src/musicplayer/ui/tray.py`, thêm tín hiệu vào lớp `TrayIcon`, ngay dưới `yeu_cau_thoat`:

```python
    yeu_cau_sao_chep_token = Signal()
```

Trong `__init__`, thêm hành động sau `self.hanh_dong_hien`:

```python
        self.hanh_dong_token = QAction("Sao chép token cho extension", menu)
```

Thêm vào menu, giữa `hanh_dong_hien` và `hanh_dong_thoat`:

```python
        menu.addAction(self.hanh_dong_hien)
        menu.addAction(self.hanh_dong_token)
        menu.addSeparator()
        menu.addAction(self.hanh_dong_thoat)
```

Và nối tín hiệu, cạnh các dòng nối khác:

```python
        self.hanh_dong_token.triggered.connect(self.yeu_cau_sao_chep_token)
```

Lưu ý: `test_menu_co_du_nam_muc` trong `tests/test_tray.py` sẽ đỏ vì giờ có sáu mục. Sửa nó thành `== 6` và đổi tên thành `test_menu_co_du_sau_muc`.

- [ ] **Bước 5: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_token.py tests/test_tray.py -v`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 6: Commit**

```bash
git add src/musicplayer/config.py src/musicplayer/ui/tray.py tests/test_token.py tests/test_tray.py
git commit -m "feat: token cho LocalServer va muc khay sao chep"
```

---

### Task 2: Bóc URL và theo dõi clipboard

**Files:**
- Create: `src/musicplayer/url_parse.py`
- Create: `src/musicplayer/ui/clipboard_watcher.py`
- Test: `tests/test_url_parse.py`
- Test: `tests/test_clipboard.py`

**Interfaces:**
- Consumes: không có
- Produces: `video_id_tu_url(text: str) -> str | None` trong `url_parse.py`; lớp `ClipboardWatcher(QObject)` với hằng `HET_HAN_GIAY = 8`, tín hiệu `yeu_cau_hoi(str, str)` (video_id, url), và các hàm `bat_dau() -> None`, `dung() -> None`, `xac_nhan() -> str | None`

- [ ] **Bước 1: Viết test bóc URL**

Tạo `tests/test_url_parse.py`:

```python
import pytest

from musicplayer.url_parse import video_id_tu_url

ID = "FN7ALfpGxiI"


@pytest.mark.parametrize(
    "url",
    [
        f"https://www.youtube.com/watch?v={ID}",
        f"http://www.youtube.com/watch?v={ID}",
        f"https://youtube.com/watch?v={ID}",
        f"https://m.youtube.com/watch?v={ID}",
        f"https://music.youtube.com/watch?v={ID}",
        f"https://youtu.be/{ID}",
        f"https://www.youtube.com/watch?v={ID}&list=PLabc&index=2",
        f"https://www.youtube.com/watch?v={ID}&t=42s",
        f"https://youtu.be/{ID}?t=42",
        f"https://www.youtube.com/shorts/{ID}",
        f"  https://www.youtube.com/watch?v={ID}  ",
    ],
)
def test_boc_duoc_video_id(url):
    assert video_id_tu_url(url) == ID


@pytest.mark.parametrize(
    "text",
    [
        "",
        "   ",
        "khong phai link",
        "https://example.com/watch?v=FN7ALfpGxiI",
        "https://www.youtube.com/",
        "https://www.youtube.com/watch?v=qua-ngan",
        "https://vimeo.com/123456",
    ],
)
def test_khong_phai_link_youtube(text):
    assert video_id_tu_url(text) is None


def test_boc_duoc_link_nam_trong_doan_van():
    chu = f"nghe thu bai nay https://youtu.be/{ID} hay lam"
    assert video_id_tu_url(chu) == ID


def test_url_parse_khong_dinh_Qt():
    import ast
    import inspect

    import musicplayer.url_parse as m

    cay = ast.parse(inspect.getsource(m))
    nhap = set()
    for n in ast.walk(cay):
        if isinstance(n, ast.Import):
            nhap |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module:
            nhap.add(n.module.split(".")[0])
    assert "PySide6" not in nhap
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_url_parse.py -v`
Mong đợi: FAIL với `ModuleNotFoundError: No module named 'musicplayer.url_parse'`

- [ ] **Bước 3: Viết url_parse.py**

Tạo `src/musicplayer/url_parse.py`:

```python
import re

# Video ID cua YouTube luon dai dung 11 ky tu.
_ID = r"[A-Za-z0-9_\-]{11}"

_MAU = [
    # youtube.com/watch?v=ID va music.youtube.com/watch?v=ID
    re.compile(rf"(?:https?://)?(?:www\.|m\.|music\.)?youtube\.com/watch\?[^\s]*?v=({_ID})"),
    # youtu.be/ID
    re.compile(rf"(?:https?://)?youtu\.be/({_ID})"),
    # youtube.com/shorts/ID
    re.compile(rf"(?:https?://)?(?:www\.|m\.|music\.)?youtube\.com/shorts/({_ID})"),
]


def video_id_tu_url(text: str) -> str | None:
    """Boc video ID tu mot URL YouTube, hoac tu doan van co chua URL.

    Mot cho duy nhat trong ca du an lam viec nay: extension gui nguyen URL
    chu khong tu boc, nen ca clipboard lan LocalServer deu di qua day. Test
    mot lan, dung hai noi.
    """
    if not text:
        return None
    for mau in _MAU:
        khop = mau.search(text)
        if khop:
            return khop.group(1)
    return None
```

- [ ] **Bước 4: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_url_parse.py -v`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 5: Viết test clipboard**

Tạo `tests/test_clipboard.py`:

```python
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

from musicplayer.ui.clipboard_watcher import ClipboardWatcher  # noqa: E402

ID = "FN7ALfpGxiI"
URL = f"https://www.youtube.com/watch?v={ID}"


class ClipboardGia:
    """Bat chuoc QClipboard: co text() va tin hieu dataChanged."""

    def __init__(self):
        self._chu = ""
        self._ham = []

    def text(self):
        return self._chu

    @property
    def dataChanged(self):
        kho = self

        class _TinHieu:
            def connect(self, ham):
                kho._ham.append(getattr(ham, "emit", ham))

            def disconnect(self, ham):
                pass

        return _TinHieu()

    def dat(self, chu):
        self._chu = chu
        for ham in self._ham:
            ham()


@pytest.fixture
def theo_doi(qtbot):
    kho = ClipboardGia()
    w = ClipboardWatcher(kho)
    w.bat_dau()
    w._clipboard_gia = kho
    yield w
    w.dung()


def test_copy_link_youtube_thi_hoi(theo_doi, qtbot):
    with qtbot.waitSignal(theo_doi.yeu_cau_hoi, timeout=1000) as bat:
        theo_doi._clipboard_gia.dat(URL)
    assert bat.args[0] == ID


def test_copy_chu_thuong_thi_im_lang(theo_doi, qtbot):
    nhan = []
    theo_doi.yeu_cau_hoi.connect(lambda vid, url: nhan.append(vid))
    theo_doi._clipboard_gia.dat("mua ca phe giup toi")
    assert nhan == []


def test_copy_lai_cung_link_thi_khong_hoi_nua(theo_doi, qtbot):
    """Clipboard ban tin hieu rat nhieu; copy lai chinh no khong duoc hoi hai lan."""
    nhan = []
    theo_doi.yeu_cau_hoi.connect(lambda vid, url: nhan.append(vid))
    theo_doi._clipboard_gia.dat(URL)
    theo_doi._clipboard_gia.dat(URL)
    assert len(nhan) == 1


def test_copy_link_khac_thi_hoi_lai(theo_doi, qtbot):
    nhan = []
    theo_doi.yeu_cau_hoi.connect(lambda vid, url: nhan.append(vid))
    theo_doi._clipboard_gia.dat(URL)
    theo_doi._clipboard_gia.dat("https://youtu.be/dQw4w9WgXcQ")
    assert len(nhan) == 2


def test_xac_nhan_tra_video_id_dang_cho(theo_doi):
    theo_doi._clipboard_gia.dat(URL)
    assert theo_doi.xac_nhan() == ID


def test_xac_nhan_chi_dung_duoc_mot_lan(theo_doi):
    theo_doi._clipboard_gia.dat(URL)
    theo_doi.xac_nhan()
    assert theo_doi.xac_nhan() is None


def test_chua_copy_gi_thi_xac_nhan_tra_None(theo_doi):
    assert theo_doi.xac_nhan() is None


def test_het_han_thi_khong_xac_nhan_duoc(theo_doi, qtbot):
    """messageClicked cua khay khong cho biet bam vao thong bao nao, nen bam
    vao mot thong bao cu phai khong lam gi ca."""
    theo_doi._clipboard_gia.dat(URL)
    theo_doi._het_han()
    assert theo_doi.xac_nhan() is None


def test_dung_roi_thi_khong_hoi_nua(theo_doi, qtbot):
    nhan = []
    theo_doi.yeu_cau_hoi.connect(lambda vid, url: nhan.append(vid))
    theo_doi.dung()
    theo_doi._clipboard_gia.dat(URL)
    assert nhan == []
```

- [ ] **Bước 6: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_clipboard.py -v`
Mong đợi: FAIL với `ModuleNotFoundError: No module named 'musicplayer.ui.clipboard_watcher'`

- [ ] **Bước 7: Viết clipboard_watcher.py**

Tạo `src/musicplayer/ui/clipboard_watcher.py`:

```python
import logging

from PySide6.QtCore import QObject, QTimer, Signal

from musicplayer.url_parse import video_id_tu_url

log = logging.getLogger("musicplayer.clipboard")


class ClipboardWatcher(QObject):
    """Phat hien link YouTube duoc copy, roi HOI truoc khi tai.

    Khong bao gio tu tai ma khong hoi: nguoi ta copy link vi nhieu ly do khac
    nhau, tu tai la hanh vi xam pham.
    """

    HET_HAN_GIAY = 8

    yeu_cau_hoi = Signal(str, str)  # video_id, url

    def __init__(self, clipboard, parent=None):
        super().__init__(parent)
        self._clipboard = clipboard
        self._dang_chay = False
        self._link_vua_hoi = ""
        self._dang_cho: str | None = None

        self._dong_ho = QTimer(self)
        self._dong_ho.setSingleShot(True)
        self._dong_ho.timeout.connect(self._het_han)

    def bat_dau(self) -> None:
        if self._dang_chay:
            return
        self._dang_chay = True
        self._clipboard.dataChanged.connect(self._on_doi)

    def dung(self) -> None:
        self._dang_chay = False
        self._dong_ho.stop()
        self._dang_cho = None

    def _het_han(self) -> None:
        self._dang_cho = None

    def _on_doi(self) -> None:
        if not self._dang_chay:
            return
        chu = self._clipboard.text() or ""
        video_id = video_id_tu_url(chu)
        if video_id is None:
            return
        # Clipboard ban tin hieu rat nhieu; copy lai chinh no khong duoc hoi
        # hai lan.
        if chu == self._link_vua_hoi:
            return
        self._link_vua_hoi = chu
        self._dang_cho = video_id
        self._dong_ho.start(self.HET_HAN_GIAY * 1000)
        log.info("Phat hien link YouTube trong clipboard: %s", video_id)
        self.yeu_cau_hoi.emit(video_id, chu)

    def xac_nhan(self) -> str | None:
        """Tra video ID dang cho roi xoa no di.

        Chi dung duoc mot lan: messageClicked cua khay khong cho biet bam vao
        thong bao nao, nen bam vao mot thong bao cu phai khong lam gi ca.
        """
        video_id = self._dang_cho
        self._dang_cho = None
        self._dong_ho.stop()
        return video_id
```

- [ ] **Bước 8: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_clipboard.py tests/test_url_parse.py -v`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 9: Commit**

```bash
git add src/musicplayer/url_parse.py src/musicplayer/ui/clipboard_watcher.py tests/test_url_parse.py tests/test_clipboard.py
git commit -m "feat: boc URL mot cho duy nhat va theo doi clipboard"
```

---

### Task 3: LocalServer

**Files:**
- Create: `src/musicplayer/local_server.py`
- Test: `tests/test_local_server.py`

**Interfaces:**
- Consumes: `musicplayer.url_parse.video_id_tu_url`
- Produces: lớp `CauNoi(QObject)` với tín hiệu `yeu_cau_them(str)`; lớp `LocalServer(token: str, cau_noi: CauNoi, cong: int = 47823)` với `bat_dau() -> bool`, `dung() -> None`, thuộc tính `cong_that: int`; hằng `HEADER_TOKEN = "X-MusicPlayer-Token"`

- [ ] **Bước 1: Viết test thất bại**

Tạo `tests/test_local_server.py`:

```python
import json
import os
import urllib.error
import urllib.request

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

from musicplayer.local_server import (  # noqa: E402
    HEADER_TOKEN,
    CauNoi,
    LocalServer,
)

TOKEN = "token-thu-nghiem-rat-dai-de-khong-doan-duoc"
ID = "FN7ALfpGxiI"
URL = f"https://www.youtube.com/watch?v={ID}"


@pytest.fixture
def server(qtbot):
    cau_noi = CauNoi()
    # Cong 0 de he dieu hanh tu chon cong ranh, khong dam vao 47823 that.
    s = LocalServer(TOKEN, cau_noi, cong=0)
    assert s.bat_dau() is True
    s._cau_noi = cau_noi
    yield s
    s.dung()


def goi(server, duong, phuong_thuc="GET", body=None, token=TOKEN, origin=None):
    url = f"http://127.0.0.1:{server.cong_that}{duong}"
    du_lieu = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=du_lieu, method=phuong_thuc)
    if token is not None:
        req.add_header(HEADER_TOKEN, token)
    if origin is not None:
        req.add_header("Origin", origin)
    if du_lieu is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def test_ping_tra_200(server):
    ma, than = goi(server, "/ping")
    assert ma == 200
    assert json.loads(than)["ok"] is True


def test_add_hop_le_tra_202(server):
    ma, _ = goi(server, "/add", "POST", {"url": URL})
    assert ma == 202


def test_add_phat_tin_hieu_voi_url(server, qtbot):
    with qtbot.waitSignal(server._cau_noi.yeu_cau_them, timeout=5000) as bat:
        goi(server, "/add", "POST", {"url": URL})
    assert bat.args[0] == URL


def test_thieu_token_tra_403(server):
    ma, _ = goi(server, "/add", "POST", {"url": URL}, token=None)
    assert ma == 403


def test_sai_token_tra_403(server):
    ma, _ = goi(server, "/add", "POST", {"url": URL}, token="sai-be-bet")
    assert ma == 403


def test_origin_youtube_duoc_chap_nhan(server):
    ma, _ = goi(server, "/add", "POST", {"url": URL},
                origin="https://www.youtube.com")
    assert ma == 202


def test_origin_music_youtube_duoc_chap_nhan(server):
    ma, _ = goi(server, "/add", "POST", {"url": URL},
                origin="https://music.youtube.com")
    assert ma == 202


def test_origin_extension_duoc_chap_nhan(server):
    """Thiet ke tong chi cho youtube.com, nhung service worker cua extension
    gui Origin la chrome-extension:// - luat cu se chan dung cai extension no
    duoc viet ra de phuc vu."""
    ma, _ = goi(server, "/add", "POST", {"url": URL},
                origin="chrome-extension://abcdefghijklmnop")
    assert ma == 202


def test_origin_la_bi_tu_choi(server):
    ma, _ = goi(server, "/add", "POST", {"url": URL},
                origin="https://ke-xau.example.com")
    assert ma == 403


def test_json_hong_tra_400(server):
    url = f"http://127.0.0.1:{server.cong_that}/add"
    req = urllib.request.Request(url, data=b"khong-phai-json", method="POST")
    req.add_header(HEADER_TOKEN, TOKEN)
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            ma = r.status
    except urllib.error.HTTPError as e:
        ma = e.code
    assert ma == 400


def test_url_khong_phai_youtube_tra_400(server):
    ma, _ = goi(server, "/add", "POST", {"url": "https://example.com/abc"})
    assert ma == 400


def test_duong_la_tra_404(server):
    ma, _ = goi(server, "/khong-co-duong-nay")
    assert ma == 404


def test_preflight_tra_du_header_PNA(server):
    url = f"http://127.0.0.1:{server.cong_that}/add"
    req = urllib.request.Request(url, method="OPTIONS")
    req.add_header("Origin", "chrome-extension://abcdefghijklmnop")
    req.add_header("Access-Control-Request-Private-Network", "true")
    with urllib.request.urlopen(req, timeout=5) as r:
        assert r.status == 204
        assert r.headers.get("Access-Control-Allow-Private-Network") == "true"
        assert r.headers.get("Access-Control-Allow-Origin")
        assert HEADER_TOKEN.lower() in (
            r.headers.get("Access-Control-Allow-Headers") or ""
        ).lower()


def test_cong_bi_chiem_thi_tra_False_chu_khong_nem(qtbot):
    """Khong duoc lam sap app vi mot cong ban."""
    a = LocalServer(TOKEN, CauNoi(), cong=0)
    assert a.bat_dau() is True
    b = LocalServer(TOKEN, CauNoi(), cong=a.cong_that)
    assert b.bat_dau() is False
    a.dung()
    b.dung()


def test_chi_bind_127_0_0_1(server):
    """Khong duoc mo ra mang LAN."""
    assert server._httpd.server_address[0] == "127.0.0.1"
```

- [ ] **Bước 2: Chạy test để xác nhận thất bại**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_local_server.py -v`
Mong đợi: FAIL với `ModuleNotFoundError: No module named 'musicplayer.local_server'`

- [ ] **Bước 3: Viết local_server.py**

Tạo `src/musicplayer/local_server.py`:

```python
import hmac
import json
import logging
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from PySide6.QtCore import QObject, Signal

from musicplayer.url_parse import video_id_tu_url

log = logging.getLogger("musicplayer.server")

HEADER_TOKEN = "X-MusicPlayer-Token"
CONG_MAC_DINH = 47823

ORIGIN_CHO_PHEP = ("https://www.youtube.com", "https://music.youtube.com")
TIEN_TO_EXTENSION = "chrome-extension://"


class CauNoi(QObject):
    """Bac tin hieu tu luong server ve luong chinh.

    Bo xu ly HTTP nam o luong server nen khong duoc cham database, khong duoc
    cham widget, va khong duoc goi thang DownloadManager. No chi phat tin hieu
    nay; Qt tu dung ket noi kieu hang doi dua ve luong chinh.
    """

    yeu_cau_them = Signal(str)  # url


def _origin_hop_le(origin: str | None) -> bool:
    """Origin la lop phu, khong phai cua chinh.

    Chap nhan ca chrome-extension:// vi service worker cua extension gui
    Origin dang do - do la cach duy nhat tranh duoc Private Network Access.
    """
    if not origin:
        return True  # khong co header thi de token quyet dinh
    return origin in ORIGIN_CHO_PHEP or origin.startswith(TIEN_TO_EXTENSION)


class _BoXuLy(BaseHTTPRequestHandler):
    token = ""
    cau_noi: CauNoi | None = None

    def log_message(self, dinh_dang, *doi_so):
        log.debug("HTTP %s", dinh_dang % doi_so)

    def _header_cors(self) -> None:
        origin = self.headers.get("Origin") or "*"
        self.send_header("Access-Control-Allow-Origin", origin)
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header(
            "Access-Control-Allow-Headers", f"Content-Type, {HEADER_TOKEN}"
        )
        # Chrome hien dai coi fetch tu trang cong cong vao 127.0.0.1 la yeu cau
        # vao mang rieng va bat phai co header nay.
        self.send_header("Access-Control-Allow-Private-Network", "true")

    def _tra(self, ma: int, than: dict | None = None) -> None:
        du_lieu = json.dumps(than or {}).encode()
        self.send_response(ma)
        self._header_cors()
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(du_lieu)))
        self.end_headers()
        self.wfile.write(du_lieu)

    def do_OPTIONS(self):
        self.send_response(204)
        self._header_cors()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        if self.path.rstrip("/") == "/ping":
            self._tra(200, {"ok": True})
            return
        self._tra(404, {"loi": "khong co duong nay"})

    def do_POST(self):
        if self.path.rstrip("/") != "/add":
            self._tra(404, {"loi": "khong co duong nay"})
            return

        if not _origin_hop_le(self.headers.get("Origin")):
            log.warning("Tu choi Origin la: %s", self.headers.get("Origin"))
            self._tra(403, {"loi": "origin khong duoc phep"})
            return

        # compare_digest de khong ro ri token qua thoi gian phan hoi.
        gui_len = self.headers.get(HEADER_TOKEN) or ""
        if not hmac.compare_digest(gui_len, self.token):
            log.warning("Tu choi yeu cau thieu hoac sai token")
            self._tra(403, {"loi": "token sai"})
            return

        try:
            dai = int(self.headers.get("Content-Length") or 0)
            than = json.loads(self.rfile.read(dai) or b"{}")
            url = than.get("url") or ""
        except (ValueError, json.JSONDecodeError):
            self._tra(400, {"loi": "body khong phai JSON hop le"})
            return

        if video_id_tu_url(url) is None:
            self._tra(400, {"loi": "khong phai link YouTube"})
            return

        if self.cau_noi is not None:
            self.cau_noi.yeu_cau_them.emit(url)
        self._tra(202, {"ok": True})


class LocalServer:
    """HTTP server nho, chi bind 127.0.0.1.

    Chay trong mot luong rieng vi serve_forever chan luong.
    """

    def __init__(self, token: str, cau_noi: CauNoi, cong: int = CONG_MAC_DINH):
        self.token = token
        self.cau_noi = cau_noi
        self.cong = cong
        self._httpd = None
        self._luong = None

    @property
    def cong_that(self) -> int:
        if self._httpd is None:
            return self.cong
        return self._httpd.server_address[1]

    def bat_dau(self) -> bool:
        """Tra False neu cong da bi chiem. Khong duoc lam sap app vi mot cong ban."""
        lop = type(
            "_BoXuLyGan",
            (_BoXuLy,),
            {"token": self.token, "cau_noi": self.cau_noi},
        )
        try:
            self._httpd = ThreadingHTTPServer(("127.0.0.1", self.cong), lop)
        except OSError as exc:
            log.warning("Khong mo duoc cong %d: %s", self.cong, exc)
            self._httpd = None
            return False

        self._luong = threading.Thread(
            target=self._httpd.serve_forever, daemon=True, name="LocalServer"
        )
        self._luong.start()
        log.info("LocalServer nghe tai 127.0.0.1:%d", self.cong_that)
        return True

    def dung(self) -> None:
        if self._httpd is not None:
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None
        if self._luong is not None:
            self._luong.join(timeout=3)
            self._luong = None
```

- [ ] **Bước 4: Chạy test để xác nhận đạt**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/test_local_server.py -v`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 5: Commit**

```bash
git add src/musicplayer/local_server.py tests/test_local_server.py
git commit -m "feat: LocalServer voi token la cua that"
```

---

### Task 4: Extension Chrome

Task này không có test tự động. Dự án chỉ có pytest; thêm cả một bộ công cụ test JavaScript cho chừng này dòng là mất cân đối. Bù lại, thiết kế đã dồn toàn bộ logic bóc URL về Python, nên phần JavaScript ở đây chỉ là lấy `location.href`, gửi tin nhắn, đổi nhãn nút.

**Files:**
- Create: `extension/manifest.json`
- Create: `extension/background.js`
- Create: `extension/content.js`
- Create: `extension/options.html`
- Create: `extension/options.js`

**Interfaces:**
- Consumes: `POST http://127.0.0.1:47823/add` với header `X-MusicPlayer-Token`, body `{"url": "..."}`
- Produces: không có gì cho Python

- [ ] **Bước 1: Viết manifest**

Tạo `extension/manifest.json`:

```json
{
  "manifest_version": 3,
  "name": "MusicPlayer - Them vao thu vien",
  "version": "1.0",
  "description": "Them video YouTube dang xem vao thu vien MusicPlayer.",
  "permissions": ["storage"],
  "host_permissions": ["http://127.0.0.1:47823/*"],
  "background": { "service_worker": "background.js" },
  "options_page": "options.html",
  "content_scripts": [
    {
      "matches": [
        "https://www.youtube.com/*",
        "https://music.youtube.com/*"
      ],
      "js": ["content.js"],
      "run_at": "document_idle"
    }
  ]
}
```

Lưu ý: `host_permissions` chỉ có `127.0.0.1`. Extension không xin quyền truy cập mạng ngoài vì nó không tải gì cả — nó chỉ là cái nút bấm gửi URL sang app.

- [ ] **Bước 2: Viết service worker**

Tạo `extension/background.js`:

```javascript
// Service worker goi HTTP, KHONG phai content script.
//
// Chrome hien dai coi fetch tu trang cong cong vao 127.0.0.1 la yeu cau vao
// mang rieng va bat phai co preflight Private Network Access. Yeu cau xuat
// phat tu origin cua extension voi host_permissions thi khong vuong CORS cua
// trang - day la khuon chuan cua Manifest v3.

const GOC = "http://127.0.0.1:47823";

async function layToken() {
  const kho = await chrome.storage.local.get("token");
  return kho.token || "";
}

async function themVaoThuVien(url) {
  const token = await layToken();
  if (!token) {
    return { ok: false, ly_do: "chua_co_token" };
  }
  try {
    const tra = await fetch(GOC + "/add", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-MusicPlayer-Token": token
      },
      body: JSON.stringify({ url: url })
    });
    if (tra.status === 202) return { ok: true };
    if (tra.status === 403) return { ok: false, ly_do: "token_sai" };
    return { ok: false, ly_do: "ma_" + tra.status };
  } catch (e) {
    return { ok: false, ly_do: "khong_ket_noi_duoc" };
  }
}

chrome.runtime.onMessage.addListener((tin, nguoi_gui, traLoi) => {
  if (tin && tin.viec === "them") {
    themVaoThuVien(tin.url).then(traLoi);
    return true; // giu kenh mo cho tra loi bat dong bo
  }
});
```

- [ ] **Bước 3: Viết content script**

Tạo `extension/content.js`:

```javascript
// Chi lay location.href, gui tin nhan, doi nhan nut.
//
// Khong tu boc video ID: viec do da don ve Python de mot cho duy nhat, test
// mot lan, ca clipboard lan LocalServer deu di qua do.

const ID_NUT = "musicplayer-them-nut";

function taoNut() {
  const nut = document.createElement("button");
  nut.id = ID_NUT;
  nut.textContent = "Thêm vào thư viện";
  nut.style.cssText =
    "margin-left:8px;padding:8px 14px;border:none;border-radius:18px;" +
    "background:#1db954;color:#121212;font-weight:600;cursor:pointer;";
  nut.addEventListener("click", async () => {
    const cu = nut.textContent;
    nut.textContent = "Đang gửi...";
    const tra = await chrome.runtime.sendMessage({
      viec: "them",
      url: location.href
    });
    const nhan = {
      chua_co_token: "Chưa dán token",
      token_sai: "Token sai",
      khong_ket_noi_duoc: "App chưa chạy"
    };
    nut.textContent = tra && tra.ok ? "Đã thêm" : (nhan[tra && tra.ly_do] || "Lỗi");
    setTimeout(() => {
      nut.textContent = cu;
    }, 3000);
  });
  return nut;
}

function chen() {
  if (document.getElementById(ID_NUT)) return;
  // YouTube doi bo cuc thuong xuyen nen thu vai cho. Khong tim thay thi thoi,
  // khong nem loi ra console - day la loai hong phai chap nhan.
  const cho =
    document.querySelector("#top-level-buttons-computed") ||
    document.querySelector("#actions #menu") ||
    document.querySelector("ytmusic-player-bar");
  if (!cho) return;
  cho.appendChild(taoNut());
}

chen();
new MutationObserver(chen).observe(document.body, {
  childList: true,
  subtree: true
});
```

- [ ] **Bước 4: Viết trang tuỳ chọn**

Tạo `extension/options.html`:

```html
<!doctype html>
<meta charset="utf-8">
<title>MusicPlayer - Tuỳ chọn</title>
<style>
  body { font-family: "Segoe UI", sans-serif; background:#121212; color:#e8e8e8;
         padding:24px; max-width:520px; }
  input { width:100%; padding:8px; background:#181818; color:#e8e8e8;
          border:1px solid #2a2a2a; border-radius:4px; }
  button { margin-top:12px; padding:8px 16px; border:none; border-radius:4px;
           background:#1db954; color:#121212; font-weight:600; cursor:pointer; }
  p { color:#9a9a9a; line-height:1.5; }
</style>
<h2>Token</h2>
<p>
  Mở MusicPlayer, chuột phải vào icon dưới khay hệ thống, chọn
  <b>Sao chép token cho extension</b>, rồi dán vào ô dưới đây.
</p>
<input id="token" type="text" placeholder="Dán token vào đây">
<button id="luu">Lưu</button>
<p id="trang_thai"></p>
<script src="options.js"></script>
```

Tạo `extension/options.js`:

```javascript
const o = document.getElementById("token");
const tt = document.getElementById("trang_thai");

chrome.storage.local.get("token").then((kho) => {
  o.value = kho.token || "";
});

document.getElementById("luu").addEventListener("click", async () => {
  await chrome.storage.local.set({ token: o.value.trim() });
  tt.textContent = "Đã lưu.";
  setTimeout(() => {
    tt.textContent = "";
  }, 2000);
});
```

- [ ] **Bước 5: Kiểm cú pháp JSON của manifest**

```bash
./.venv/Scripts/python.exe -c "import json; json.load(open('extension/manifest.json', encoding='utf-8')); print('manifest.json hop le')"
```

Mong đợi: in `manifest.json hop le`.

- [ ] **Bước 6: Commit**

```bash
git add extension/
git commit -m "feat: extension Chrome goi tu service worker"
```

---

### Task 5: Nối vào lệnh gui

**Files:**
- Modify: `src/musicplayer/cli.py`
- Modify: `tests/test_offline.py`

**Interfaces:**
- Consumes: `lay_token`, `LocalServer`, `CauNoi`, `ClipboardWatcher`, `DownloadManager.them`, `TrayIcon.yeu_cau_sao_chep_token`
- Produces: không có

- [ ] **Bước 1: Nối server, clipboard và token vào command_gui**

Trong `src/musicplayer/cli.py`, hàm `command_gui`, thêm vào khối import:

```python
    from musicplayer.config import lay_token
    from musicplayer.local_server import CauNoi, LocalServer
    from musicplayer.ui.clipboard_watcher import ClipboardWatcher
```

Ngay sau dòng `khay.show()`, thêm:

```python
    def xep_tu_url(url: str) -> None:
        from musicplayer.url_parse import video_id_tu_url

        video_id = video_id_tu_url(url)
        if video_id is None:
            return
        tai_ve.them(video_id, video_id)

    token = lay_token(library.paths)

    def sao_chep_token():
        app.clipboard().setText(token)
        if QSystemTrayIcon.supportsMessages():
            khay.showMessage(
                "MusicPlayer",
                "Đã sao chép token. Dán vào trang tuỳ chọn của extension.",
                khay.icon(),
                4000,
            )

    khay.yeu_cau_sao_chep_token.connect(sao_chep_token)

    may_chu = None
    if config.get("local_server_enabled", True):
        cau_noi = CauNoi()
        cau_noi.yeu_cau_them.connect(xep_tu_url)
        may_chu = LocalServer(token, cau_noi)
        if not may_chu.bat_dau():
            khay.showMessage(
                "MusicPlayer",
                "Cổng 47823 đang bận, extension sẽ không kết nối được.",
                khay.icon(),
                4000,
            )

    theo_doi = None
    if config.get("clipboard_watch_enabled", True):
        theo_doi = ClipboardWatcher(app.clipboard())

        def hoi_tai(video_id: str, url: str) -> None:
            if QSystemTrayIcon.supportsMessages():
                khay.showMessage(
                    "Thêm vào thư viện?",
                    "Bấm vào đây để tải bài vừa copy.",
                    khay.icon(),
                    ClipboardWatcher.HET_HAN_GIAY * 1000,
                )

        def khi_bam_thong_bao() -> None:
            video_id = theo_doi.xac_nhan()
            if video_id is not None:
                tai_ve.them(video_id, video_id)

        theo_doi.yeu_cau_hoi.connect(hoi_tai)
        khay.messageClicked.connect(khi_bam_thong_bao)
        theo_doi.bat_dau()
```

Trong hàm `thoat`, thêm trước `app.quit()`:

```python
        if may_chu is not None:
            may_chu.dung()
        if theo_doi is not None:
            theo_doi.dung()
```

Và sau `app.exec()`, cạnh các dòng dọn dẹp khác:

```python
    if may_chu is not None:
        may_chu.dung()
    if theo_doi is not None:
        theo_doi.dung()
```

- [ ] **Bước 2: Mở rộng test offline**

Thêm vào cuối `tests/test_offline.py`:

```python
def test_bat_local_server_khong_cham_mang_ngoai(library, khong_co_mang, qtbot):
    """LocalServer chi bind 127.0.0.1, khong duoc mo ra mang ngoai.

    Test nay chan socket nen neu server co goi ra ngoai se lo ngay.
    """
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    from musicplayer.local_server import CauNoi, LocalServer

    # Fixture khong_co_mang chan socket.socket, nen ThreadingHTTPServer khong
    # mo duoc. bat_dau phai tra False chu khong duoc nem - dung duong ma cong
    # bi chiem cung di qua.
    s = LocalServer("token", CauNoi(), cong=0)
    assert s.bat_dau() is False
    s.dung()


def test_boc_url_khong_cham_mang(khong_co_mang):
    from musicplayer.url_parse import video_id_tu_url

    assert video_id_tu_url("https://youtu.be/FN7ALfpGxiI") == "FN7ALfpGxiI"
```

- [ ] **Bước 3: Chạy toàn bộ test**

Chạy: `./.venv/Scripts/python.exe -m pytest tests/ -q`
Mong đợi: PASS toàn bộ.

- [ ] **Bước 4: Kiểm app mở được**

```bash
PYTHONPATH=src ./.venv/Scripts/python.exe -c "import musicplayer.cli as c; print('command_gui nap OK:', callable(c.command_gui))"
```

Mong đợi: in `command_gui nap OK: True`.

- [ ] **Bước 5: Commit**

```bash
git add src/musicplayer/cli.py tests/test_offline.py
git commit -m "feat: noi LocalServer va clipboard vao lenh gui"
```

---

### Task 6: Chạy thử đầu cuối

Task này không có test tự động — nó là bước cài extension thật vào Chrome và bấm thử.

**Files:** không sửa file nào, trừ khi phát hiện lỗi.

- [ ] **Bước 1: Mở app**

```bash
PYTHONPATH=src PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m musicplayer.cli gui
```

- [ ] **Bước 2: Thử theo dõi clipboard**

Copy một link YouTube bất kỳ. Kiểm: khay hiện thông báo hỏi; bấm vào thì bài xuất hiện ở mục "Đang tải". Copy lại **cùng link đó** thì **không** hỏi lần hai. Copy một đoạn chữ thường thì im lặng.

- [ ] **Bước 3: Lấy token**

Chuột phải icon khay, chọn "Sao chép token cho extension". Kiểm: hiện bong bóng báo đã sao chép.

- [ ] **Bước 4: Cài extension**

Mở Chrome, vào `chrome://extensions`, bật **Chế độ dành cho nhà phát triển**, bấm **Tải tiện ích đã giải nén**, chọn thư mục `D:\Claude\projects\mousike\extension`.

Bấm **Chi tiết** rồi **Tuỳ chọn tiện ích**, dán token vào, bấm Lưu.

- [ ] **Bước 5: Thử nút trên YouTube**

Mở một video trên youtube.com. Kiểm:
- Nút "Thêm vào thư viện" xuất hiện cạnh nút Like
- Bấm vào thì đổi thành "Đã thêm"
- Bài xuất hiện ở mục "Đang tải" của app và tải xong

Nếu nút không xuất hiện: YouTube đã đổi bố cục, bộ chọn CSS trong `content.js` cần sửa. Mở DevTools, tìm phần tử chứa nút Like, cập nhật `chen()`.

Nếu nút báo "App chưa chạy" trong khi app đang chạy: mở DevTools của service worker (từ `chrome://extensions`, bấm "Service worker") và đọc lỗi — nhiều khả năng là Private Network Access.

- [ ] **Bước 6: Thử token sai**

Vào tuỳ chọn extension, sửa token thành chuỗi bậy, lưu, rồi bấm nút trên YouTube. Kiểm: nút báo "Token sai".

Sửa lại token đúng sau khi thử xong.

- [ ] **Bước 7: Kiểm log**

```bash
type data\logs\app.log
```

Kiểm: có dòng `LocalServer nghe tai 127.0.0.1:47823`, và **không có chuỗi nào bắt đầu bằng `AIza`**.

- [ ] **Bước 8: Chạy lại toàn bộ test**

```bash
./.venv/Scripts/python.exe -m pytest tests/ -q
```

- [ ] **Bước 9: Cập nhật ghi chép và commit**

Ghi vào `docs/superpowers/notes/moi-truong.md` kết quả thử extension, nhất là chuyện Private Network Access có gây phiền không.

```bash
git add -A
git commit -m "chore: chay thu dau cuoi ke hoach 3b"
```

---

## Sau kế hoạch này

**3c** — cập nhật yt-dlp lúc chạy với cờ `--use-bundled-ytdlp` để quay về bản cũ, và đóng gói portable bằng PyInstaller ở chế độ một thư mục. Đây là phần rủi ro nhất cả dự án: đóng băng PySide6 cùng cơ chế nạp plugin của yt-dlp rất dễ vỡ.
