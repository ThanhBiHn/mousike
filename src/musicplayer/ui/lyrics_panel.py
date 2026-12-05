"""Bang hien thi loi bai hat dong bo (.lrc) dung chung DichVuLoiBaiHat."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QWidget,
)

from musicplayer.lyrics import DongLoi, dong_hien_tai, phan_tich_lrc
from musicplayer.ui.lyrics_service import DichVuLoiBaiHat
from musicplayer.ui.motion import NutCoPhanHoi
from musicplayer.ui.theme import MAU, SO_DO


class BangLoiBaiHat(QWidget):
    """Hien loi bai hat dong bo hoac loi thuong; bam vao cau hat de tua toi."""

    yeu_cau_tua = Signal(int)

    def __init__(self, dich_vu: DichVuLoiBaiHat | None = None, parent=None):
        super().__init__(parent)
        self._dich_vu = dich_vu if dich_vu is not None else DichVuLoiBaiHat(self)
        self._dich_vu.trang_thai_doi.connect(self._on_dich_vu_cap_nhat)

        self._track = None
        self._duong_dan_nhac: Path | None = None
        self._dong_loi: list[DongLoi] = []
        self._chi_so_dang_hat = -1

        self.nhan_tieu_de = QLabel("Lời bài hát")
        self.nhan_tieu_de.setObjectName("tieu_de_nhom_cai_dat")

        self.nut_tai_lai = NutCoPhanHoi("Tải lại lời")
        self.nut_tai_lai.setObjectName("nut_loc_nho")
        self.nut_tai_lai.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_tai_lai.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.nut_tai_lai.setAccessibleName("Tải lại lời bài hát")
        self.nut_tai_lai.clicked.connect(self._on_tai_lai)

        hang_dau = QHBoxLayout()
        hang_dau.setContentsMargins(0, 0, 0, 0)
        hang_dau.addWidget(self.nhan_tieu_de, 1)
        hang_dau.addWidget(self.nut_tai_lai)

        self.nhan_trang_thai = QLabel("Chưa có bài đang phát")
        self.nhan_trang_thai.setObjectName("chu_mo")
        self.nhan_trang_thai.setWordWrap(True)

        self.danh_sach = QListWidget()
        self.danh_sach.setObjectName("danh_sach_phu")
        self.danh_sach.setSpacing(2)
        self.danh_sach.setWordWrap(True)
        self.danh_sach.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        self.danh_sach.setAccessibleName("Nội dung lời bài hát")
        self.danh_sach.itemClicked.connect(self._on_bam_dong)

        goc = QVBoxLayout(self)
        goc.setContentsMargins(SO_DO["le"], SO_DO["le"], SO_DO["le"], SO_DO["le"])
        goc.setSpacing(SO_DO["le_nho"])
        goc.addLayout(hang_dau)
        goc.addWidget(self.nhan_trang_thai)
        goc.addWidget(self.danh_sach, 1)

    def _on_tai_lai(self) -> None:
        if self._track is not None:
            self.dat_bai(
                self._track, self._duong_dan_nhac, ep_tai_lai=True, tu_dong_tai_mang=True
            )

    @property
    def co_noi_dung(self) -> bool:
        return self.danh_sach.count() > 0

    def _on_bam_dong(self, item: QListWidgetItem) -> None:
        ms = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(ms, int) and ms >= 0:
            self.yeu_cau_tua.emit(ms)

    def _hien_noi_dung(self, van_ban: str | None, nguon: str = "") -> None:
        self.danh_sach.clear()
        self._dong_loi = []
        self._chi_so_dang_hat = -1

        if not van_ban:
            self.nhan_trang_thai.setText(nguon or "Không tìm thấy lời cho bài này.")
            return

        dong_lrc = phan_tich_lrc(van_ban)
        if dong_lrc:
            self._dong_loi = dong_lrc
            self.nhan_trang_thai.setText(
                nguon or "Lời đồng bộ · Bấm vào câu hát để tua tới"
            )
            for d in dong_lrc:
                chu = d.noi_dung or "♪"
                muc = QListWidgetItem(chu)
                muc.setData(Qt.ItemDataRole.UserRole, d.thoi_gian_ms)
                muc.setForeground(QColor(MAU["chu_vua"]))
                self.danh_sach.addItem(muc)
            return

        self.nhan_trang_thai.setText(nguon or "Lời bài hát")
        for dong in van_ban.splitlines():
            muc = QListWidgetItem(dong.strip() or " ")
            muc.setData(Qt.ItemDataRole.UserRole, -1)
            muc.setForeground(QColor(MAU["chu"]))
            self.danh_sach.addItem(muc)

    def _on_dich_vu_cap_nhat(
        self, track_id: int, van_ban, dong_bo: bool, trang_thai: str, ghi_chu: str
    ) -> None:
        hien_tai = -1 if self._track is None else int(self._track.id)
        if track_id != hien_tai:
            return
        if trang_thai == "co_loi":
            self._hien_noi_dung(van_ban, ghi_chu)
        else:
            self._hien_noi_dung(None, ghi_chu)

    def dat_bai(
        self,
        track,
        duong_dan_nhac: Path | None,
        ep_tai_lai: bool = False,
        tu_dong_tai_mang: bool = True,
    ) -> None:
        self._track = track
        self._duong_dan_nhac = duong_dan_nhac
        self._dich_vu.tai_loi(
            track,
            duong_dan_nhac,
            ep_tai_lai=ep_tai_lai,
            tu_dong_tai_mang=tu_dong_tai_mang,
        )

    def cap_nhat_vi_tri(self, vi_tri_ms: int) -> None:
        if not self._dong_loi:
            return
        moi = dong_hien_tai(self._dong_loi, vi_tri_ms)
        if moi == self._chi_so_dang_hat:
            return

        cu = self._chi_so_dang_hat
        self._chi_so_dang_hat = moi

        if 0 <= cu < self.danh_sach.count():
            item_cu = self.danh_sach.item(cu)
            f_cu = item_cu.font()
            f_cu.setBold(False)
            item_cu.setFont(f_cu)
            item_cu.setForeground(QColor(MAU["chu_vua"]))

        if 0 <= moi < self.danh_sach.count():
            item_moi = self.danh_sach.item(moi)
            f_moi = item_moi.font()
            f_moi.setBold(True)
            item_moi.setFont(f_moi)
            item_moi.setForeground(QColor(MAU["nhan_sang"]))
            self.danh_sach.scrollToItem(
                item_moi, QListWidget.ScrollHint.PositionAtCenter
            )
