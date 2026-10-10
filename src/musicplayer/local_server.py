import hmac
import json
import logging
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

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


class TapVideoDaCo:
    """Ban chup cac video da co trong thu vien, doc duoc tu luong server.

    Luong chinh cap nhat ban chup khi thu vien doi (khoi dong, moi bai tai
    xong). Luong server chi doc, khong bao gio cham database. Khoa de viec
    thay the tap khong xen vao luc dang doc.
    """

    def __init__(self, video_ids=()):
        self._khoa = threading.Lock()
        self._ids: frozenset[str] = frozenset(video_ids)

    def cap_nhat(self, video_ids) -> None:
        with self._khoa:
            self._ids = frozenset(video_ids)

    def __call__(self, video_id: str) -> bool:
        with self._khoa:
            return video_id in self._ids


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
    da_co = None  # callable(video_id) -> bool, thread-safe (TapVideoDaCo)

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

    def _xac_thuc(self) -> bool:
        """Kiem Origin va token. Tra False thi da tu gui 403, nguoi goi chi can return."""
        if not _origin_hop_le(self.headers.get("Origin")):
            log.warning("Tu choi Origin la: %s", self.headers.get("Origin"))
            self._tra(403, {"loi": "origin khong duoc phep"})
            return False
        # compare_digest de khong ro ri token qua thoi gian phan hoi.
        gui_len = self.headers.get(HEADER_TOKEN) or ""
        if not hmac.compare_digest(gui_len, self.token):
            log.warning("Tu choi yeu cau thieu hoac sai token")
            self._tra(403, {"loi": "token sai"})
            return False
        return True

    def _da_co(self, url: str) -> bool:
        vid = video_id_tu_url(url)
        return vid is not None and self.da_co is not None and self.da_co(vid)

    def do_GET(self):
        duong = urlparse(self.path)
        if duong.path.rstrip("/") == "/ping":
            self._tra(200, {"ok": True})
            return
        if duong.path.rstrip("/") == "/status":
            if not self._xac_thuc():
                return
            # Extension gui link trong query thay vi tu boc video ID, de van
            # chi co mot cho boc ID (url_parse.py).
            url = (parse_qs(duong.query).get("url") or [""])[0]
            if video_id_tu_url(url) is None:
                self._tra(400, {"loi": "khong phai link YouTube"})
                return
            self._tra(200, {"da_co": self._da_co(url)})
            return
        self._tra(404, {"loi": "khong co duong nay"})

    def do_POST(self):
        if self.path.rstrip("/") != "/add":
            self._tra(404, {"loi": "khong co duong nay"})
            return

        # Doc het body TRUOC khi tra loi, ke ca khi sap tu choi. Neu tra 403 khi
        # body chua doc xong, Windows dong socket giua chung va client nhan
        # ConnectionAborted (da thay 1/3 lan chay test).
        try:
            dai = int(self.headers.get("Content-Length") or 0)
            du_lieu = self.rfile.read(dai)
        except (ValueError, OSError):
            du_lieu = b""

        if not self._xac_thuc():
            return

        try:
            than = json.loads(du_lieu or b"{}")
            url = than.get("url") or ""
        except (ValueError, json.JSONDecodeError, AttributeError):
            self._tra(400, {"loi": "body khong phai JSON hop le"})
            return

        if video_id_tu_url(url) is None:
            self._tra(400, {"loi": "khong phai link YouTube"})
            return

        # Bai da co thi khong xep lai. Tra 200 de extension hien "Da co" thay vi
        # "Da them" - truoc day 202 luon, va nut bao sai.
        if self._da_co(url):
            self._tra(200, {"ok": True, "da_co": True})
            return

        if self.cau_noi is not None:
            self.cau_noi.yeu_cau_them.emit(url)
        self._tra(202, {"ok": True, "da_co": False})


class _MayChu(ThreadingHTTPServer):
    """ThreadingHTTPServer nhung KHONG bat SO_REUSEADDR.

    Mac dinh http.server bat co do. Tren Unix no chi cho phep dung lai cong
    con dong o trang thai TIME_WAIT, nhung tren Windows no cho phep bind DE
    LEN mot cong dang co nguoi dung. Hau qua: mo app lan hai se bind thanh
    cong len cung cong, va yeu cau cua extension se roi vao ban sao nao khong
    doan duoc.

    Tat di thi bind lan hai bi tu choi dung voi WSAEADDRINUSE, va bat_dau tra
    False nhu thiet ke.
    """

    allow_reuse_address = False


class LocalServer:
    """HTTP server nho, chi bind 127.0.0.1.

    Chay trong mot luong rieng vi serve_forever chan luong.
    """

    def __init__(
        self,
        token: str,
        cau_noi: CauNoi,
        cong: int = CONG_MAC_DINH,
        da_co=None,
    ):
        self.token = token
        self.cau_noi = cau_noi
        self.cong = cong
        # Mac dinh khong ai tra loi "da co": giu hanh vi cu cho test cu.
        self.da_co = da_co
        self._httpd = None
        self._luong = None

    @property
    def cong_that(self) -> int:
        if self._httpd is None:
            return self.cong
        return self._httpd.server_address[1]

    def bat_dau(self) -> bool:
        """Tra False neu cong da bi chiem.

        Khong duoc lam sap app vi mot cong ban: app van chay binh thuong, chi
        la extension se bao "App chua chay".
        """
        lop = type(
            "_BoXuLyGan",
            (_BoXuLy,),
            {
                "token": self.token,
                "cau_noi": self.cau_noi,
                # staticmethod: neu la ham thuong thi lop se bien no thanh
                # method va truyen self vao lam doi so dau tien.
                "da_co": staticmethod(self.da_co) if self.da_co else None,
            },
        )
        try:
            self._httpd = _MayChu(("127.0.0.1", self.cong), lop)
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
