import math

from PySide6.QtCore import (
    QAbstractListModel,
    QModelIndex,
    QRectF,
    QSize,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetrics,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
)
from PySide6.QtWidgets import (
    QListView,
    QMenu,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
)

from musicplayer.library import Track
from musicplayer.ui.covers import BoNhoDemAnhBia
from musicplayer.ui.row import DuLieuDong, ve_dong
from musicplayer.ui.theme import MAU, SO_DO

VAI_TRO_TRACK = Qt.ItemDataRole.UserRole + 1

RONG_THE_LUOI = 156
CAO_THE_LUOI = 202
CO_BIA_LUOI = 132


def _ve_the_luoi(
    painter: QPainter,
    rect,
    du_lieu: DuLieuDong,
    di_qua: bool = False,
    dang_chon: bool = False,
    pha_song: float = 0.0,
) -> None:
    """Ve mot the anh bia lon trong che do Luoi anh bia (Album Grid)."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

    the = QRectF(rect).adjusted(4.0, 4.0, -4.0, -4.0)
    bo_the = 13.0

    # 1. Nen the + vien tinh te
    if dang_chon:
        nen = QColor(MAU["nen_chon"])
        vien = QColor(MAU["nhan"])
        vien.setAlpha(155)
    elif du_lieu.dang_phat:
        nen = QColor(MAU["nen_phu"])
        vien = QColor(MAU["nhan"])
        vien.setAlpha(165)
    elif di_qua:
        nen = QColor(MAU["nen_noi"])
        vien = QColor(255, 255, 255, 28)
    else:
        nen = QColor(MAU["nen_phu"])
        nen.setAlpha(175)
        vien = QColor(255, 255, 255, 14)

    painter.setPen(QPen(vien, 1.0))
    painter.setBrush(QBrush(nen))
    painter.drawRoundedRect(the.adjusted(0.5, 0.5, -0.5, -0.5), bo_the, bo_the)

    # 2. Anh bia vuong 132x132 dong tam o phia tren
    le_bia = (the.width() - CO_BIA_LUOI) / 2.0
    o_bia = QRectF(the.left() + le_bia, the.top() + 8.0, CO_BIA_LUOI, CO_BIA_LUOI)
    bo_bia = 9.0

    duong_bia = QPainterPath()
    duong_bia.addRoundedRect(o_bia, bo_bia, bo_bia)

    painter.save()
    painter.setClipPath(duong_bia)
    if du_lieu.bia is not None and not du_lieu.bia.isNull():
        painter.drawPixmap(o_bia.toRect(), du_lieu.bia)
    else:
        g = QLinearGradient(o_bia.topLeft(), o_bia.bottomRight())
        g.setColorAt(0.0, QColor(MAU["nen_chon"]))
        g.setColorAt(1.0, QColor(MAU["nen"]))
        painter.fillRect(o_bia, g)
        f_dau = QFont("Segoe UI")
        f_dau.setPixelSize(34)
        f_dau.setWeight(QFont.Weight.DemiBold)
        painter.setFont(f_dau)
        painter.setPen(QColor(MAU["nhan_sang"]))
        painter.drawText(o_bia, Qt.AlignmentFlag.AlignCenter, du_lieu.chu_dau or "♪")

    # Lop toi rat mong o day anh bia de huy hieu thoi luong / song nhac de doc
    g_day = QLinearGradient(0, o_bia.bottom() - 34.0, 0, o_bia.bottom())
    g_day.setColorAt(0.0, QColor(0, 0, 0, 0))
    g_day.setColorAt(1.0, QColor(8, 8, 12, 155))
    painter.fillRect(
        QRectF(o_bia.left(), o_bia.bottom() - 34.0, o_bia.width(), 34.0), g_day
    )
    painter.restore()

    # Vien specular 1px quanh anh bia
    painter.setPen(QPen(QColor(255, 255, 255, 34), 1.0))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawRoundedRect(o_bia.adjusted(0.5, 0.5, -0.5, -0.5), bo_bia, bo_bia)

    # 3. Huy hieu thoi luong o goc duoi-phai anh bia
    if du_lieu.chu_phai:
        f_tg = QFont("Segoe UI")
        f_tg.setPixelSize(10)
        f_tg.setWeight(QFont.Weight.Medium)
        fm_tg = QFontMetrics(f_tg)
        tw = fm_tg.horizontalAdvance(du_lieu.chu_phai) + 10.0
        o_tg = QRectF(o_bia.right() - tw - 6.0, o_bia.bottom() - 22.0, tw, 16.0)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(11, 11, 15, 195))
        painter.drawRoundedRect(o_tg, 5.0, 5.0)
        painter.setFont(f_tg)
        painter.setPen(QColor(242, 243, 247, 235))
        painter.drawText(o_tg, Qt.AlignmentFlag.AlignCenter, du_lieu.chu_phai)

    # 4. Huy hieu yeu thich o goc tren-phai anh bia
    if du_lieu.yeu_thich:
        o_sao = QRectF(o_bia.right() - 26.0, o_bia.top() + 6.0, 20.0, 20.0)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(11, 11, 15, 185))
        painter.drawEllipse(o_sao)
        f_sao = QFont("Segoe UI")
        f_sao.setPixelSize(11)
        painter.setFont(f_sao)
        painter.setPen(QColor(MAU["nhan_sang"]))
        painter.drawText(o_sao, Qt.AlignmentFlag.AlignCenter, "★")

    # 5. Huy hieu song nhac dang phat o goc duoi-trai anh bia
    if du_lieu.dang_phat:
        o_eq = QRectF(o_bia.left() + 6.0, o_bia.bottom() - 28.0, 22.0, 22.0)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(MAU["nhan"]))
        painter.drawEllipse(o_eq)
        cx_eq = o_eq.center().x()
        day_eq = o_eq.bottom() - 5.5
        painter.setBrush(QColor(255, 255, 255))
        for i, lech in enumerate((-4.0, 0.0, 4.0)):
            cao_cot = (
                4.0 + 5.5 * (0.5 + 0.5 * math.sin(pha_song + i * 1.4))
                if pha_song > 0.0
                else (5.5, 9.5, 7.0)[i]
            )
            painter.drawRoundedRect(
                QRectF(cx_eq + lech - 1.1, day_eq - cao_cot, 2.2, cao_cot), 1.0, 1.0
            )

    # 6. Ten bai hat & nghe si ben duoi anh bia
    chu_x = o_bia.left() + 1.0
    chu_w = o_bia.width() - 2.0
    y_ten = o_bia.bottom() + 8.0

    f_ten = QFont("Segoe UI")
    f_ten.setPixelSize(13)
    f_ten.setWeight(QFont.Weight.DemiBold)
    painter.setFont(f_ten)
    painter.setPen(QColor(MAU["nhan_sang"] if du_lieu.dang_phat else MAU["chu"]))
    ten_cat = QFontMetrics(f_ten).elidedText(
        du_lieu.ten, Qt.TextElideMode.ElideRight, int(chu_w)
    )
    painter.drawText(
        QRectF(chu_x, y_ten, chu_w, 19.0),
        Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
        ten_cat,
    )

    f_phu = QFont("Segoe UI")
    f_phu.setPixelSize(11)
    painter.setFont(f_phu)
    painter.setPen(QColor(MAU["chu_vua"]))
    phu_cat = QFontMetrics(f_phu).elidedText(
        du_lieu.phu, Qt.TextElideMode.ElideRight, int(chu_w)
    )
    painter.drawText(
        QRectF(chu_x, y_ten + 19.0, chu_w, 16.0),
        Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
        phu_cat,
    )

    painter.restore()


class TrackListModel(QAbstractListModel):
    def __init__(self, tracks: list[Track] | None = None, parent=None):
        super().__init__(parent)
        self._tracks = list(tracks or [])
        self._id_dang_phat: int | None = None

    def rowCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._tracks)

    def data(self, index: QModelIndex, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not 0 <= index.row() < len(self._tracks):
            return None
        track = self._tracks[index.row()]
        if role == VAI_TRO_TRACK:
            return track
        if role == Qt.ItemDataRole.DisplayRole:
            return f"{track.artist} - {track.title}"
        return None

    def dat_tracks(self, tracks: list[Track]) -> None:
        self.beginResetModel()
        self._tracks = list(tracks)
        self.endResetModel()

    def track_tai(self, row: int) -> Track | None:
        if not 0 <= row < len(self._tracks):
            return None
        return self._tracks[row]

    def dat_bai_dang_phat(self, track_id: int | None) -> None:
        self._id_dang_phat = track_id
        if self._tracks:
            self.dataChanged.emit(
                self.index(0, 0), self.index(len(self._tracks) - 1, 0)
            )

    def id_dang_phat(self) -> int | None:
        return self._id_dang_phat

    def hang_dang_phat(self) -> int | None:
        if self._id_dang_phat is None:
            return None
        for i, t in enumerate(self._tracks):
            if t.id == self._id_dang_phat:
                return i
        return None


class TrackDelegate(QStyledItemDelegate):
    """Tu ve moi dong (che do danh sach) hoac moi the anh bia (che do luoi).

    Delegate khong doc duoc mau tu QSS nen lay thang tu theme.py - do la ly do
    theme.py ton tai thay vi nhet het mau vao QSS.
    """

    def __init__(self, cache: BoNhoDemAnhBia, parent=None):
        super().__init__(parent)
        self.cache = cache
        self.pha_song: float = 0.0
        self.che_do_luoi: bool = False

    def sizeHint(self, option, index) -> QSize:
        if self.che_do_luoi:
            return QSize(RONG_THE_LUOI, CAO_THE_LUOI)
        return QSize(0, SO_DO["dong_cao"])

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index) -> None:
        track = index.data(VAI_TRO_TRACK)
        if track is None:
            return

        phut, giay = divmod(track.duration_sec, 60)
        dang_phat = track.id == index.model().id_dang_phat()
        co_bia = CO_BIA_LUOI if self.che_do_luoi else SO_DO["bia_nho"]
        du_lieu = DuLieuDong(
            ten=track.title,
            phu=track.artist,
            chu_phai=f"{phut}:{giay:02d}",
            bia=self.cache.lay(track.cover_path, co_bia),
            chu_dau=(track.title or "?")[:1].upper(),
            dang_phat=dang_phat,
            yeu_thich=bool(getattr(track, "is_favorite", False)),
        )
        di_qua = bool(option.state & QStyle.StateFlag.State_MouseOver)
        dang_chon = bool(option.state & QStyle.StateFlag.State_Selected)
        pha = self.pha_song if dang_phat else 0.0

        if self.che_do_luoi:
            _ve_the_luoi(
                painter,
                option.rect,
                du_lieu,
                di_qua=di_qua,
                dang_chon=dang_chon,
                pha_song=pha,
            )
            return

        # Co trang thai nam o QStyle.StateFlag, KHONG phai QStyleOptionViewItem
        # (lop do khong co StateFlag, viet nham se nem AttributeError luc ve).
        ve_dong(
            painter,
            option.rect,
            du_lieu,
            di_qua=di_qua,
            dang_chon=dang_chon,
            pha_song=pha,
        )


class TrackListView(QListView):
    yeu_cau_phat = Signal(int)
    # Danh sach id, khong phai chi so dong: chi so dong cua danh sach DANG HIEN
    # khong phai chi so trong thu vien, va sau khi loc thi hai cai lech nhau.
    yeu_cau_xoa = Signal(list)
    yeu_cau_phat_tiep = Signal(list)
    yeu_cau_them_cuoi = Signal(list)
    yeu_cau_doi_yeu_thich = Signal(list, bool)
    yeu_cau_sua = Signal(int)
    yeu_cau_mo_thu_muc = Signal(int)
    yeu_cau_them_playlist = Signal(int, list)
    yeu_cau_tao_playlist_voi_bai = Signal(list)
    yeu_cau_go_playlist = Signal(list)

    def __init__(self, cache: BoNhoDemAnhBia, parent=None):
        super().__init__(parent)
        self.setObjectName("danh_sach_bai")
        self._model = TrackListModel([])
        self.setModel(self._model)
        self._delegate = TrackDelegate(cache, self)
        self.setItemDelegate(self._delegate)
        self.setMouseTracking(True)
        self.setSelectionMode(QListView.SelectionMode.ExtendedSelection)
        self.setVerticalScrollMode(QListView.ScrollMode.ScrollPerPixel)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.doubleClicked.connect(self._on_double_click)
        self.customContextMenuRequested.connect(self._on_chuot_phai)

        self._che_do_luoi = False
        self._nguon_playlist = lambda: []
        self._dang_xem_playlist = False

        self._dang_chay = False
        self._nhip_song = QTimer(self)
        self._nhip_song.setInterval(160)
        self._nhip_song.timeout.connect(self._on_nhip_song)

    def dang_che_do_luoi(self) -> bool:
        return self._che_do_luoi

    def dat_che_do_luoi(self, bat: bool) -> None:
        moi = bool(bat)
        self._che_do_luoi = moi
        self._delegate.che_do_luoi = moi
        if moi:
            self.setViewMode(QListView.ViewMode.IconMode)
            self.setFlow(QListView.Flow.LeftToRight)
            self.setWrapping(True)
            self.setResizeMode(QListView.ResizeMode.Adjust)
            self.setMovement(QListView.Movement.Static)
            self.setSpacing(4)
            self.setGridSize(QSize(RONG_THE_LUOI, CAO_THE_LUOI))
        else:
            self.setViewMode(QListView.ViewMode.ListMode)
            self.setFlow(QListView.Flow.TopToBottom)
            self.setWrapping(False)
            self.setSpacing(0)
            self.setGridSize(QSize())
        self.scheduleDelayedItemsLayout()
        self.viewport().update()

    def dat_nguon_playlist(self, ham_lay, dang_xem_playlist: bool = False) -> None:
        self._nguon_playlist = ham_lay
        self._dang_xem_playlist = dang_xem_playlist

    def _on_nhip_song(self) -> None:
        if not self.isVisible():
            return
        hang = self._model.hang_dang_phat()
        if hang is None:
            return
        self._delegate.pha_song = (self._delegate.pha_song + 0.55) % 62.8318
        idx = self._model.index(hang, 0)
        self.viewport().update(self.visualRect(idx))

    def dat_dang_chay(self, dang_chay: bool) -> None:
        self._dang_chay = bool(dang_chay)
        if self._dang_chay:
            if not self._nhip_song.isActive():
                self._nhip_song.start()
        else:
            self._nhip_song.stop()
            self._delegate.pha_song = 0.0
            hang = self._model.hang_dang_phat()
            if hang is not None:
                self.viewport().update(self.visualRect(self._model.index(hang, 0)))

    def _on_double_click(self, index: QModelIndex) -> None:
        if index.isValid():
            self.yeu_cau_phat.emit(index.row())

    def tracks_dang_chon(self) -> list[Track]:
        ket_qua: list[Track] = []
        for index in sorted(
            self.selectionModel().selectedIndexes(), key=lambda i: i.row()
        ):
            track = index.data(VAI_TRO_TRACK)
            if track is not None:
                ket_qua.append(track)
        return ket_qua

    def id_dang_chon(self) -> list[int]:
        return [t.id for t in self.tracks_dang_chon()]

    def tao_menu(self) -> QMenu | None:
        """Menu chuot phai. Tra None khi khong co bai nao duoc chon.

        Tach ra khoi _on_chuot_phai de test doc duoc noi dung menu ma khong
        phai mo mot menu that - menu that chan luong cho toi khi nguoi dung
        bam, va test se treo.
        """
        tracks = self.tracks_dang_chon()
        if not tracks:
            return None
        ids = [t.id for t in tracks]
        menu = QMenu(self)

        phat_tiep = menu.addAction("Phát tiếp theo")
        phat_tiep.triggered.connect(lambda: self.yeu_cau_phat_tiep.emit(tracks))

        them_cuoi = menu.addAction("Thêm vào cuối hàng đợi")
        them_cuoi.triggered.connect(lambda: self.yeu_cau_them_cuoi.emit(tracks))

        menu.addSeparator()

        tat_ca_yeu_thich = all(getattr(t, "is_favorite", False) for t in tracks)
        nhan_yt = "Bỏ khỏi Yêu thích" if tat_ca_yeu_thich else "Thêm vào Yêu thích"
        muc_yt = menu.addAction(nhan_yt)
        muc_yt.triggered.connect(
            lambda: self.yeu_cau_doi_yeu_thich.emit(ids, not tat_ca_yeu_thich)
        )

        menu_pl = menu.addMenu("Thêm vào playlist")
        cac_pl = self._nguon_playlist()
        for pl in cac_pl:
            muc = menu_pl.addAction(f"{pl.name} ({pl.so_bai})")
            muc.triggered.connect(
                lambda _=False, pid=pl.id: self.yeu_cau_them_playlist.emit(pid, ids)
            )
        if cac_pl:
            menu_pl.addSeparator()
        tao_moi = menu_pl.addAction("＋ Tạo playlist mới...")
        tao_moi.triggered.connect(lambda: self.yeu_cau_tao_playlist_voi_bai.emit(ids))

        if self._dang_xem_playlist:
            go_pl = menu.addAction("Gỡ khỏi playlist này")
            go_pl.triggered.connect(lambda: self.yeu_cau_go_playlist.emit(ids))

        if len(tracks) == 1:
            sua = menu.addAction("Sửa thông tin...")
            sua.triggered.connect(lambda: self.yeu_cau_sua.emit(tracks[0].id))

            mo_tm = menu.addAction("Mở thư mục chứa file")
            mo_tm.triggered.connect(lambda: self.yeu_cau_mo_thu_muc.emit(tracks[0].id))

        menu.addSeparator()

        nhan = "Xoá khỏi thư viện" if len(ids) == 1 else f"Xoá {len(ids)} bài"
        hanh_dong = menu.addAction(nhan)
        hanh_dong.triggered.connect(lambda: self.yeu_cau_xoa.emit(ids))
        return menu

    def _on_chuot_phai(self, diem) -> None:
        menu = self.tao_menu()
        if menu is not None:
            menu.exec(self.viewport().mapToGlobal(diem))

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Delete:
            ids = self.id_dang_chon()
            if ids:
                self.yeu_cau_xoa.emit(ids)
            return
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            idx = self.currentIndex()
            if idx.isValid():
                self.yeu_cau_phat.emit(idx.row())
            return
        super().keyPressEvent(event)

    def dat_tracks(self, tracks: list[Track]) -> None:
        self._model.dat_tracks(tracks)

    def dat_bai_dang_phat(self, track_id: int | None) -> None:
        self._model.dat_bai_dang_phat(track_id)

    def track_tai(self, row: int) -> Track | None:
        return self._model.track_tai(row)
