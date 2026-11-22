"""Trang Cai dat.

Truoc ban nay ba cong tac chi sua duoc bang cach mo config.json bang tay -
kha bat tien cho mot app da dong goi portable.

Doi la luu ngay, khong co nut Luu. Mot nut Luu tao ra trang thai "da doi nhung
chua luu" ma nguoi dung phai nho. Ngoai le: khoa API luu khi roi o, vi luu
tung ky tu la vo nghia.
"""

from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from musicplayer import PHIEN_BAN
from musicplayer.app_update import (
    LoiCapNhat,
    ThongTinCapNhat,
    khoi_chay_cap_nhat_windows,
    kiem_tra_cap_nhat,
)
from musicplayer.config import ghi_khoa, lay_token, load_config
from musicplayer.library import Library
from musicplayer.paths import thu_muc_app
from musicplayer.ui.motion import CongTacBatTat, NutCoPhanHoi
from musicplayer.ui.theme import SO_DO


class _LuongKiemTraCapNhat(QThread):
    xong = Signal(object, str)  # (ThongTinCapNhat | None, loi)

    def __init__(self, token: str = "", parent=None):
        super().__init__(parent)
        self._token = token

    def run(self) -> None:
        try:
            thong_tin = kiem_tra_cap_nhat(token=self._token)
            self.xong.emit(thong_tin, "")
        except LoiCapNhat as exc:
            self.xong.emit(None, str(exc))
        except Exception as exc:
            self.xong.emit(None, f"Không kiểm tra được cập nhật: {exc}")


class _LuongTaiCapNhat(QThread):
    tien_trinh = Signal(int, int)
    xong = Signal(bool, str)  # (ok, thong_diep)

    def __init__(self, thong_tin: ThongTinCapNhat, token: str = "", parent=None):
        super().__init__(parent)
        self._thong_tin = thong_tin
        self._token = token

    def run(self) -> None:
        try:
            khoi_chay_cap_nhat_windows(
                self._thong_tin,
                thu_muc_app(),
                token=self._token,
                bao_tien_trinh=lambda da, tong: self.tien_trinh.emit(da, tong),
            )
            self.xong.emit(True, "Đang cài bản mới và mở lại ứng dụng...")
        except LoiCapNhat as exc:
            self.xong.emit(False, str(exc))
        except Exception as exc:
            self.xong.emit(False, f"Cập nhật thất bại: {exc}")


def doc_duoc(so_byte: int) -> str:
    """Doi so byte thanh chuoi doc duoc."""
    for don_vi, nguong in (("GB", 1024**3), ("MB", 1024**2), ("KB", 1024)):
        if so_byte >= nguong:
            return f"{so_byte / nguong:.1f} {don_vi}"
    return f"{so_byte} B"


def dung_luong_thu_muc(thu_muc: Path) -> tuple[int, int]:
    """Tra ve (so file, tong byte).

    Cong theo FILE THAT chu khong theo ban ghi database: file mo coi cung
    chiem cho that, va do chinh la luc nguoi dung can biet de bam Don.
    """
    so, tong = 0, 0
    if not Path(thu_muc).is_dir():
        return 0, 0
    for tep in Path(thu_muc).rglob("*"):
        if tep.is_file():
            so += 1
            tong += tep.stat().st_size
    return so, tong


