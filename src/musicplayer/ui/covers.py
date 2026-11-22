from collections import OrderedDict
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap


class BoNhoDemAnhBia:
    """Giu QPixmap da nap trong bo nho (LRU co gioi han).

    Ly do phai co: delegate ve lai hang chuc lan moi giay khi cuon, doc dia
    trong paint() se giat thay ro. Co gioi han toi da de thu vien hang nghin
    bai khong phinh RAM vo han.
    """

    def __init__(self, covers_dir: Path, toi_da: int = 256):
        self.covers_dir = Path(covers_dir)
        self.toi_da = max(1, int(toi_da))
        self._dem: OrderedDict[tuple[str, int], QPixmap] = OrderedDict()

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
        self._dem[khoa] = pm
        while len(self._dem) > self.toi_da:
            self._dem.popitem(last=False)
        return pm
