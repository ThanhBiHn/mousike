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

    def dat_tracks(self, tracks: list[Track], index: int = 0) -> Track | None:
        """Thay ca danh sach bai, nhay toi bai thu index. Giu che do lap va
        ngau nhien.

        Dung khi danh sach dang hien tren man hinh tro thanh hang doi. Khong co
        ham nay thi chi so DONG tren man hinh bi dung lam chi so trong HANG DOI
        - hai khong gian chi so khac nhau - nen loc thu vien roi bam dup se
        phat sai bai, va bai moi tai ve khong vao duoc hang doi.
        """
        self._tracks = list(tracks)
        self._order = list(range(len(self._tracks)))
        if not self._tracks:
            self._pos = -1
            return None

        if not 0 <= index < len(self._tracks):
            index = 0

        if self._shuffle:
            self._rng.shuffle(self._order)
            # Dua bai vua chon ve dau hoan vi, giong het set_shuffle.
            vi_tri = self._order.index(index)
            self._order[0], self._order[vi_tri] = self._order[vi_tri], self._order[0]
            self._pos = 0
        else:
            self._pos = self._order.index(index)
        return self.current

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

    def xoa_theo_ids(self, ids: set[int]) -> bool:
        """Loai cac bai da bi xoa khoi hang doi. Tra True neu bai dang phat bi xoa.

        Giu nguyen thu tu hien tai (ke ca hoan vi ngau nhien) va giu dung bai
        dang phat neu no khong nam trong danh sach bi xoa.
        """
        if not ids or not self._tracks:
            return False

        dang_nghe = self.current
        bi_xoa_hien_tai = dang_nghe is not None and dang_nghe.id in ids

        cu_sang_moi: dict[int, int] = {}
        tracks_moi: list[Track] = []
        for idx_cu, track in enumerate(self._tracks):
            if track.id not in ids:
                cu_sang_moi[idx_cu] = len(tracks_moi)
                tracks_moi.append(track)

        if len(tracks_moi) == len(self._tracks):
            return False

        order_moi = [cu_sang_moi[i] for i in self._order if i in cu_sang_moi]
        pos_cu = self._pos
        self._tracks = tracks_moi
        self._order = order_moi

        if not self._tracks:
            self._pos = -1
        elif dang_nghe is not None and not bi_xoa_hien_tai:
            vi_tri_moi = next(
                i for i, t in enumerate(self._tracks) if t.id == dang_nghe.id
            )
            self._pos = self._order.index(vi_tri_moi)
        else:
            self._pos = min(max(0, pos_cu), len(self._order) - 1)
        return bi_xoa_hien_tai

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
