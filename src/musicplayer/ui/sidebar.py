"""Thanh ben thu gon duoc (Sidebar / Rail) theo phong cach ytm-rs.

Gom 3 khu vuc:
- Dieu huong chinh: Tat ca bai hat, Nghe gan day, Dang tai (co badge), Them nhac.
- Danh sach Playlist & Smart playlists (ho tro keo-tha bai tu danh sach tha vao).
- Cai dat ghim o day.
"""

from __future__ import annotations

import json

from PySide6.QtCore import QRectF, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QBrush, QColor, QPainter, QPalette, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from musicplayer.ui.covers import BoNhoDemAnhBia, bo_goc_pixmap
from musicplayer.ui.motion import (
    THOI_LUONG_CHUYEN_TAB_MS,
    NutCoPhanHoi,
    duong_cong_ease_out,
    thoi_luong_ms,
)
from musicplayer.ui.theme import CO_CHU, MAU, SO_DO
from musicplayer.ui.vector_icons import ve_icon_vector

MIME_TRACK_IDS = "application/x-mousike-track-ids"

# (khoa, nhan hien ra, ten bieu tuong)
MUC = (
    ("tat_ca", "Tất cả bài hát", "nhac"),
    ("gan_day", "Nghe gần đây", "gan_day"),
    ("dang_tai", "Đang tải", "tai"),
    ("tim", "Thêm nhạc", "them"),
    ("cai_dat", "Cài đặt", "cai_dat"),
)

SMART_MUC = (
    ("yeu_thich", "Yêu thích"),
    ("nghe_nhieu", "Nghe nhiều nhất"),
    ("moi_them", "Mới thêm"),
    ("chua_nghe", "Chưa từng nghe"),
)


def _tao_bia_playlist_mac_dinh() -> QPixmap:
    pm = QPixmap(28, 28)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(MAU["nen_noi"]))
    p.drawRoundedRect(QRectF(0.0, 0.0, 28.0, 28.0), 6.0, 6.0)
    ve_icon_vector(p, "playlist", QRectF(0.0, 0.0, 28.0, 28.0), QColor(MAU["chu_vua"]), co=13.0)
    p.end()
    return pm


class _VachChiBao(QWidget):
    """Vach chi bao manh 3px ben trai muc dang chon."""

    RONG = 3
    CAO = 18

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(self.RONG, self.CAO)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(QColor(MAU["nhan"])))
        p.drawRoundedRect(
            QRectF(0.0, 0.0, float(self.RONG), float(self.CAO)), 1.5, 1.5
        )
        p.end()


class _IconVectorNho(QLabel):
    """Nhan ve icon vector sac net cho tung muc thanh ben."""

    def __init__(self, ten_icon: str, parent=None):
        super().__init__("", parent)
        self._ten_icon = ten_icon
        self._mau = QColor(MAU["chu_vua"])
        self.setFixedSize(20, 20)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def dat_mau(self, ma_hex: str) -> None:
        self._mau = QColor(ma_hex)
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        ve_icon_vector(p, self._ten_icon, QRectF(self.rect()), self._mau, co=14.5)
        p.end()


class _NutPlaylist(NutCoPhanHoi):
    """Nut playlist tren thanh ben, nhan keo-tha bai hat va menu chuot phai."""

    da_tha_bai = Signal(int, list)

    def __init__(self, playlist_id: int, parent=None):
        super().__init__(ti_le_nhan=0.98, parent=parent)
        self.playlist_id = playlist_id
        self.setAcceptDrops(True)
        self.setObjectName("muc_playlist")
        self.setCheckable(True)
        self.setMinimumHeight(32)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)

    def dragEnterEvent(self, event) -> None:
        if event.mimeData().hasFormat(MIME_TRACK_IDS):
            event.acceptProposedAction()
            return
        super().dragEnterEvent(event)

    def dropEvent(self, event) -> None:
        if event.mimeData().hasFormat(MIME_TRACK_IDS):
            try:
                raw = bytes(event.mimeData().data(MIME_TRACK_IDS)).decode("utf-8")
                ids = [int(x) for x in json.loads(raw)]
                if ids:
                    self.da_tha_bai.emit(self.playlist_id, ids)
                    event.acceptProposedAction()
                    return
            except Exception:
                pass
        super().dropEvent(event)


