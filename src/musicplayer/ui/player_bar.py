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
        # Chan tin hieu de khong thanh vong: dat gia tri -> bao doi -> dat lai.
        self.thanh_am_luong.blockSignals(True)
        self.thanh_am_luong.setValue(int(muc))
        self.thanh_am_luong.blockSignals(False)

    def dat_che_do(self, shuffle: bool, repeat: str) -> None:
        self.nut_ngau_nhien.blockSignals(True)
        self.nut_ngau_nhien.setChecked(bool(shuffle))
        self.nut_ngau_nhien.blockSignals(False)
        nhan = {"off": "lap: tat", "one": "lap: mot bai", "all": "lap: tat ca"}
        self.nut_lap.setText(nhan.get(repeat, f"lap: {repeat}"))
