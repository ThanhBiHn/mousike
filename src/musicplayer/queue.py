import random
from enum import StrEnum

from musicplayer.library import Track


class RepeatMode(StrEnum):
    OFF = "off"
    ONE = "one"
    ALL = "all"


class Queue:
    """Hang doi phat nhac. Python thuan, khong biet gi ve Qt.

    Ben trong giu _order la mot hoan vi cac chi so cua tracks, va _pos la
    vi tri tren hoan vi do. Che do ngau nhien chi la mot hoan vi khac, nho
    vay previous() luon quay dung ve bai vua nghe.
    """

    def __init__(self, tracks: list[Track], rng: random.Random | None = None):
        self._tracks = list(tracks)
        self._rng = rng or random.Random()
        self._order = list(range(len(self._tracks)))
        self._pos = 0 if self._tracks else -1
        self._shuffle = False
        self._repeat = RepeatMode.OFF

    @property
    def tracks(self) -> list[Track]:
        return list(self._tracks)

    @property
    def current(self) -> Track | None:
        if self._pos < 0 or not self._tracks:
            return None
        return self._tracks[self._order[self._pos]]

    @property
    def current_index(self) -> int:
        if self._pos < 0 or not self._tracks:
            return -1
        return self._order[self._pos]

    @property
    def shuffle(self) -> bool:
        return self._shuffle

    @property
    def repeat(self) -> RepeatMode:
        return self._repeat

    def set_repeat(self, mode: RepeatMode) -> None:
        self._repeat = mode

    def set_shuffle(self, on: bool) -> None:
        if on == self._shuffle:
            return
        dang_nghe = self.current_index
        self._shuffle = on
        if not self._tracks:
            return
        if on:
            self._order = list(range(len(self._tracks)))
            self._rng.shuffle(self._order)
            # Dua bai dang phat ve dau hoan vi de no van la bai hien tai.
            vi_tri = self._order.index(dang_nghe)
            self._order[0], self._order[vi_tri] = self._order[vi_tri], self._order[0]
            self._pos = 0
        else:
            self._order = list(range(len(self._tracks)))
            self._pos = dang_nghe

    def jump_to(self, index: int) -> Track | None:
        if not self._tracks or not 0 <= index < len(self._tracks):
            return None
        self._pos = self._order.index(index)
        return self.current

    def next(self) -> Track | None:
        """Nguoi dung bam bai sau."""
        if not self._tracks:
            return None
        if self._pos + 1 < len(self._order):
            self._pos += 1
            return self.current
        # Da o cuoi. Lap-mot-bai cung quay vong, vi nguoi dung da noi ro
        # ho muon di tiep.
        if self._repeat in (RepeatMode.ALL, RepeatMode.ONE):
            self._pos = 0
            return self.current
        return None

    def previous(self) -> Track | None:
        if not self._tracks:
            return None
        if self._pos - 1 >= 0:
            self._pos -= 1
            return self.current
        if self._repeat == RepeatMode.ALL:
            self._pos = len(self._order) - 1
            return self.current
        return self.current

    def advance_on_finish(self) -> Track | None:
        """Bai hat tu phat het."""
        if not self._tracks:
            return None
        if self._repeat == RepeatMode.ONE:
            return self.current
        if self._pos + 1 < len(self._order):
            self._pos += 1
            return self.current
        if self._repeat == RepeatMode.ALL:
            self._pos = 0
            return self.current
        return None