class SettingsPage(QWidget):
    da_doi_thu_muc = Signal()
    da_don_thu_vien = Signal()
    yeu_cau_thoat_de_cap_nhat = Signal()
    tim_thay_cap_nhat = Signal(object)

    def __init__(self, library: Library, parent=None):
        super().__init__(parent)
        self.library = library
        # Dung cac cong tac luc nap KHONG duoc dem theo mot lan ghi config.
        self._dang_nap = True
        self._da_nap_dung_luong = False
        self._thong_tin_cap_nhat: ThongTinCapNhat | None = None
        self._luong_kiem_tra: _LuongKiemTraCapNhat | None = None
        self._luong_tai_cap_nhat: _LuongTaiCapNhat | None = None
        # Hai ham hoi trang thai, cua so chinh noi vao. Mac dinh khong chan:
        # test va CLI khong co playback lan download manager.
        self._dang_phat = lambda: False
        self._dang_tai = lambda: False

        goc = QVBoxLayout(self)
        goc.setContentsMargins(0, 0, 0, 0)
        goc.setSpacing(SO_DO["le"])

        cuon = QScrollArea()
        cuon.setWidgetResizable(True)
        cuon.setFrameShape(QScrollArea.Shape.NoFrame)
        ben_trong = QWidget()
        self._cot = QVBoxLayout(ben_trong)
        self._cot.setContentsMargins(0, 0, SO_DO["le"], 0)
        self._cot.setSpacing(SO_DO["le_lon"])
        cuon.setWidget(ben_trong)
        goc.addWidget(cuon, 1)

        config = load_config(library.paths)
        self._nhom_thu_vien()
        self._nhom_tai_nhac(config)
        self._nhom_tich_hop(config)
        self._nhom_ban_phim(config)
        self._nhom_cap_nhat(config)
        self._cot.addStretch(1)

        # Khong quet thu muc nhac ngay trong __init__ de khoi dong app nhanh hon;
        # chi quet khi nguoi dung that su mo trang Cai dat (showEvent / doi_muc).
        self._dang_nap = False

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if not self._da_nap_dung_luong:
            self.nap_lai_dung_luong()

    # --- dung khoi ------------------------------------------------------

    def _the(self, tieu_de: str) -> QVBoxLayout:
        nhom = QVBoxLayout()
        nhom.setContentsMargins(0, 0, 0, 0)
        nhom.setSpacing(6)

        nhan = QLabel(tieu_de)
        nhan.setObjectName("tieu_de_nhom")
        nhom.addWidget(nhan)

        the = QWidget()
        the.setObjectName("the_nhom")
        trong = QVBoxLayout(the)
        trong.setContentsMargins(SO_DO["le"], SO_DO["le"], SO_DO["le"], SO_DO["le"])
        trong.setSpacing(SO_DO["le_nho"])
        nhom.addWidget(the)

        self._cot.addLayout(nhom)
        return trong

    def _cong_tac(
        self, trong, nhan: str, khoa: str, bat: bool, ghi_chu: str = ""
    ) -> QCheckBox:
        o = CongTacBatTat(nhan)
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

    def _nut(self, chu: str) -> QPushButton:
        """Nut khong bao gio gian het chieu ngang.

        QPushButton mac dinh co the gian. Nhan ben canh an di thi nut thanh
        muc duy nhat trong hang va layout gian no ra thanh mot thanh chan
        ngang the - da gap dung loi nay hai lan, mot o nut "Them nhac".
        """
        n = NutCoPhanHoi(chu)
        n.setCursor(Qt.CursorShape.PointingHandCursor)
        n.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        return n

    def _bao(self, chu: str) -> None:
        """Dat chu cho dong ket qua, an di khi rong."""
        self.nhan_ket_qua_don.setText(chu)
        self.nhan_ket_qua_don.setVisible(bool(chu))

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
        self.nut_doi_thu_muc = self._nut("Đổi thư mục...")
        self.nut_doi_thu_muc.clicked.connect(self._on_bam_doi_thu_muc)

        hang = QHBoxLayout()
        hang.setContentsMargins(0, 0, 0, 0)
        hang.setSpacing(SO_DO["le_nho"])
        hang.addWidget(self.nhan_thu_muc, 1)
        hang.addWidget(self.nut_doi_thu_muc)
        trong.addLayout(hang)

        self.nhan_dung_luong = QLabel("")
        self.nhan_dung_luong.setObjectName("chu_mo")
        trong.addWidget(self.nhan_dung_luong)

        self.nut_don = self._nut("Dọn thư viện")
        self.nut_don.clicked.connect(self._on_don)
        self.nhan_ket_qua_don = QLabel("")
        self.nhan_ket_qua_don.setObjectName("chu_mo")
        self.nhan_ket_qua_don.setWordWrap(True)
        # Nhan rong van chiem chieu cao, de the hut ra mot khoang trong.
        self.nhan_ket_qua_don.setVisible(False)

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

        self.nut_hien_khoa = self._nut("Hiện")
        self.nut_hien_khoa.setCheckable(True)
        self.nut_hien_khoa.toggled.connect(self._on_hien_khoa)

        hang = QHBoxLayout()
        hang.setContentsMargins(0, 0, 0, 0)
        hang.setSpacing(SO_DO["le_nho"])
        hang.addWidget(self.o_khoa_api, 1)
        hang.addWidget(self.nut_hien_khoa)
        trong.addLayout(hang)

        ghi_chu = QLabel("Lấy ở console.cloud.google.com, bật YouTube Data API v3.")
        ghi_chu.setObjectName("chu_mo")
        ghi_chu.setWordWrap(True)
        trong.addWidget(ghi_chu)

        self.cong_tac_cookie = self._cong_tac(
            trong,
            "Đọc playlist riêng tư bằng đăng nhập Chrome",
            "playlist_dung_chrome_cookie",
            config.get("playlist_dung_chrome_cookie", False),
            "Chỉ bật nếu cần playlist riêng tư. Đóng Chrome trước khi tải, nếu không "
            "Chrome đang khoá file cookie và việc đọc sẽ thất bại.",
        )

    def _nhom_tich_hop(self, config: dict) -> None:
        trong = self._the("TÍCH HỢP")

        self.cong_tac_server = self._cong_tac(
            trong,
            "Nhận bài từ tiện ích Chrome",
            "local_server_enabled",
            config.get("local_server_enabled", True),
            "Mở cổng 47823 chỉ trên máy này. Cần mở lại app sau khi đổi.",
        )

        self.nut_sao_token = self._nut("Sao chép token cho tiện ích")
        self.nut_sao_token.clicked.connect(self._on_sao_token)
        self.nhan_token = QLabel("")
        self.nhan_token.setObjectName("chu_mo")
        self.nhan_token.setWordWrap(True)
        self.nhan_token.setVisible(False)

        hang = QHBoxLayout()
        hang.setContentsMargins(0, 0, 0, 0)
        hang.setSpacing(SO_DO["le_nho"])
        hang.addWidget(self.nut_sao_token)
        hang.addWidget(self.nhan_token, 100)
        # Nhan ben canh an di thi nut thanh muc duy nhat trong hang va layout
        # gian no het chieu ngang. Da gap dung loi nay o nut "Them nhac".
        hang.addStretch(1)
        trong.addLayout(hang)

        self.cong_tac_clipboard = self._cong_tac(
            trong,
            "Hỏi khi copy link YouTube",
            "clipboard_watch_enabled",
            config.get("clipboard_watch_enabled", True),
        )

        self.cong_tac_overlay = self._cong_tac(
            trong,
            "Hiện thanh điều khiển nổi ở góc màn hình khi thu gọn",
            "mini_overlay_enabled",
            config.get("mini_overlay_enabled", True),
            "Đổi bài, dừng nhạc và chỉnh âm lượng nhanh mà không cần mở lại cửa sổ.",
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

    def _nhom_cap_nhat(self, config: dict) -> None:
        trong = self._the("CẬP NHẬT ỨNG DỤNG")

        self.nhan_phien_ban = QLabel(f"Phiên bản hiện tại: v{PHIEN_BAN}")
        self.nhan_phien_ban.setObjectName("duong_dan")
        trong.addWidget(self.nhan_phien_ban)

        self.nut_kiem_tra_cap_nhat = self._nut("Kiểm tra cập nhật")
        self.nut_kiem_tra_cap_nhat.clicked.connect(self._on_kiem_tra_cap_nhat)

        self.nut_cap_nhat_ngay = self._nut("Cập nhật ngay")
        self.nut_cap_nhat_ngay.setObjectName("nut_chinh")
        self.nut_cap_nhat_ngay.setVisible(False)
        self.nut_cap_nhat_ngay.clicked.connect(self._on_cap_nhat_ngay)

        hang_nut = QHBoxLayout()
        hang_nut.setContentsMargins(0, 0, 0, 0)
        hang_nut.setSpacing(SO_DO["le_nho"])
        hang_nut.addWidget(self.nut_kiem_tra_cap_nhat)
        hang_nut.addWidget(self.nut_cap_nhat_ngay)
        hang_nut.addStretch(1)
        trong.addLayout(hang_nut)

        self.nhan_cap_nhat = QLabel("")
        self.nhan_cap_nhat.setObjectName("chu_mo")
        self.nhan_cap_nhat.setWordWrap(True)
        self.nhan_cap_nhat.setVisible(False)
        trong.addWidget(self.nhan_cap_nhat)

        self.o_github_token = QLineEdit(config.get("github_token", ""))
        self.o_github_token.setEchoMode(QLineEdit.EchoMode.Password)
        self.o_github_token.setPlaceholderText(
            "GitHub token (tuỳ chọn — chỉ cần nếu kho riêng tư)"
        )
        self.o_github_token.editingFinished.connect(self._on_luu_github_token)
        trong.addWidget(self.o_github_token)

        ghi_chu = QLabel(
            "Cập nhật trực tiếp không mất thư viện nhạc hay playlist. "
            "Hoặc tải MousikeSetup.exe chạy đè lên bản cũ."
        )
        ghi_chu.setObjectName("chu_mo")
        ghi_chu.setWordWrap(True)
        trong.addWidget(ghi_chu)

    # --- hanh dong ------------------------------------------------------

    def _on_luu_github_token(self) -> None:
        self._ghi("github_token", self.o_github_token.text().strip())

    def _bao_cap_nhat(self, chu: str) -> None:
        self.nhan_cap_nhat.setText(chu)
        self.nhan_cap_nhat.setVisible(bool(chu))

    def dat_thong_tin_cap_nhat(self, thong_tin: ThongTinCapNhat | None) -> None:
        self._thong_tin_cap_nhat = thong_tin
        if thong_tin is not None:
            self.nut_cap_nhat_ngay.setText(f"Cập nhật lên v{thong_tin.phien_ban}")
            self.nut_cap_nhat_ngay.setVisible(True)
            self._bao_cap_nhat(
                f"Đã có phiên bản mới v{thong_tin.phien_ban}. Bấm để tải và cập nhật ngay."
            )
        else:
            self.nut_cap_nhat_ngay.setVisible(False)

    def _on_kiem_tra_cap_nhat(self) -> None:
        if self._luong_kiem_tra is not None and self._luong_kiem_tra.isRunning():
            return
        self.nut_kiem_tra_cap_nhat.setEnabled(False)
        self._bao_cap_nhat("Đang kiểm tra bản mới trên GitHub...")
        token = self.o_github_token.text().strip()
        luong = _LuongKiemTraCapNhat(token=token, parent=self)
        luong.xong.connect(self._on_kiem_tra_xong)
        self._luong_kiem_tra = luong
        luong.start()

    def _on_kiem_tra_xong(self, thong_tin, loi: str) -> None:
        self.nut_kiem_tra_cap_nhat.setEnabled(True)
        if loi:
            self._bao_cap_nhat(loi)
            return
        if thong_tin is None:
            self.dat_thong_tin_cap_nhat(None)
            self._bao_cap_nhat(f"Bạn đang dùng phiên bản mới nhất (v{PHIEN_BAN}).")
            return
        self.dat_thong_tin_cap_nhat(thong_tin)
        self.tim_thay_cap_nhat.emit(thong_tin)

    def _on_cap_nhat_ngay(self) -> None:
        if self._thong_tin_cap_nhat is None:
            return
        if self._luong_tai_cap_nhat is not None and self._luong_tai_cap_nhat.isRunning():
            return
        self.nut_cap_nhat_ngay.setEnabled(False)
        self.nut_kiem_tra_cap_nhat.setEnabled(False)
        self._bao_cap_nhat(
            f"Đang tải bản cập nhật v{self._thong_tin_cap_nhat.phien_ban}..."
        )
        token = self.o_github_token.text().strip()
        luong = _LuongTaiCapNhat(
            self._thong_tin_cap_nhat, token=token, parent=self
        )
        luong.tien_trinh.connect(self._on_tien_trinh_cap_nhat)
        luong.xong.connect(self._on_tai_cap_nhat_xong)
        self._luong_tai_cap_nhat = luong
        luong.start()

    def _on_tien_trinh_cap_nhat(self, da_tai: int, tong: int) -> None:
        if tong > 0:
            pct = min(100, int(da_tai * 100 / tong))
            self._bao_cap_nhat(
                f"Đang tải cập nhật... {pct}% ({doc_duoc(da_tai)} / {doc_duoc(tong)})"
            )
        else:
            self._bao_cap_nhat(f"Đang tải cập nhật... {doc_duoc(da_tai)}")

    def _on_tai_cap_nhat_xong(self, ok: bool, thong_diep: str) -> None:
        self._bao_cap_nhat(thong_diep)
        if ok:
            self.yeu_cau_thoat_de_cap_nhat.emit()
        else:
            self.nut_cap_nhat_ngay.setEnabled(True)
            self.nut_kiem_tra_cap_nhat.setEnabled(True)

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
        self.nhan_token.setVisible(True)

    def _on_don(self) -> None:
        ket_qua = self.library.cleanup_orphans()
        phan = []
        so_nhap = 0
        if ket_qua.ban_ghi_da_xoa:
            phan.append(f"xoá {len(ket_qua.ban_ghi_da_xoa)} bản ghi mất file")
        if ket_qua.file_mo_coi:
            so_nhap = self.library.nhap_lai_file_mo_coi(ket_qua.file_mo_coi)
            phan.append(f"nhập lại {so_nhap} file lạ")
        self._bao(("Đã " + ", ".join(phan) + ".") if phan else "Không có gì để dọn.")
        self.nap_lai_dung_luong()
        if ket_qua.ban_ghi_da_xoa or so_nhap:
            self.da_don_thu_vien.emit()

    def nap_lai_dung_luong(self) -> None:
        self._da_nap_dung_luong = True
        so, tong = dung_luong_thu_muc(self.library.paths.music_dir)
        self.nhan_dung_luong.setText(f"{so} file · {doc_duoc(tong)}")
        self.nhan_thu_muc.setText(str(self.library.paths.music_dir))

    # --- doi thu muc ----------------------------------------------------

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
            self._bao(ly_do)
            return ly_do

        cu = self.library.paths.music_dir
        ket_qua = chuyen(cu, Path(duong), bao_tien_trinh=self._bao_tien_trinh)
        if not ket_qua.ok:
            self._bao(ket_qua.ly_do)
            return ket_qua.ly_do

        self.library.paths = ap_dung_music_dir(self.library.paths, duong)
        self._ghi("music_dir", duong)
        self.nap_lai_dung_luong()
        self._bao(f"Đã chuyển {ket_qua.so_file} file sang thư mục mới.")
        self.da_doi_thu_muc.emit()
        return ""

    def _bao_tien_trinh(self, da: int, tong: int) -> None:
        from PySide6.QtWidgets import QApplication

        self._bao(f"Đang chuyển {da}/{tong} file...")
        app = QApplication.instance()
        if app is not None:
            app.processEvents()

    def _on_bam_doi_thu_muc(self) -> None:
        from PySide6.QtWidgets import QFileDialog

        ly_do = self.ly_do_khong_doi_duoc()
        if ly_do:
            self._bao(ly_do)
            return
        duong = QFileDialog.getExistingDirectory(
            self, "Chọn thư mục nhạc mới", str(self.library.paths.music_dir)
        )
        if not duong:
            return
        self.nut_doi_thu_muc.setEnabled(False)
        try:
            self.doi_thu_muc(duong)
        finally:
            self.nut_doi_thu_muc.setEnabled(True)
