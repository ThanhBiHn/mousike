from PySide6.QtCore import QAbstractListModel, QModelIndex, QRect, QSize, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath
from PySide6.QtWidgets import (
    QListView,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
)

from musicplayer.library import Track
from musicplayer.ui.covers import BoNhoDemAnhBia
from musicplayer.ui.theme import MAU, SO_DO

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

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        o = option.rect
        # Co trang thai nam o QStyle.StateFlag, KHONG phai QStyleOptionViewItem
        # (lop do khong co StateFlag, viet nham se nem AttributeError luc ve).
        dang_chon = bool(option.state & QStyle.StateFlag.State_Selected)
        di_qua = bool(option.state & QStyle.StateFlag.State_MouseOver)
        if dang_chon or di_qua:
            painter.fillRect(o, QColor(MAU["nen_chon"]))

        le = SO_DO["le"]
        cd = SO_DO["bia_nho"]
        bia_o = QRect(o.left() + le, o.top() + (o.height() - cd) // 2, cd, cd)

        duong = QPainterPath()
        duong.addRoundedRect(bia_o, SO_DO["bo_goc"], SO_DO["bo_goc"])
        painter.setClipPath(duong)
        pm = self.cache.lay(track.cover_path, cd)
        if pm is not None:
            painter.drawPixmap(bia_o, pm)
        else:
            painter.fillRect(bia_o, QBrush(QColor(MAU["nen_chon"])))
            painter.setPen(QColor(MAU["chu_mo"]))
            chu_dau = (track.title or "?")[:1].upper()
            painter.drawText(bia_o, Qt.AlignmentFlag.AlignCenter, chu_dau)
        painter.setClipping(False)

        mau_ten = (
            QColor(MAU["nhan"])
            if track.id == index.model().id_dang_phat()
            else QColor(MAU["chu"])
        )

        phut, giay = divmod(track.duration_sec, 60)
        chu_thoi_luong = f"{phut}:{giay:02d}"
        rong_thoi_luong = 48

        trai = bia_o.right() + le
        phai = o.right() - le - rong_thoi_luong
        vung_chu = QRect(trai, o.top() + 4, max(0, phai - trai), o.height() - 8)

        painter.setPen(mau_ten)
        painter.drawText(
            QRect(vung_chu.left(), vung_chu.top(), vung_chu.width(), 18),
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
            painter.fontMetrics().elidedText(
                track.title, Qt.TextElideMode.ElideRight, vung_chu.width()
            ),
        )

        font_nghe_si = QFont(painter.font())
        font_nghe_si.setPointSizeF(max(7.0, font_nghe_si.pointSizeF() - 1.5))
        painter.setFont(font_nghe_si)
        painter.setPen(QColor(MAU["chu_mo"]))
        painter.drawText(
            QRect(vung_chu.left(), vung_chu.top() + 17, vung_chu.width(), 16),
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
            painter.fontMetrics().elidedText(
                track.artist, Qt.TextElideMode.ElideRight, vung_chu.width()
            ),
        )

        painter.drawText(
            QRect(
                o.right() - le - rong_thoi_luong, o.top(), rong_thoi_luong, o.height()
            ),
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
            chu_thoi_luong,
        )

        painter.restore()


class TrackListView(QListView):
    yeu_cau_phat = Signal(int)

    def __init__(self, cache: BoNhoDemAnhBia, parent=None):
        super().__init__(parent)
        self.setObjectName("danh_sach_bai")
        self._model = TrackListModel([])
        self.setModel(self._model)
        self.setItemDelegate(TrackDelegate(cache, self))
        self.setMouseTracking(True)
        self.setSelectionMode(QListView.SelectionMode.SingleSelection)
        self.setVerticalScrollMode(QListView.ScrollMode.ScrollPerPixel)
        self.doubleClicked.connect(self._on_double_click)

    def _on_double_click(self, index: QModelIndex) -> None:
        if index.isValid():
            self.yeu_cau_phat.emit(index.row())

    def dat_tracks(self, tracks: list[Track]) -> None:
        self._model.dat_tracks(tracks)

    def dat_bai_dang_phat(self, track_id: int | None) -> None:
        self._model.dat_bai_dang_phat(track_id)

    def track_tai(self, row: int) -> Track | None:
        return self._model.track_tai(row)
