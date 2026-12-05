"""Hop thoai thong ke thu vien va lich su nghe nhac — dong bo token Dark/Light."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from musicplayer.ui.style import sinh_qss
from musicplayer.ui.theme import MAU, SO_DO


def _dinh_dang_thoi_luong(tong_giay: int) -> str:
    tong_phut = max(0, int(tong_giay)) // 60
    gio, phut = divmod(tong_phut, 60)
    if gio:
        return f"{gio} giờ {phut} phút"
    return f"{phut} phút"


def _cot_chi_so(tieu_de: str, gia_tri: str) -> QWidget:
    khung = QWidget()
    cot = QVBoxLayout(khung)
    cot.setContentsMargins(6, 4, 6, 4)
    cot.setSpacing(2)

    so = QLabel(gia_tri)
    f_so = so.font()
    f_so.setPointSize(16)
    f_so.setBold(True)
    so.setFont(f_so)
    so.setStyleSheet(f"color: {MAU['nhan']};")

    nhan = QLabel(tieu_de)
    nhan.setObjectName("chu_mo")

    cot.addWidget(so)
    cot.addWidget(nhan)
    return khung


class HopThongKe(QDialog):
    """Hien thi tong quan thu vien, top bai hat (bam dup de phat) va top nghe si."""

    yeu_cau_phat_bai = Signal(int)

    def __init__(self, thong_ke: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Thống kê nghe nhạc")
        self.setMinimumWidth(500)
        self.setStyleSheet(sinh_qss())

        hang_chi_so = QHBoxLayout()
        hang_chi_so.setContentsMargins(0, 0, 0, 0)
        hang_chi_so.setSpacing(12)
        chi_so = (
            ("Tổng số bài", str(thong_ke.get("tong_bai", 0))),
            ("Tổng thời lượng", _dinh_dang_thoi_luong(thong_ke.get("tong_thoi_luong_giay", 0))),
            ("Tổng lượt nghe", str(thong_ke.get("tong_luot_phat", 0))),
            ("Bài yêu thích", str(thong_ke.get("so_yeu_thich", 0))),
        )
        for idx, (td, gt) in enumerate(chi_so):
            if idx > 0:
                ke_doc = QFrame()
                ke_doc.setFrameShape(QFrame.Shape.VLine)
                ke_doc.setStyleSheet(f"background-color: {MAU['vien']}; max-width: 1px;")
                hang_chi_so.addWidget(ke_doc)
            hang_chi_so.addWidget(_cot_chi_so(td, gt), 1)

        ke_ngang = QFrame()
        ke_ngang.setObjectName("duong_ke_ngang")
        ke_ngang.setFrameShape(QFrame.Shape.HLine)

        muc_top_bai = QLabel("Top bài hát nghe nhiều nhất")
        muc_top_bai.setObjectName("tieu_de_nhom_cai_dat")

        top_bai = thong_ke.get("top_bai") or []
        dong_bai = (
            "\n".join(
                f"{i}. {t.title} — {t.artist} ({t.play_count} lượt)"
                for i, t in enumerate(top_bai, start=1)
            )
            if top_bai
            else "Chưa có dữ liệu nghe nhạc."
        )
        self.nhan_top_bai = QLabel(dong_bai)
        self.nhan_top_bai.setObjectName("chu_vua")
        self.nhan_top_bai.setWordWrap(True)

        self.danh_sach_top = QListWidget()
        self.danh_sach_top.setObjectName("danh_sach_phu")
        self.danh_sach_top.setMaximumHeight(160)
        for i, t in enumerate(top_bai, start=1):
            muc = QListWidgetItem(
                f"{i}. {t.title} — {t.artist} ({t.play_count} lượt)"
            )
            muc.setData(Qt.ItemDataRole.UserRole, t.id)
            self.danh_sach_top.addItem(muc)
        self.danh_sach_top.itemDoubleClicked.connect(self._on_bam_dup_top)
        self.danh_sach_top.setVisible(bool(top_bai))
        self.nhan_top_bai.setVisible(not bool(top_bai))

        muc_top_ns = QLabel("Top nghệ sĩ")
        muc_top_ns.setObjectName("tieu_de_nhom_cai_dat")
        top_ns = thong_ke.get("top_nghe_si") or []
        dong_ns = (
            "\n".join(
                f"{i}. {ns} · {luot} lượt ({so_bai} bài)"
                for i, (ns, luot, so_bai) in enumerate(top_ns, start=1)
            )
            if top_ns
            else "Chưa có dữ liệu nghệ sĩ."
        )
        self.nhan_top_ns = QLabel(dong_ns)
        self.nhan_top_ns.setObjectName("chu_vua")
        self.nhan_top_ns.setWordWrap(True)

        nut_dong = QPushButton("Đóng")
        nut_dong.setCursor(Qt.CursorShape.PointingHandCursor)
        nut_dong.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        nut_dong.clicked.connect(self.accept)
        hang_nut = QHBoxLayout()
        hang_nut.addStretch(1)
        hang_nut.addWidget(nut_dong)

        cot = QVBoxLayout(self)
        cot.setContentsMargins(
            SO_DO["le_lon"], SO_DO["le_lon"], SO_DO["le_lon"], SO_DO["le_lon"]
        )
        cot.setSpacing(SO_DO["le"])
        cot.addLayout(hang_chi_so)
        cot.addWidget(ke_ngang)
        cot.addWidget(muc_top_bai)
        cot.addWidget(self.danh_sach_top)
        cot.addWidget(self.nhan_top_bai)
        cot.addWidget(muc_top_ns)
        cot.addWidget(self.nhan_top_ns)
        cot.addLayout(hang_nut)

    def _on_bam_dup_top(self, item: QListWidgetItem) -> None:
        tid = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(tid, int):
            self.yeu_cau_phat_bai.emit(tid)
            self.accept()
