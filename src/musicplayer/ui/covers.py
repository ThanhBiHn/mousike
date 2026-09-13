from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap


class BoNhoDemAnhBia:
    """Giu QPixmap da nap trong bo nho.

    Ly do phai co: delegate ve lai hang chuc lan moi giay khi cuon, doc dia
    trong paint() se giat thay ro.
    """

    def __init__(self, covers_dir: Path):
        self.covers_dir = Path(covers_dir)
        self._dem: dict[tuple[str, int], QPixmap] = {}

    def lay(self, cover_path: str | None, kich_thuoc: int) -> QPixmap | None:
        if not cover_path:
            return None
        khoa = (cover_path, kich_thuoc)
        if khoa in self._dem:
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
        self._dem[khoa] = pm
        return pm
