"""Trang Cai dat theo bo cuc mot cot toi gian (khong dong khung card, khong chu IN HOA)."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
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
from musicplayer.audio_pcm import EQ_BANDS, MAX_CROSSFADE_SEC, audio_options
from musicplayer.config import ghi_khoa, lay_token, load_config
from musicplayer.library import Library
from musicplayer.paths import thu_muc_app
from musicplayer.ui.motion import CongTacBatTat, NutCoPhanHoi
from musicplayer.ui.theme import (
    SO_DO,
    TEN_CHE_DO,
    TEN_KIEU_NEN,
    TEN_MAU_NHAN,
    anh_xa_cau_hinh_mau,
    anh_xa_kieu_nen,
)


class _LuongKiemTraCapNhat(QThread):
    xong = Signal(object, str)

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
    xong = Signal(bool, str)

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
    """Tra ve (so file, tong byte)."""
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
    da_doi_giao_dien = Signal()
    da_doi_am_thanh = Signal(dict)
    yeu_cau_thoat_de_cap_nhat = Signal()
    tim_thay_cap_nhat = Signal(object)

    def __init__(self, library: Library, parent=None):
        super().__init__(parent)
        self.library = library
        self._dang_nap = True
        self._da_nap_dung_luong = False
        self._thong_tin_cap_nhat: ThongTinCapNhat | None = None
        self._luong_kiem_tra: _LuongKiemTraCapNhat | None = None
        self._luong_tai_cap_nhat: _LuongTaiCapNhat | None = None
        self._dang_phat = lambda: False
        self._dang_tai = lambda: False

        goc = QVBoxLayout(self)
        goc.setContentsMargins(0, 0, 0, 0)
        goc.setSpacing(SO_DO["le"])

        cuon = QScrollArea()
        cuon.setWidgetResizable(True)
        cuon.setFrameShape(QScrollArea.Shape.NoFrame)

        ben_trong = QWidget()
        ben_trong.setObjectName("khung_cuon_ben_trong")
        boc_giua = QHBoxLayout(ben_trong)
        boc_giua.setContentsMargins(0, 4, SO_DO["le"], 16)

        cot_gioi_han = QWidget()
        cot_gioi_han.setObjectName("hop_trong")
        cot_gioi_han.setMaximumWidth(680)
        self._cot = QVBoxLayout(cot_gioi_han)
        self._cot.setContentsMargins(0, 0, 0, 0)
        self._cot.setSpacing(14)

        boc_giua.addWidget(cot_gioi_han, 1)
        boc_giua.addStretch(0)
        cuon.setWidget(ben_trong)
        goc.addWidget(cuon, 1)

        config = load_config(library.paths)
        self._nhom_giao_dien(config)
        self._nhom_am_thanh(config)
        self._nhom_thu_vien(config)
        self._nhom_tai_nhac(config)
        self._nhom_tich_hop(config)
        self._nhom_ban_phim(config)
        self._nhom_cap_nhat(config)
        self._cot.addStretch(1)

        self._dang_nap = False

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if not self._da_nap_dung_luong:
            self.nap_lai_dung_luong()

    def _the(self, tieu_de: str) -> QVBoxLayout:
        if self._cot.count() > 0:
            ke = QFrame()
            ke.setObjectName("duong_ke_ngang")
            ke.setFrameShape(QFrame.Shape.HLine)
            self._cot.addWidget(ke)

        nhom = QVBoxLayout()
        nhom.setContentsMargins(0, 4, 0, 4)
        nhom.setSpacing(10)

        nhan = QLabel(tieu_de)
        nhan.setObjectName("tieu_de_nhom_cai_dat")
        nhom.addWidget(nhan)

        trong = QVBoxLayout()
        trong.setContentsMargins(0, 0, 0, 0)
        trong.setSpacing(SO_DO["le_nho"])
        nhom.addLayout(trong)

        self._cot.addLayout(nhom)
        return trong

    def _cong_tac(
        self, trong, nhan: str, khoa: str, bat: bool, ghi_chu: str = ""
    ) -> QCheckBox:
        o = CongTacBatTat(nhan)
        o.setChecked(bool(bat))
        o.setCursor(Qt.CursorShape.PointingHandCursor)
        o.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        o.toggled.connect(lambda v, k=khoa: self._ghi(k, bool(v)))
        trong.addWidget(o)
        if ghi_chu:
            n = QLabel(ghi_chu)
            n.setObjectName("chu_mo")
            n.setWordWrap(True)
            trong.addWidget(n)
        return o

    def _nut(self, chu: str) -> QPushButton:
        n = NutCoPhanHoi(chu)
        n.setCursor(Qt.CursorShape.PointingHandCursor)
        n.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        n.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        return n

    def _bao(self, chu: str) -> None:
        self.nhan_ket_qua_don.setText(chu)
        self.nhan_ket_qua_don.setVisible(bool(chu))

    def _ghi(self, khoa: str, gia_tri) -> None:
        if self._dang_nap:
            return
        config = ghi_khoa(self.library.paths, khoa, gia_tri)
        if khoa.startswith("audio_"):
            self.da_doi_am_thanh.emit(config)

    def _nhom_am_thanh(self, config: dict) -> None:
        gains, gapless, fade, replaygain, adaptive_fade = audio_options(config)
        trong = self._the("Âm thanh và Crossfade")
        self._cong_tac(trong, "Phát liền mạch (Gapless)", "audio_gapless", gapless)
        self._cong_tac(
            trong, "Chuẩn hóa âm lượng (ReplayGain)", "audio_replaygain", replaygain,
            "Tự đo âm lượng trong nền khi tệp chưa có thông tin ReplayGain.",
        )

        form = QFormLayout()
        crossfade = QSpinBox()
        crossfade.setAccessibleName("Chuyển bài mượt (Crossfade)")
        crossfade.setRange(0, MAX_CROSSFADE_SEC)
        crossfade.setSpecialValueText("Tắt")
        crossfade.setSuffix(" giây")
        crossfade.setValue(fade)
        crossfade.valueChanged.connect(lambda value: self._ghi("audio_crossfade_sec", value))
        form.addRow("Chuyển bài mượt (Crossfade)", crossfade)
        trong.addLayout(form)
        hint = QLabel("Đặt từ 1 đến 10 giây để trộn hai bài. Đặt 0 để tắt.")
        hint.setWordWrap(True)
        hint.setObjectName("chu_mo")
        trong.addWidget(hint)

        adaptive = self._cong_tac(
            trong, "Crossfade thích ứng", "audio_adaptive_crossfade", adaptive_fade,
            "Giảm hụt âm lượng giữa hai bài bằng cách phân tích tín hiệu trên máy.",
        )
        adaptive.setEnabled(fade > 0)
        crossfade.valueChanged.connect(lambda seconds: adaptive.setEnabled(seconds > 0))
        beatmatch = self._cong_tac(
            trong, "Căn nhịp khi chuyển bài", "audio_beatmatch_crossfade",
            config.get("audio_beatmatch_crossfade", False) is True,
            "Khi tự chuyển bài, app căn phách và chuyển dần tiếng bass nếu hai bài có nhịp tương thích.",
        )
        beatmatch.setEnabled(fade > 0)
        crossfade.valueChanged.connect(lambda seconds: beatmatch.setEnabled(seconds > 0))

        trong.addWidget(QLabel("Equalizer"))
        bands = QHBoxLayout()
        controls = []
        for frequency, gain in zip(EQ_BANDS, gains):
            column = QVBoxLayout()
            label = f"{frequency / 1000:g} kHz" if frequency >= 1000 else f"{frequency} Hz"
            control = QSpinBox()
            control.setAccessibleName(f"Equalizer {label} (dB)")
            control.setRange(-12, 12)
            control.setValue(gain)
            control.valueChanged.connect(lambda _: self._ghi(
                "audio_eq_db", [band.value() for band in controls],
            ))
            controls.append(control)
            column.addWidget(QLabel(label))
            column.addWidget(control)
            bands.addLayout(column)
        trong.addLayout(bands)
        reset = self._nut("Đặt lại Equalizer")

        def reset_eq():
            for control in controls:
                blocked = control.blockSignals(True)
                control.setValue(0)
                control.blockSignals(blocked)
            self._ghi("audio_eq_db", [0] * len(controls))

        reset.clicked.connect(reset_eq)
        trong.addWidget(reset)

    def _nhom_giao_dien(self, config: dict) -> None:
        trong = self._the("Giao diện")
        che_do_luu, mau_luu = anh_xa_cau_hinh_mau(config)

        nhan_cd = QLabel("Chế độ màu")
        nhan_cd.setObjectName("chu_vua")
        trong.addWidget(nhan_cd)

        self._nut_che_do: dict[str, QPushButton] = {}
        hang_cd = QHBoxLayout()
        hang_cd.setContentsMargins(0, 0, 0, 0)
        hang_cd.setSpacing(SO_DO["le_nho"])
        for khoa, nhan in TEN_CHE_DO.items():
            nut = self._nut(nhan)
            nut.setObjectName("nut_loc_nho")
            nut.setCheckable(True)
            nut.setChecked(khoa == che_do_luu)
            nut.clicked.connect(lambda _=False, k=khoa: self._on_chon_che_do(k))
            self._nut_che_do[khoa] = nut
            hang_cd.addWidget(nut)
        hang_cd.addStretch(1)
        trong.addLayout(hang_cd)

        nhan_mn = QLabel("Màu nhấn")
        nhan_mn.setObjectName("chu_vua")
        trong.addWidget(nhan_mn)

        self._nut_mau_nhan: dict[str, QPushButton] = {}
        hang_mn = QHBoxLayout()
        hang_mn.setContentsMargins(0, 0, 0, 0)
        hang_mn.setSpacing(SO_DO["le_nho"])
        for khoa, nhan in TEN_MAU_NHAN.items():
            nut = self._nut(nhan)
            nut.setObjectName("nut_loc_nho")
            nut.setCheckable(True)
            nut.setChecked(khoa == mau_luu)
            nut.clicked.connect(lambda _=False, k=khoa: self._on_chon_mau_nhan(k))
            self._nut_mau_nhan[khoa] = nut
            hang_mn.addWidget(nut)
        hang_mn.addStretch(1)
        trong.addLayout(hang_mn)

        # Tuong thich nguoc ten thuoc tinh cu cho test.
        self._nut_theme: dict[str, QPushButton] = {
            "obsidian": self._nut_mau_nhan["cobalt"],
            "violet": self._nut_mau_nhan["violet"],
            "emerald": self._nut_mau_nhan["emerald"],
            "amber": self._nut_mau_nhan["amber"],
            "rose": self._nut_mau_nhan["coral"],
        }

        self.cong_tac_mau_dong = self._cong_tac(
            trong,
            "Nhuộm nền Đang phát và điểm nhấn theo ảnh bìa",
            "mau_nhan_tu_dong",
            config.get("mau_nhan_tu_dong", True),
            "Tạo nền Apple Music Blur và ánh sáng nhẹ theo ảnh bìa bài đang phát.",
        )
        self.cong_tac_mau_dong.toggled.connect(lambda _: self.da_doi_giao_dien.emit())

        kieu_nen_luu = anh_xa_kieu_nen(config)
        nhan_kn = QLabel("Hiệu ứng nền")
        nhan_kn.setObjectName("chu_vua")
        trong.addWidget(nhan_kn)

        self._nut_kieu_nen: dict[str, QPushButton] = {}
        hang_kn = QHBoxLayout()
        hang_kn.setContentsMargins(0, 0, 0, 0)
        hang_kn.setSpacing(SO_DO["le_nho"])
        for khoa, nhan in TEN_KIEU_NEN.items():
            nut = self._nut(nhan)
            nut.setObjectName("nut_loc_nho")
            nut.setCheckable(True)
            nut.setChecked(khoa == kieu_nen_luu)
            nut.clicked.connect(lambda _=False, k=khoa: self._on_chon_kieu_nen(k))
            self._nut_kieu_nen[khoa] = nut
            hang_kn.addWidget(nut)
        hang_kn.addStretch(1)
        trong.addLayout(hang_kn)

    def _on_chon_che_do(self, khoa: str) -> None:
        for k, nut in self._nut_che_do.items():
            nut.blockSignals(True)
            nut.setChecked(k == khoa)
            nut.blockSignals(False)
        self._ghi("che_do_mau", khoa)
        self.da_doi_giao_dien.emit()

    def _on_chon_mau_nhan(self, khoa: str) -> None:
        for k, nut in self._nut_mau_nhan.items():
            nut.blockSignals(True)
            nut.setChecked(k == khoa)
            nut.blockSignals(False)
        self._ghi("mau_nhan", khoa)
        self.da_doi_giao_dien.emit()

    def _on_chon_kieu_nen(self, khoa: str) -> None:
        for k, nut in self._nut_kieu_nen.items():
            nut.blockSignals(True)
            nut.setChecked(k == khoa)
            nut.blockSignals(False)
        self._ghi("kieu_nen", khoa)
        self.da_doi_giao_dien.emit()

    def _nhom_thu_vien(self, config: dict) -> None:
        trong = self._the("Thư viện")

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
        self.nhan_ket_qua_don.setVisible(False)

        hang_don = QHBoxLayout()
        hang_don.setContentsMargins(0, 0, 0, 0)
        hang_don.addWidget(self.nut_don)
        hang_don.addStretch(1)
        trong.addLayout(hang_don)
        trong.addWidget(self.nhan_ket_qua_don)

        self.cong_tac_xao_tron_khi_mo = self._cong_tac(
            trong,
            "Xáo trộn ngẫu nhiên danh sách bài hát mỗi khi mở lại app",
            "xao_tron_khi_mo",
            config.get("xao_tron_khi_mo", True),
            "Mỗi lần khởi động lại Mousike, thứ tự bài hát sẽ được đảo mới để bài đầu tiên luôn khác.",
        )

    def _nhom_tai_nhac(self, config: dict) -> None:
        trong = self._the("Tải nhạc")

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

        ghi_chu = QLabel(
            "Khóa YouTube Data API v3 dùng để tìm theo tên. "
            "Bạn cũng có thể dán link video công khai trực tiếp vào ô tìm kiếm."
        )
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
        trong = self._the("Tích hợp")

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
        trong = self._the("Bàn phím")
        self.cong_tac_media = self._cong_tac(
            trong,
            "Dùng phím media toàn máy",
            "global_media_keys",
            config.get("global_media_keys", True),
            "Bật thì phím Play/Pause trên bàn phím thuộc về Mousike và các app "
            "khác không nhận được nữa. Cần mở lại app sau khi đổi.",
        )

    def _nhom_cap_nhat(self, config: dict) -> None:
        trong = self._the("Cập nhật ứng dụng")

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

    def dat_nguon_chan(self, dang_phat, dang_tai) -> None:
        self._dang_phat = dang_phat
        self._dang_tai = dang_tai

    def ly_do_khong_doi_duoc(self) -> str:
        if self._dang_phat():
            return "Đang phát nhạc. Dừng nhạc rồi hãy đổi thư mục."
        if self._dang_tai():
            return "Hàng đợi còn bài đang tải. Đợi tải xong rồi hãy đổi thư mục."
        return ""

    def doi_thu_muc(self, duong: str) -> str:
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
