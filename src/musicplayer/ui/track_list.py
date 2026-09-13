from PySide6.QtCore import QAbstractListModel, QModelIndex, QSize, Qt, Signal
from PySide6.QtGui import QPainter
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
from musicplayer.ui.theme import SO_DO

VAI_TRO_TRACK = Qt.ItemDataRole.UserRole + 1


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


class TrackDelegate(QStyledItemDelegate):
    """Tu ve moi dong.

    Delegate khong doc duoc mau tu QSS nen lay thang tu theme.py - do la ly do
    theme.py ton tai thay vi nhet het mau vao QSS.
    """

    def __init__(self, cache: BoNhoDemAnhBia, parent=None):
        super().__init__(parent)
        self.cache = cache

    def sizeHint(self, option, index) -> QSize:
        return QSize(0, SO_DO["dong_cao"])

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index) -> None:
        track = index.data(VAI_TRO_TRACK)
        if track is None:
            return

        phut, giay = divmod(track.duration_sec, 60)
        # Co trang thai nam o QStyle.StateFlag, KHONG phai QStyleOptionViewItem
        # (lop do khong co StateFlag, viet nham se nem AttributeError luc ve).
        ve_dong(
            painter,
            option.rect,
            DuLieuDong(
                ten=track.title,
                phu=track.artist,
                chu_phai=f"{phut}:{giay:02d}",
                bia=self.cache.lay(track.cover_path, SO_DO["bia_nho"]),
                chu_dau=(track.title or "?")[:1].upper(),
                dang_phat=track.id == index.model().id_dang_phat(),
            ),
            di_qua=bool(option.state & QStyle.StateFlag.State_MouseOver),
            dang_chon=bool(option.state & QStyle.StateFlag.State_Selected),
        )


class TrackListView(QListView):
    yeu_cau_phat = Signal(int)
    # Danh sach id, khong phai chi so dong: chi so dong cua danh sach DANG HIEN
    # khong phai chi so trong thu vien, va sau khi loc thi hai cai lech nhau.
    yeu_cau_xoa = Signal(list)

    def __init__(self, cache: BoNhoDemAnhBia, parent=None):
        super().__init__(parent)
        self.setObjectName("danh_sach_bai")
        self._model = TrackListModel([])
        self.setModel(self._model)
        self.setItemDelegate(TrackDelegate(cache, self))
        self.setMouseTracking(True)
        self.setSelectionMode(QListView.SelectionMode.ExtendedSelection)
        self.setVerticalScrollMode(QListView.ScrollMode.ScrollPerPixel)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.doubleClicked.connect(self._on_double_click)
        self.customContextMenuRequested.connect(self._on_chuot_phai)

    def _on_double_click(self, index: QModelIndex) -> None:
        if index.isValid():
            self.yeu_cau_phat.emit(index.row())

    def id_dang_chon(self) -> list[int]:
        ids = []
        for index in self.selectionModel().selectedIndexes():
            track = index.data(VAI_TRO_TRACK)
            if track is not None:
                ids.append(track.id)
        return ids

    def tao_menu(self) -> QMenu | None:
        """Menu chuot phai. Tra None khi khong co bai nao duoc chon.

        Tach ra khoi _on_chuot_phai de test doc duoc noi dung menu ma khong
        phai mo mot menu that - menu that chan luong cho toi khi nguoi dung
        bam, va test se treo.
        """
        ids = self.id_dang_chon()
        if not ids:
            return None
        menu = QMenu(self)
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
        super().keyPressEvent(event)

    def dat_tracks(self, tracks: list[Track]) -> None:
        self._model.dat_tracks(tracks)

    def dat_bai_dang_phat(self, track_id: int | None) -> None:
        self._model.dat_bai_dang_phat(track_id)

    def track_tai(self, row: int) -> Track | None:
        return self._model.track_tai(row)
