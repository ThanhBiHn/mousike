"""Ngan keo hang doi phat (Up Next): xem, nhay bai, keo-tha doi thu tu va go khoi hang."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QSize, Qt, Signal
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QVBoxLayout,
    QWidget,
)

from musicplayer.ui.covers import BoNhoDemAnhBia
from musicplayer.ui.motion import NutCoPhanHoi
from musicplayer.ui.row import DuLieuDong, ve_dong_gon
from musicplayer.ui.theme import SO_DO

VAI_TRO_TRACK_HANG = Qt.ItemDataRole.UserRole + 1
VAI_TRO_DANG_PHAT_HANG = Qt.ItemDataRole.UserRole + 2


class _DelegateHangDoi(QStyledItemDelegate):
    def __init__(
        self, cache: BoNhoDemAnhBia | None = None, nen_trong_suot: bool = False, parent=None
    ):
        super().__init__(parent)
        self.cache = cache
        self._nen_trong_suot = nen_trong_suot

    def sizeHint(self, option, index) -> QSize:
        return QSize(0, 50 if self._nen_trong_suot else 44)

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index) -> None:
        track = index.data(VAI_TRO_TRACK_HANG)
        if track is None:
            super().paint(painter, option, index)
            return
        phut, giay = divmod(max(0, int(getattr(track, "duration_sec", 0))), 60)
        dang_phat = bool(index.data(VAI_TRO_DANG_PHAT_HANG))
        co_bia = 38 if self._nen_trong_suot else 32
        bia = (
            self.cache.lay_bat_dong_bo(track.cover_path, co_bia)
            if self.cache is not None and track.cover_path
            else None
        )
        ve_dong_gon(
            painter,
            option.rect,
            DuLieuDong(
                ten=track.title,
                phu=track.artist,
                chu_phai=f"{phut}:{giay:02d}",
                bia=bia,
                chu_dau=(track.title or "?")[:1].upper(),
                dang_phat=dang_phat,
            ),
            di_qua=bool(option.state & QStyle.StateFlag.State_MouseOver),
            dang_chon=bool(option.state & QStyle.StateFlag.State_Selected),
            co_focus=bool(option.state & QStyle.StateFlag.State_HasFocus),
            nen_kinh=self._nen_trong_suot,
            co_bia=co_bia,
        )


class BangHangDoiPhat(QWidget):
    """Hien danh sach bai sap phat theo dung thu tu trong Queue, ho tro keo-tha."""

    yeu_cau_nhay = Signal(int)
    yeu_cau_di_chuyen = Signal(int, int)
    yeu_cau_go = Signal(int)

    def __init__(
        self,
        cache: BoNhoDemAnhBia | None = None,
        nen_trong_suot: bool = False,
        parent=None,
    ):
        super().__init__(parent)
        self.cache = cache
        self._vi_tri_hien_tai = -1
        self._dang_nap = False

        self.nhan_tieu_de = QLabel("Hàng đợi phát")
        self.nhan_tieu_de.setObjectName("tieu_de_nhom_cai_dat")

        self.nhan_so_bai = QLabel("")
        self.nhan_so_bai.setObjectName("chu_mo")

        hang_dau = QHBoxLayout()
        hang_dau.setContentsMargins(0, 0, 0, 0)
        hang_dau.addWidget(self.nhan_tieu_de, 1)
        hang_dau.addWidget(self.nhan_so_bai)

        self.danh_sach = QListWidget()
        self.danh_sach.setObjectName("danh_sach_phu")
        self.danh_sach.setItemDelegate(_DelegateHangDoi(cache, nen_trong_suot, self))
        self.danh_sach.setMouseTracking(True)
        self.danh_sach.setSpacing(2)
        self.danh_sach.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        self.danh_sach.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.danh_sach.setDragEnabled(True)
        self.danh_sach.setAcceptDrops(True)
        self.danh_sach.setDropIndicatorShown(True)
        self.danh_sach.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.danh_sach.setAccessibleName("Hàng đợi phát, kéo thả hoặc dùng Alt mũi tên để đổi thứ tự")
        self.danh_sach.itemDoubleClicked.connect(self._on_double_click)
        self.danh_sach.currentRowChanged.connect(lambda _: self._cap_nhat_nut())
        self.danh_sach.model().rowsMoved.connect(self._on_keo_tha_xong)
        self.danh_sach.installEventFilter(self)
        if cache is not None:
            cache.da_nap.connect(self.danh_sach.viewport().update)

        if nen_trong_suot:
            self.setStyleSheet("background: transparent;")
            self.nhan_tieu_de.setStyleSheet("color: rgba(255, 255, 255, 235);")
            self.nhan_so_bai.setStyleSheet("color: rgba(255, 255, 255, 165);")
            self.danh_sach.setStyleSheet(
                "QListWidget { background: transparent; border: none; }"
            )

        self.nut_len = NutCoPhanHoi("↑ Lên")
        self.nut_xuong = NutCoPhanHoi("↓ Xuống")
        self.nut_go = NutCoPhanHoi("Gỡ")
        for nut, ten_tn in (
            (self.nut_len, "Đưa bài lên trên trong hàng đợi"),
            (self.nut_xuong, "Đưa bài xuống dưới trong hàng đợi"),
            (self.nut_go, "Gỡ bài khỏi hàng đợi"),
        ):
            nut.setObjectName("nut_tab_np" if nen_trong_suot else "nut_loc_nho")
            nut.setCursor(Qt.CursorShape.PointingHandCursor)
            nut.setFocusPolicy(Qt.FocusPolicy.TabFocus)
            nut.setAccessibleName(ten_tn)

        self.nut_len.clicked.connect(lambda: self._di_chuyen(-1))
        self.nut_xuong.clicked.connect(lambda: self._di_chuyen(1))
        self.nut_go.clicked.connect(self._go_dang_chon)

        hang_nut = QHBoxLayout()
        hang_nut.setContentsMargins(0, 0, 0, 0)
        hang_nut.setSpacing(SO_DO["le_nho"])
        hang_nut.addWidget(self.nut_len)
        hang_nut.addWidget(self.nut_xuong)
        hang_nut.addStretch(1)
        hang_nut.addWidget(self.nut_go)

        goc = QVBoxLayout(self)
        goc.setContentsMargins(SO_DO["le"], SO_DO["le"], SO_DO["le"], SO_DO["le"])
        goc.setSpacing(SO_DO["le_nho"])
        goc.addLayout(hang_dau)
        goc.addWidget(self.danh_sach, 1)
        goc.addLayout(hang_nut)
        self._cap_nhat_nut()

    def eventFilter(self, obj, event) -> bool:
        if obj is self.danh_sach and event.type() == QEvent.Type.KeyPress:
            co_alt = bool(event.modifiers() & Qt.KeyboardModifier.AltModifier)
            if co_alt and event.key() == Qt.Key.Key_Up:
                self._di_chuyen(-1)
                return True
            if co_alt and event.key() == Qt.Key.Key_Down:
                self._di_chuyen(1)
                return True
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                hang = self.danh_sach.currentRow()
                if hang >= 0:
                    item = self.danh_sach.item(hang)
                    self._on_double_click(item)
                return True
        return super().eventFilter(obj, event)

    def _on_keo_tha_xong(
        self, parent, start: int, end: int, dest, row: int
    ) -> None:
        if self._dang_nap:
            return
        dich = row - 1 if row > start else row
        if start != dich and 0 <= dich < self.danh_sach.count():
            self.yeu_cau_di_chuyen.emit(start, dich)

    def _on_double_click(self, item: QListWidgetItem) -> None:
        vi_tri = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(vi_tri, int):
            self.yeu_cau_nhay.emit(vi_tri)

    def _di_chuyen(self, buoc: int) -> None:
        hang = self.danh_sach.currentRow()
        if hang < 0:
            return
        dich = hang + buoc
        if 0 <= dich < self.danh_sach.count():
            self.yeu_cau_di_chuyen.emit(hang, dich)
            if dich < self.danh_sach.count():
                self.danh_sach.setCurrentRow(dich)

    def _go_dang_chon(self) -> None:
        hang = self.danh_sach.currentRow()
        if hang >= 0 and hang != self._vi_tri_hien_tai:
            self.yeu_cau_go.emit(hang)

    def _cap_nhat_nut(self) -> None:
        hang = self.danh_sach.currentRow()
        tong = self.danh_sach.count()
        co = 0 <= hang < tong
        self.nut_len.setEnabled(co and hang > 0)
        self.nut_xuong.setEnabled(co and hang < tong - 1)
        self.nut_go.setEnabled(co and hang != self._vi_tri_hien_tai)

    def dat_hang_doi(
        self, danh_sach: list[tuple[int, object]], vi_tri_hien_tai: int
    ) -> None:
        dang_chon = self.danh_sach.currentRow()
        self._dang_nap = True
        try:
            self._vi_tri_hien_tai = vi_tri_hien_tai
            self.danh_sach.clear()

            for vi_tri, track in danh_sach:
                dang_phat = vi_tri == vi_tri_hien_tai
                tien_to = "▶ " if dang_phat else f"{vi_tri + 1}. "
                muc = QListWidgetItem(f"{tien_to}{track.title} — {track.artist}")
                muc.setData(Qt.ItemDataRole.UserRole, vi_tri)
                muc.setData(VAI_TRO_TRACK_HANG, track)
                muc.setData(VAI_TRO_DANG_PHAT_HANG, dang_phat)
                muc.setToolTip(f"{track.title}\n{track.artist}")
                self.danh_sach.addItem(muc)

            self.nhan_so_bai.setText(f"{len(danh_sach)} bài" if danh_sach else "")
            if 0 <= dang_chon < self.danh_sach.count():
                self.danh_sach.setCurrentRow(dang_chon)
            elif 0 <= vi_tri_hien_tai < self.danh_sach.count():
                self.danh_sach.scrollToItem(
                    self.danh_sach.item(vi_tri_hien_tai),
                    QListWidget.ScrollHint.PositionAtCenter,
                )
        finally:
            self._dang_nap = False
        self._cap_nhat_nut()
