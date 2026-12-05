"""Thanh tren cung (Top Bar) tich hop dieu huong, tim kiem vien thuoc va nut cua so."""

from __future__ import annotations

from PySide6.QtCore import QPoint, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSizePolicy,
    QWidget,
)

from musicplayer.ui.logo import pixmap_logo
from musicplayer.ui.motion import NutCoPhanHoi
from musicplayer.ui.theme import MAU, SO_DO
from musicplayer.ui.vector_icons import ve_icon_vector


class _NutIconTopBar(NutCoPhanHoi):
    """Nut icon vector gon sac net tren thanh tren cung, ho tro TabFocus."""

    def __init__(
        self,
        ten_icon: str,
        co_icon: float = 14.0,
        object_name: str = "nut_phang",
        parent=None,
    ):
        super().__init__("", ti_le_nhan=0.93, parent=parent)
        self._ten_icon = ten_icon
        self._co_icon = co_icon
        self._nen_toi_ep = False
        self.setObjectName(object_name)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)

    def dat_icon(self, ten: str) -> None:
        if ten != self._ten_icon:
            self._ten_icon = ten
            self.update()

    def dat_nen_toi_ep(self, bat: bool) -> None:
        moi = bool(bat)
        if moi != self._nen_toi_ep:
            self._nen_toi_ep = moi
            self.update()

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self._nen_toi_ep:
            if not self.isEnabled():
                mau = QColor(255, 255, 255, 95)
            elif self.objectName() == "nut_dong_cua_so" and self.underMouse():
                mau = QColor("#ffffff")
            elif self.underMouse():
                mau = QColor(255, 255, 255, 250)
            else:
                mau = QColor(255, 255, 255, 200)
        elif not self.isEnabled():
            mau = QColor(MAU["chu_mo"])
        elif self.objectName() == "nut_dong_cua_so" and self.underMouse():
            mau = QColor("#ffffff")
        elif self.underMouse():
            mau = QColor(MAU["chu"])
        else:
            mau = QColor(MAU["chu_vua"])
        ve_icon_vector(p, self._ten_icon, QRectF(self.rect()), mau, co=self._co_icon)
        p.end()


class _NutTabCoGian(NutCoPhanHoi):
    """Nut tab tren thanh tren giu chu day du khi rong nhung cho phep snap <= 683px."""

    def __init__(self, text: str = "", ti_le_nhan: float = 0.97, parent=None):
        super().__init__(text, ti_le_nhan=ti_le_nhan, parent=parent)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

    def minimumSizeHint(self):
        s = super().minimumSizeHint()
        from PySide6.QtCore import QSize

        return QSize(min(60, s.width()), s.height())