class Sidebar(QWidget):
    da_chon = Signal(str)
    yeu_cau_chon_playlist = Signal(int)
    yeu_cau_chon_smart = Signal(str)
    yeu_cau_loc_yeu_thich = Signal()
    yeu_cau_tao_playlist = Signal()
    yeu_cau_doi_ten_playlist = Signal(int)
    yeu_cau_xuat_m3u_playlist = Signal(int)
    yeu_cau_xuat_thu_muc_playlist = Signal(int)
    yeu_cau_xoa_playlist = Signal(int)
    yeu_cau_them_bai_vao_playlist = Signal(int, list)

    def __init__(self, cache=None, parent=None):
        super().__init__(parent)
        self.cache = cache
        self.setObjectName("sidebar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._thu_gon = False
        self.setFixedWidth(SO_DO["sidebar_rong"])

        self._nut: dict[str, QPushButton] = {}
        self._nhan_icon: dict[str, _IconVectorNho] = {}
        self._nhan_chu: dict[str, QLabel] = {}
        self._khoa_dang_chon = MUC[0][0]
        self.nhan_badge_tai: QLabel | None = None

        self._nut_smart: dict[str, NutCoPhanHoi] = {}
        self._nut_playlist: dict[int, _NutPlaylist] = {}
        self._bia_pl_cho: list[tuple[QLabel, str, BoNhoDemAnhBia]] = []
        self._cache_bia_pl: BoNhoDemAnhBia | None = None
        self._playlist_dang_chon: int | None = None
        self._smart_dang_chon: str | None = None
        self._loc_yeu_thich = False

        self._vi_tri_vach_y: float | None = None
        self._vach = _VachChiBao(self)
        self._vach.hide()
        self._anim_vach = QVariantAnimation(self)
        self._anim_vach.setDuration(thoi_luong_ms(THOI_LUONG_CHUYEN_TAB_MS))
        self._anim_vach.setEasingCurve(duong_cong_ease_out())
        self._anim_vach.valueChanged.connect(self._on_vach_doi)

        cot_muc = QVBoxLayout()
        cot_muc.setContentsMargins(SO_DO["le_nho"], SO_DO["le"], SO_DO["le_nho"], 4)
        cot_muc.setSpacing(2)
        for khoa, nhan, ten_icon in MUC[:-1]:
            cot_muc.addWidget(self._tao_muc(khoa, nhan, ten_icon))

        self._duong_ke_1 = QFrame()
        self._duong_ke_1.setObjectName("duong_ke_ngang")
        self._duong_ke_1.setFrameShape(QFrame.Shape.HLine)

        # Khu vuc Playlist & Smart playlists co the cuon doc lap.
        self._tieu_de_pl = QLabel("Playlist")
        self._tieu_de_pl.setObjectName("tieu_de_nhom_sidebar")

        self.nut_tao_playlist = NutCoPhanHoi("+", ti_le_nhan=0.92)
        self.nut_tao_playlist.setObjectName("nut_phang")
        self.nut_tao_playlist.setFixedSize(24, 24)
        self.nut_tao_playlist.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_tao_playlist.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.nut_tao_playlist.setToolTip("Tạo playlist mới")
        self.nut_tao_playlist.setAccessibleName("Tạo playlist mới")
        self.nut_tao_playlist.clicked.connect(self.yeu_cau_tao_playlist)

        self._hang_tieu_de_pl = QWidget()
        self._hang_tieu_de_pl.setStyleSheet("background: transparent;")
        hang_pl_hd = QHBoxLayout(self._hang_tieu_de_pl)
        hang_pl_hd.setContentsMargins(SO_DO["le"], 4, SO_DO["le_nho"], 2)
        hang_pl_hd.setSpacing(4)
        hang_pl_hd.addWidget(self._tieu_de_pl, 1)
        hang_pl_hd.addWidget(self.nut_tao_playlist)

        noi_dung_cuon = QWidget()
        noi_dung_cuon.setObjectName("noi_dung_sidebar")
        self._cot_pl = QVBoxLayout(noi_dung_cuon)
        self._cot_pl.setContentsMargins(SO_DO["le_nho"], 2, SO_DO["le_nho"], 4)
        self._cot_pl.setSpacing(2)

        for khoa_sm, nhan_sm in SMART_MUC:
            self._cot_pl.addWidget(self._tao_muc_smart(khoa_sm, nhan_sm))

        self._vung_playlist_ca_nhan = QVBoxLayout()
        self._vung_playlist_ca_nhan.setContentsMargins(0, 4, 0, 0)
        self._vung_playlist_ca_nhan.setSpacing(2)
        self._cot_pl.addLayout(self._vung_playlist_ca_nhan)
        self._cot_pl.addStretch(1)

        self._khung_cuon_pl = QScrollArea()
        self._khung_cuon_pl.setObjectName("khung_cuon_sidebar")
        self._khung_cuon_pl.setWidgetResizable(True)
        self._khung_cuon_pl.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self._khung_cuon_pl.setFrameShape(QFrame.Shape.NoFrame)
        self._khung_cuon_pl.setWidget(noi_dung_cuon)

        self._duong_ke_2 = QFrame()
        self._duong_ke_2.setObjectName("duong_ke_ngang")
        self._duong_ke_2.setFrameShape(QFrame.Shape.HLine)

        cot_duoi = QVBoxLayout()
        cot_duoi.setContentsMargins(SO_DO["le_nho"], 4, SO_DO["le_nho"], SO_DO["le_nho"])
        cot_duoi.setSpacing(2)
        khoa, nhan, ten_icon = MUC[-1]
        cot_duoi.addWidget(self._tao_muc(khoa, nhan, ten_icon))

        goc = QVBoxLayout(self)
        goc.setContentsMargins(0, 0, 0, 0)
        goc.setSpacing(4)
        goc.addLayout(cot_muc)
        goc.addWidget(self._duong_ke_1)
        goc.addWidget(self._hang_tieu_de_pl)
        goc.addWidget(self._khung_cuon_pl, 1)
        goc.addWidget(self._duong_ke_2)
        goc.addLayout(cot_duoi)

        self._vach.raise_()
        self._to_mau()

    def dang_thu_gon(self) -> bool:
        return self._thu_gon

    def dat_thu_gon(self, thu_gon: bool) -> None:
        moi = bool(thu_gon)
        self._thu_gon = moi
        rong = SO_DO["sidebar_thu_gon"] if moi else SO_DO["sidebar_rong"]
        self.setFixedWidth(rong)
        for lbl in self._nhan_chu.values():
            lbl.setVisible(not moi)
        self._hang_tieu_de_pl.setVisible(not moi)
        self._khung_cuon_pl.setVisible(not moi)
        self._duong_ke_1.setVisible(not moi)
        if self._khoa_dang_chon:
            self._truot_vach(self._khoa_dang_chon, co_chuyen_dong=False)
        else:
            self._vach.hide()

    def _dat_vach_tai(self, y: float) -> None:
        self._vi_tri_vach_y = y
        self._vach.move(8, int(round(y - _VachChiBao.CAO / 2.0)))
        self._vach.show()
        self._vach.raise_()

    def _on_vach_doi(self, y) -> None:
        self._dat_vach_tai(float(y))

    def _y_muc(self, khoa: str) -> float | None:
        nut = self._nut.get(khoa)
        if nut is None or not nut.height():
            return None
        diem = nut.mapTo(self, nut.rect().center())
        return float(diem.y())

    def _truot_vach(self, khoa: str, co_chuyen_dong: bool) -> None:
        dich = self._y_muc(khoa)
        if dich is None:
            self._vi_tri_vach_y = None
            self._vach.hide()
            return
        if not co_chuyen_dong or self._vi_tri_vach_y is None or thoi_luong_ms(180) == 0:
            self._anim_vach.stop()
            self._dat_vach_tai(dich)
            return
        self._anim_vach.stop()
        self._anim_vach.setDuration(thoi_luong_ms(THOI_LUONG_CHUYEN_TAB_MS))
        self._anim_vach.setStartValue(self._vi_tri_vach_y)
        self._anim_vach.setEndValue(dich)
        self._anim_vach.start()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if self._khoa_dang_chon:
            self._truot_vach(self._khoa_dang_chon, co_chuyen_dong=False)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self._khoa_dang_chon:
            self._truot_vach(self._khoa_dang_chon, co_chuyen_dong=False)

    def _tao_muc(self, khoa: str, nhan: str, ten_icon: str) -> QPushButton:
        nut = NutCoPhanHoi(ti_le_nhan=0.98)
        nut.setObjectName("muc_sidebar")
        nut.setCheckable(True)
        nut.setMinimumHeight(34)
        nut.setCursor(Qt.CursorShape.PointingHandCursor)
        nut.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        nut.setAccessibleName(nhan)
        nut.setToolTip(nhan)
        nut.setChecked(khoa == self._khoa_dang_chon)

        nhan_bt = _IconVectorNho(ten_icon)
        nhan_chu = QLabel(nhan)
        nhan_chu.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        hang = QHBoxLayout(nut)
        hang.setContentsMargins(SO_DO["le"], 5, SO_DO["le"], 5)
        hang.setSpacing(SO_DO["le_nho"])
        hang.addWidget(nhan_bt)
        hang.addWidget(nhan_chu, 1)

        if khoa == "dang_tai":
            badge = QLabel("")
            badge.setObjectName("badge_tai")
            badge.setFixedHeight(18)
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            badge.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            badge.setVisible(False)
            hang.addWidget(badge)
            self.nhan_badge_tai = badge

        nut.clicked.connect(lambda _=False, k=khoa: self._on_bam(k))
        self._nut[khoa] = nut
        self._nhan_icon[khoa] = nhan_bt
        self._nhan_chu[khoa] = nhan_chu
        return nut

    def _tao_muc_smart(self, khoa: str, nhan: str) -> NutCoPhanHoi:
        nut = NutCoPhanHoi(ti_le_nhan=0.98)
        nut.setObjectName("muc_playlist")
        nut.setCheckable(True)
        nut.setMinimumHeight(30)
        nut.setCursor(Qt.CursorShape.PointingHandCursor)
        nut.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        nut.setAccessibleName(nhan)

        icon_ten = "tim" if khoa == "yeu_thich" else "playlist"
        ic = _IconVectorNho(icon_ten)
        lbl = QLabel(nhan)
        lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        hang = QHBoxLayout(nut)
        hang.setContentsMargins(SO_DO["le"], 4, SO_DO["le"], 4)
        hang.setSpacing(SO_DO["le_nho"])
        hang.addWidget(ic)
        hang.addWidget(lbl, 1)

        if khoa == "yeu_thich":
            nut.clicked.connect(self.yeu_cau_loc_yeu_thich)
        else:
            nut.clicked.connect(lambda _=False, k=khoa: self.yeu_cau_chon_smart.emit(k))
        self._nut_smart[khoa] = nut
        return nut

    def dat_danh_sach_playlist(
        self,
        playlists: list,
        playlist_dang_chon: int | None = None,
        smart_dang_chon: str | None = None,
        loc_yeu_thich: bool = False,
        cache: BoNhoDemAnhBia | None = None,
        bia_theo_id: dict[int, str | None] | None = None,
    ) -> None:
        self._playlist_dang_chon = playlist_dang_chon
        self._smart_dang_chon = smart_dang_chon
        self._loc_yeu_thich = bool(loc_yeu_thich)
        if cache is not None and cache is not self._cache_bia_pl:
            self._cache_bia_pl = cache
            cache.da_nap.connect(self._on_bia_playlist_da_nap)

        for k, nut in self._nut_smart.items():
            nut.blockSignals(True)
            if k == "yeu_thich":
                nut.setChecked(self._loc_yeu_thich)
            else:
                nut.setChecked(self._smart_dang_chon == k)
            nut.blockSignals(False)

        while self._vung_playlist_ca_nhan.count():
            item = self._vung_playlist_ca_nhan.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        self._nut_playlist.clear()
        self._bia_pl_cho.clear()

        bia_mac_dinh = _tao_bia_playlist_mac_dinh() if bia_theo_id is not None else None
        for pl in playlists:
            nut = _NutPlaylist(pl.id)
            nut.setChecked(pl.id == self._playlist_dang_chon)
            nut.setAccessibleName(f"Playlist {pl.name}, {pl.so_bai} bài")
            nut.setToolTip(f"{pl.name} ({pl.so_bai} bài)")

            hang = QHBoxLayout(nut)
            hang.setSpacing(SO_DO["le_nho"])
            cover_path = bia_theo_id.get(pl.id) if bia_theo_id is not None else None
            if bia_theo_id is not None:
                nut.setMinimumHeight(42)
                hang.setContentsMargins(SO_DO["le"], 4, SO_DO["le"], 4)
                bia_lbl = QLabel()
                bia_lbl.setFixedSize(28, 28)
                bia_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
                pm = (
                    cache.lay_bat_dong_bo(cover_path, 28)
                    if (cache is not None and cover_path)
                    else None
                )
                if pm is not None and not pm.isNull():
                    bia_lbl.setPixmap(bo_goc_pixmap(pm, 28, 28, 6))
                else:
                    bia_lbl.setPixmap(bia_mac_dinh)
                    if cache is not None and cover_path:
                        self._bia_pl_cho.append((bia_lbl, cover_path, cache))

                ten_lbl = QLabel(
                    nut.fontMetrics().elidedText(pl.name, Qt.TextElideMode.ElideRight, 134)
                )
                ten_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
                so_lbl = QLabel(f"{pl.so_bai} bài")
                so_lbl.setObjectName("chu_mo")
                so_lbl.setStyleSheet("font-size: 11px;")
                so_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
                cot_chu = QVBoxLayout()
                cot_chu.setContentsMargins(0, 0, 0, 0)
                cot_chu.setSpacing(1)
                cot_chu.addWidget(ten_lbl)
                cot_chu.addWidget(so_lbl)
                hang.addWidget(bia_lbl)
                hang.addLayout(cot_chu, 1)
            else:
                hang.setContentsMargins(SO_DO["le"], 4, SO_DO["le"], 4)
                ic = _IconVectorNho("playlist")
                ten_lbl = QLabel(
                    nut.fontMetrics().elidedText(pl.name, Qt.TextElideMode.ElideRight, 130)
                )
                ten_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
                so_lbl = QLabel(str(pl.so_bai))
                so_lbl.setObjectName("chu_mo")
                so_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
                hang.addWidget(ic)
                hang.addWidget(ten_lbl, 1)
                hang.addWidget(so_lbl)

            nut.clicked.connect(
                lambda _=False, pid=pl.id: self.yeu_cau_chon_playlist.emit(pid)
            )
            nut.da_tha_bai.connect(self.yeu_cau_them_bai_vao_playlist)
            nut.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            nut.customContextMenuRequested.connect(
                lambda pos, pid=pl.id, n=nut: self._mo_menu_playlist(pid, n.mapToGlobal(pos))
            )

            self._nut_playlist[pl.id] = nut
            self._vung_playlist_ca_nhan.addWidget(nut)

    def _on_bia_playlist_da_nap(self) -> None:
        con_lai: list[tuple[QLabel, str, BoNhoDemAnhBia]] = []
        for lbl, cover_path, cache in self._bia_pl_cho:
            pm = cache.lay_bat_dong_bo(cover_path, 28)
            if pm is not None and not pm.isNull():
                try:
                    lbl.setPixmap(bo_goc_pixmap(pm, 28, 28, 6))
                except RuntimeError:
                    pass
            else:
                con_lai.append((lbl, cover_path, cache))
        self._bia_pl_cho = con_lai

    def _mo_menu_playlist(self, playlist_id: int, pos_global) -> None:
        menu = QMenu(self)
        doi_ten = menu.addAction("Đổi tên playlist...")
        doi_ten.triggered.connect(lambda: self.yeu_cau_doi_ten_playlist.emit(playlist_id))
        xuat_m3u = menu.addAction("Xuất danh sách (.m3u)...")
        xuat_m3u.triggered.connect(lambda: self.yeu_cau_xuat_m3u_playlist.emit(playlist_id))
        xuat_tm = menu.addAction("Xuất ra thư mục / USB...")
        xuat_tm.triggered.connect(lambda: self.yeu_cau_xuat_thu_muc_playlist.emit(playlist_id))
        menu.addSeparator()
        xoa = menu.addAction("Xoá playlist này")
        xoa.triggered.connect(lambda: self.yeu_cau_xoa_playlist.emit(playlist_id))
        menu.exec(pos_global)

    def dat_badge_tai(self, so_dang_tai: int, so_loi: int = 0) -> None:
        """Hien so bai dang cho/dang tai (hoac so bai loi) tren muc Dang tai."""
        badge = self.nhan_badge_tai
        if badge is None:
            return
        if so_dang_tai > 0:
            ten_cu = badge.objectName()
            badge.setObjectName("badge_tai")
            badge.setText(str(so_dang_tai))
            badge.setVisible(True)
            if ten_cu != "badge_tai":
                badge.style().unpolish(badge)
                badge.style().polish(badge)
        elif so_loi > 0:
            ten_cu = badge.objectName()
            badge.setObjectName("badge_tai_loi")
            badge.setText(f"!{so_loi}")
            badge.setVisible(True)
            if ten_cu != "badge_tai_loi":
                badge.style().unpolish(badge)
                badge.style().polish(badge)
        else:
            badge.setText("")
            badge.setVisible(False)

    def _on_bam(self, khoa: str) -> None:
        self.chon(khoa, co_chuyen_dong=True)
        self.da_chon.emit(khoa)

    def _to_mau(self) -> None:
        for khoa in self._nut:
            chon = khoa == self._khoa_dang_chon
            mau_icon = MAU["nhan"] if chon else MAU["chu_vua"]
            mau_chu = MAU["chu"] if chon else MAU["chu_vua"]
            self._nhan_icon[khoa].dat_mau(mau_icon)
            nhan = self._nhan_chu[khoa]
            bang = QPalette(nhan.palette())
            bang.setColor(QPalette.ColorRole.WindowText, QColor(mau_chu))
            nhan.setPalette(bang)
        self._vach.update()

    def chon(self, khoa: str, co_chuyen_dong: bool = False) -> None:
        """Dat muc dang chon ma KHONG phat tin hieu."""
        if khoa not in self._nut:
            return
        self._khoa_dang_chon = khoa
        for k, nut in self._nut.items():
            nut.blockSignals(True)
            nut.setChecked(k == khoa)
            nut.blockSignals(False)
        self._to_mau()
        self._truot_vach(khoa, co_chuyen_dong=co_chuyen_dong)

    def bo_chon_het(self) -> None:
        """Khong muc nao sang."""
        self._khoa_dang_chon = ""
        self._anim_vach.stop()
        self._vach.hide()
        for nut in self._nut.values():
            nut.blockSignals(True)
            nut.setChecked(False)
            nut.blockSignals(False)
        self._to_mau()
        self.update()

    def khoa_dang_chon(self) -> str:
        return self._khoa_dang_chon

    def khoa_cac_muc(self) -> list[str]:
        return [khoa for khoa, _, _ in MUC]
