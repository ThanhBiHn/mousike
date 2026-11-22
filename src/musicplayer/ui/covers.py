from collections import OrderedDict
from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap

from musicplayer.ui.theme import MAU


def bo_goc_pixmap(pm: QPixmap, rong: int, cao: int, ban_kinh: float) -> QPixmap:
    """Cat giua va bo goc pixmap theo dung kich thuoc rong x cao, kem vien manh 1px.

    Vien manh 1px (chi tiet vo hinh kieu Apple/Linear) giup anh bia nen toi
    khong bi hoa tan vao nen cua ung dung.
    """
    scaled = pm.scaled(
        rong,
        cao,
        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        Qt.TransformationMode.SmoothTransformation,
    )
    x = max(0, (scaled.width() - rong) // 2)
    y = max(0, (scaled.height() - cao) // 2)
    cat = scaled.copy(x, y, rong, cao)

    ra = QPixmap(rong, cao)
    ra.fill(Qt.GlobalColor.transparent)
    p = QPainter(ra)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    duong = QPainterPath()
    duong.addRoundedRect(QRectF(0, 0, rong, cao), ban_kinh, ban_kinh)
    p.setClipPath(duong)
    p.drawPixmap(0, 0, cat)
    p.setClipping(False)
    vien = QColor(MAU["vien"])
    vien.setAlpha(150)
    p.setPen(QPen(vien, 1.0))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRoundedRect(QRectF(0.5, 0.5, rong - 1.0, cao - 1.0), ban_kinh, ban_kinh)
    p.end()
    return ra


class BoNhoDemAnhBia:
    """Giu QPixmap da nap trong bo nho (LRU co gioi han).

    Ly do phai co: delegate ve lai hang chuc lan moi giay khi cuon, doc dia
    trong paint() se giat thay ro. Co gioi han toi da de thu vien hang nghin
    bai khong phinh RAM vo han.
    """

    def __init__(self, covers_dir: Path, toi_da: int = 256):
        self.covers_dir = Path(covers_dir)
        self.toi_da = max(1, int(toi_da))
        self._dem: OrderedDict[tuple, QPixmap] = OrderedDict()

    def _luu(self, khoa: tuple, pm: QPixmap) -> QPixmap:
        self._dem[khoa] = pm
        while len(self._dem) > self.toi_da:
            self._dem.popitem(last=False)
        return pm

    def lay(self, cover_path: str | None, kich_thuoc: int) -> QPixmap | None:
        if not cover_path:
            return None
        khoa = (cover_path, kich_thuoc)
        if khoa in self._dem:
            self._dem.move_to_end(khoa)
            return self._dem[khoa]

        tep = self.covers_dir / cover_path
        if not tep.exists():
            return None
        pm = QPixmap(str(tep))
        if pm.isNull():
            return None
        pm = pm.scaled(
            kich_thuoc,
            kich_thuoc,
            Qt.AspectRatioMode.KeepAspectRatioByExpanding,
            Qt.TransformationMode.SmoothTransformation,
        )
        return self._luu(khoa, pm)

    def lay_bo_goc(
        self, cover_path: str | None, rong: int, cao: int, ban_kinh: float = 8.0
    ) -> QPixmap | None:
        if not cover_path:
            return None
        khoa = (cover_path, rong, cao, int(ban_kinh))
        if khoa in self._dem:
            self._dem.move_to_end(khoa)
            return self._dem[khoa]

        tep = self.covers_dir / cover_path
        if not tep.exists():
            return None
        pm = QPixmap(str(tep))
        if pm.isNull():
            return None
        return self._luu(khoa, bo_goc_pixmap(pm, rong, cao, ban_kinh))