class ThanhTren(QWidget):
    """Thanh tren cung mot mat phang kinh mo (cao 52px), ho tro che do Dang phat tran vien."""

    yeu_cau_thu_gon_sidebar = Signal()
    yeu_cau_ve_trang_chu = Signal()
    yeu_cau_chon_dang_phat = Signal()
    yeu_cau_chon_thu_vien = Signal()
    yeu_cau_chon_tab_phai = Signal(str)
    yeu_cau_tai_lai_loi = Signal()
    yeu_cau_lui = Signal()
    yeu_cau_toi = Signal()
    yeu_cau_them_nhac = Signal()
    yeu_cau_thong_ke = Signal()
    yeu_cau_cap_nhat = Signal()
    yeu_cau_thu_nho = Signal()
    yeu_cau_phong_to = Signal()
    yeu_cau_dong = Signal()

    def __init__(self, frameless: bool = False, parent=None):
        super().__init__(parent)
        self.setObjectName("thanh_tren")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedHeight(SO_DO["titlebar_cao"])
        self._che_do_dang_phat = False
        self._tab_dang_phat = "sap_phat"
        self._co_ban_moi = False

        self.nut_menu = _NutIconTopBar("hamburger", co_icon=14.0)
        self.nut_menu.setFixedSize(34, 34)
        self.nut_menu.setToolTip("Thu gọn / mở rộng thanh bên")
        self.nut_menu.setAccessibleName("Thu gọn hoặc mở rộng thanh bên")
        self.nut_menu.clicked.connect(self.yeu_cau_thu_gon_sidebar)

        self.nhan_logo = QLabel()
        self.nhan_logo.setPixmap(pixmap_logo(24))
        self.nhan_logo.setFixedSize(24, 24)
        self.nhan_logo.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self.nut_trang_chu = NutCoPhanHoi("", ti_le_nhan=0.96)
        self.nut_trang_chu.setObjectName("nut_phang")
        self.nut_trang_chu.setFixedSize(28, 28)
        self.nut_trang_chu.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_trang_chu.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.nut_trang_chu.setToolTip("Về thư viện Mousike")
        self.nut_trang_chu.setAccessibleName("Về trang chủ Mousike")
        lo_logo = QHBoxLayout(self.nut_trang_chu)
        lo_logo.setContentsMargins(2, 2, 2, 2)
        lo_logo.addWidget(self.nhan_logo)
        self.nut_trang_chu.clicked.connect(self.yeu_cau_ve_trang_chu)

        self.nut_tab_dang_phat = _NutTabCoGian("Đang phát", ti_le_nhan=0.97)
        self.nut_tab_dang_phat.setObjectName("nut_tab_chinh")
        self.nut_tab_dang_phat.setCheckable(True)
        self.nut_tab_dang_phat.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_tab_dang_phat.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.nut_tab_dang_phat.setAccessibleName("Chuyển sang màn hình Đang phát")
        self.nut_tab_dang_phat.clicked.connect(self.yeu_cau_chon_dang_phat)

        self.nut_tab_thu_vien = _NutTabCoGian("Thư viện", ti_le_nhan=0.97)
        self.nut_tab_thu_vien.setObjectName("nut_tab_chinh")
        self.nut_tab_thu_vien.setCheckable(True)
        self.nut_tab_thu_vien.setChecked(True)
        self.nut_tab_thu_vien.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_tab_thu_vien.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.nut_tab_thu_vien.setAccessibleName("Chuyển sang Thư viện")
        self.nut_tab_thu_vien.clicked.connect(self.yeu_cau_chon_thu_vien)

        self.nut_lui = _NutIconTopBar("lui", co_icon=12.5)
        self.nut_lui.setFixedSize(30, 30)
        self.nut_lui.setToolTip("Quay lại")
        self.nut_lui.setAccessibleName("Quay lại trang trước")
        self.nut_lui.setEnabled(False)
        self.nut_lui.clicked.connect(self.yeu_cau_lui)

        self.nut_toi = _NutIconTopBar("toi", co_icon=12.5)
        self.nut_toi.setFixedSize(30, 30)
        self.nut_toi.setToolTip("Đi tiếp")
        self.nut_toi.setAccessibleName("Đi tới trang tiếp theo")
        self.nut_toi.setEnabled(False)
        self.nut_toi.clicked.connect(self.yeu_cau_toi)

        self.o_tim = QLineEdit()
        self.o_tim.setObjectName("o_tim_pill")
        self.o_tim.setPlaceholderText("Tìm bài hát hoặc dán link YouTube... (Ctrl+F)")
        self.o_tim.setClearButtonEnabled(True)
        self.o_tim.setFixedHeight(34)
        self.o_tim.setMinimumWidth(88)
        self.o_tim.setMaximumWidth(440)
        self.o_tim.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self.o_tim.setAccessibleName("Tìm kiếm thư viện hoặc dán link tải nhạc")

        self.nut_cap_nhat = NutCoPhanHoi("")
        self.nut_cap_nhat.setObjectName("nut_loc_nho")
        self.nut_cap_nhat.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_cap_nhat.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.nut_cap_nhat.setSizePolicy(
            QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed
        )
        self.nut_cap_nhat.setVisible(False)
        self.nut_cap_nhat.clicked.connect(self.yeu_cau_cap_nhat)

        self.nut_thong_ke = _NutIconTopBar("thong_ke", co_icon=14.0)
        self.nut_thong_ke.setFixedSize(32, 32)
        self.nut_thong_ke.setToolTip("Thống kê nghe nhạc")
        self.nut_thong_ke.setAccessibleName("Mở thống kê nghe nhạc")
        self.nut_thong_ke.clicked.connect(self.yeu_cau_thong_ke)

        self.nut_them = NutCoPhanHoi("Thêm nhạc")
        self.nut_them.setObjectName("nut_chinh")
        self.nut_them.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_them.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.nut_them.setSizePolicy(
            QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed
        )
        self.nut_them.setAccessibleName("Thêm nhạc từ YouTube hoặc máy tính")
        self.nut_them.clicked.connect(self.yeu_cau_them_nhac)

        self.nut_np_sap_phat = NutCoPhanHoi("Sắp phát", ti_le_nhan=0.97)
        self.nut_np_sap_phat.setObjectName("nut_tab_np")
        self.nut_np_sap_phat.setCheckable(True)
        self.nut_np_sap_phat.setChecked(True)
        self.nut_np_sap_phat.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_np_sap_phat.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.nut_np_sap_phat.setAccessibleName("Mở danh sách sắp phát")
        self.nut_np_sap_phat.clicked.connect(
            lambda: self.yeu_cau_chon_tab_phai.emit("sap_phat")
        )

        self.nut_np_loi = NutCoPhanHoi("Lời", ti_le_nhan=0.97)
        self.nut_np_loi.setObjectName("nut_tab_np")
        self.nut_np_loi.setCheckable(True)
        self.nut_np_loi.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_np_loi.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.nut_np_loi.setAccessibleName("Mở lời bài hát")
        self.nut_np_loi.clicked.connect(
            lambda: self.yeu_cau_chon_tab_phai.emit("loi")
        )

        self.nut_np_tai_lai = NutCoPhanHoi("Tải lại lời", ti_le_nhan=0.97)
        self.nut_np_tai_lai.setObjectName("nut_tab_np")
        self.nut_np_tai_lai.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_np_tai_lai.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.nut_np_tai_lai.setAccessibleName("Tải lại lời bài hát")
        self.nut_np_tai_lai.clicked.connect(self.yeu_cau_tai_lai_loi)

        for nut_np in (self.nut_np_sap_phat, self.nut_np_loi, self.nut_np_tai_lai):
            nut_np.setVisible(False)

        self.nut_thu_nho = _NutIconTopBar(
            "thu_nho_cua_so", co_icon=12.0, object_name="nut_cua_so"
        )
        self.nut_thu_nho.setFixedSize(38, 30)
        self.nut_thu_nho.setToolTip("Thu nhỏ xuống khay")
        self.nut_thu_nho.setAccessibleName("Thu nhỏ cửa sổ")
        self.nut_thu_nho.clicked.connect(self.yeu_cau_thu_nho)

        self.nut_phong_to = _NutIconTopBar(
            "phong_to_cua_so", co_icon=12.0, object_name="nut_cua_so"
        )
        self.nut_phong_to.setFixedSize(38, 30)
        self.nut_phong_to.setToolTip("Phóng to / Khôi phục")
        self.nut_phong_to.setAccessibleName("Phóng to hoặc khôi phục cửa sổ")
        self.nut_phong_to.clicked.connect(self.yeu_cau_phong_to)

        self.nut_dong = _NutIconTopBar(
            "dong", co_icon=12.0, object_name="nut_dong_cua_so"
        )
        self.nut_dong.setFixedSize(38, 30)
        self.nut_dong.setToolTip("Thoát Mousike")
        self.nut_dong.setAccessibleName("Thoát Mousike")
        self.nut_dong.clicked.connect(self.yeu_cau_dong)

        self._khung_nut_cua_so = QWidget()
        self._khung_nut_cua_so.setObjectName("hop_trong")
        hang_cs = QHBoxLayout(self._khung_nut_cua_so)
        hang_cs.setContentsMargins(4, 0, 0, 0)
        hang_cs.setSpacing(2)
        hang_cs.addWidget(self.nut_thu_nho)
        hang_cs.addWidget(self.nut_phong_to)
        hang_cs.addWidget(self.nut_dong)
        self._khung_nut_cua_so.setVisible(frameless)

        hang = QHBoxLayout(self)
        hang.setContentsMargins(12, 0, 10, 0)
        hang.setSpacing(6)
        hang.addWidget(self.nut_menu)
        hang.addWidget(self.nut_trang_chu)
        hang.addWidget(self.nut_tab_dang_phat)
        hang.addWidget(self.nut_tab_thu_vien)
        hang.addSpacing(4)
        hang.addWidget(self.nut_lui)
        hang.addWidget(self.nut_toi)
        hang.addSpacing(4)
        hang.addWidget(self.o_tim, 10)
        hang.addStretch(1)
        hang.addWidget(self.nut_cap_nhat)
        hang.addWidget(self.nut_thong_ke)
        hang.addWidget(self.nut_them)
        hang.addWidget(self.nut_np_sap_phat)
        hang.addWidget(self.nut_np_loi)
        hang.addWidget(self.nut_np_tai_lai)
        hang.addWidget(self._khung_nut_cua_so)

    def dat_che_do_dang_phat(self, bat: bool) -> None:
        moi = bool(bat)
        self._che_do_dang_phat = moi

        self.nut_tab_dang_phat.blockSignals(True)
        self.nut_tab_thu_vien.blockSignals(True)
        self.nut_tab_dang_phat.setChecked(moi)
        self.nut_tab_thu_vien.setChecked(not moi)
        self.nut_tab_dang_phat.blockSignals(False)
        self.nut_tab_thu_vien.blockSignals(False)

        tv_widgets = (
            self.nut_menu,
            self.nut_lui,
            self.nut_toi,
            self.o_tim,
            self.nut_thong_ke,
            self.nut_them,
        )
        if moi:
            for nut_tv in tv_widgets:
                nut_tv.setVisible(False)
            self.nut_cap_nhat.setVisible(False)
            self.nut_np_sap_phat.setVisible(True)
            self.nut_np_loi.setVisible(True)
            self.nut_np_tai_lai.setVisible(self._tab_dang_phat == "loi")
        else:
            for nut_np in (self.nut_np_sap_phat, self.nut_np_loi, self.nut_np_tai_lai):
                nut_np.setVisible(False)
            for nut_tv in tv_widgets:
                nut_tv.setVisible(True)
            self.nut_cap_nhat.setVisible(self._co_ban_moi)

        gt = "true" if moi else "false"
        for w in (self, self.nut_tab_dang_phat, self.nut_tab_thu_vien):
            w.setProperty("dang_phat", gt)
            w.style().unpolish(w)
            w.style().polish(w)
            w.update()
        for nut_icon in (self.nut_thu_nho, self.nut_phong_to, self.nut_dong):
            nut_icon.dat_nen_toi_ep(moi)

    def dat_tab_dang_phat(self, ten: str) -> None:
        self._tab_dang_phat = "sap_phat" if ten == "sap_phat" else "loi"
        la_loi = self._tab_dang_phat == "loi"
        self.nut_np_sap_phat.blockSignals(True)
        self.nut_np_loi.blockSignals(True)
        self.nut_np_sap_phat.setChecked(not la_loi)
        self.nut_np_loi.setChecked(la_loi)
        self.nut_np_sap_phat.blockSignals(False)
        self.nut_np_loi.blockSignals(False)
        self.nut_np_tai_lai.setVisible(self._che_do_dang_phat and la_loi)

    def dat_co_ban_moi(self, co: bool) -> None:
        self._co_ban_moi = bool(co)
        self.nut_cap_nhat.setVisible((not self._che_do_dang_phat) and self._co_ban_moi)

    def dat_che_do_frameless(self, bat: bool) -> None:
        self._khung_nut_cua_so.setVisible(bool(bat))

    def dat_trang_thai_phong_to(self, dang_phong_to: bool) -> None:
        self.nut_phong_to.dat_icon(
            "khoi_phuc_cua_so" if dang_phong_to else "phong_to_cua_so"
        )

    def dat_trang_thai_lich_su(self, co_lui: bool, co_toi: bool) -> None:
        self.nut_lui.setEnabled(bool(co_lui))
        self.nut_toi.setEnabled(bool(co_toi))

    def lam_moi_logo(self) -> None:
        self.nhan_logo.setPixmap(pixmap_logo(24))

    def la_vung_keo(self, pos: QPoint) -> bool:
        """Tra True neu con tro nam o khoang trong cua thanh tren (khong phai nut/o tim)."""
        if not self.rect().contains(pos):
            return False
        con = self.childAt(pos)
        if con is None or con is self or con is self.nhan_logo or con is self._khung_nut_cua_so:
            return True
        return False
