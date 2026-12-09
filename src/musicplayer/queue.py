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

    def _tim_hoac_them_track(self, track: Track) -> int:
        for i, t in enumerate(self._tracks):
            if t.id == track.id:
                self._tracks[i] = track
                return i
        self._tracks.append(track)
        return len(self._tracks) - 1

    def chen_ke_tiep(self, tracks: list[Track]) -> int:
        """Chen cac bai ngay sau bai dang phat ma khong ngat nhac hien tai."""
        if not tracks:
            return 0
        if not self._tracks or self._pos < 0:
            self.dat_tracks(tracks, 0)
            return len(tracks)

        dang_nghe_idx = self._order[self._pos]
        can_chen: list[int] = []
        for track in tracks:
            idx = self._tim_hoac_them_track(track)
            if idx == dang_nghe_idx or idx in can_chen:
                continue
            can_chen.append(idx)

        if not can_chen:
            return 0

        # Go vi tri cu trong _order (neu da nam trong hang) truoc khi chen sau _pos.
        tap = set(can_chen)
        order_moi: list[int] = []
        pos_moi = self._pos
        for vi_tri, idx in enumerate(self._order):
            if idx in tap:
                if vi_tri < self._pos:
                    pos_moi -= 1
                continue
            order_moi.append(idx)

        self._pos = pos_moi
        vi_tri_chen = self._pos + 1
        order_moi[vi_tri_chen:vi_tri_chen] = can_chen
        self._order = order_moi
        return len(can_chen)

    def them_vao_cuoi(self, tracks: list[Track]) -> int:
        """Them cac bai vao cuoi thu tu phat hien tai."""
        if not tracks:
            return 0
        if not self._tracks or self._pos < 0:
            self.dat_tracks(tracks, 0)
            return len(tracks)

        so = 0
        for track in tracks:
            idx = self._tim_hoac_them_track(track)
            if idx not in self._order:
                self._order.append(idx)
                so += 1
            elif self._order[self._pos] != idx:
                # Chuyen xuong cuoi hang doi neu dang nam phia truoc/giua.
                vi_tri = self._order.index(idx)
                if vi_tri < self._pos:
                    self._pos -= 1
                self._order.pop(vi_tri)
                self._order.append(idx)
                so += 1
        return so

    def cap_nhat_track(self, track: Track) -> bool:
        """Dong bo lai metadata cua bai da sua trong hang doi hien tai."""
        for i, t in enumerate(self._tracks):
            if t.id == track.id:
                self._tracks[i] = track
                return True
        return False

    def danh_sach_hang_doi(self) -> list[tuple[int, Track]]:
        """Tra ve danh sach (vi_tri_trong_hang, Track) theo dung thu tu sap phat."""
        return [(i, self._tracks[idx]) for i, idx in enumerate(self._order)]

    def vi_tri_hien_tai(self) -> int:
        return self._pos

    def nhay_toi_vi_tri_hang(self, vi_tri: int) -> Track | None:
        if not self._tracks or not 0 <= vi_tri < len(self._order):
            return None
        self._pos = vi_tri
        return self.current

    def di_chuyen_trong_hang(self, tu_vi_tri: int, toi_vi_tri: int) -> bool:
        """Doi vi tri mot muc trong thu tu phat hien tai, giu dung bai dang phat."""
        n = len(self._order)
        if not (0 <= tu_vi_tri < n and 0 <= toi_vi_tri < n) or tu_vi_tri == toi_vi_tri:
            return False
        dang_nghe_idx = self._order[self._pos] if 0 <= self._pos < n else None
        muc = self._order.pop(tu_vi_tri)
        self._order.insert(toi_vi_tri, muc)
        if dang_nghe_idx is not None:
            self._pos = self._order.index(dang_nghe_idx)
        return True

    def go_khoi_hang(self, vi_tri: int) -> bool:
        """Go mot muc khoi hang doi sap phat (khong go bai dang phat)."""
        n = len(self._order)
        if not 0 <= vi_tri < n or vi_tri == self._pos:
            return False
        self._order.pop(vi_tri)
        if vi_tri < self._pos:
            self._pos -= 1
        return True

    def _position_on_finish(self) -> int | None:
        if not self._tracks:
            return None
        if self._repeat == RepeatMode.ONE:
            return self._pos
        if self._pos + 1 < len(self._order):
            return self._pos + 1
        return 0 if self._repeat == RepeatMode.ALL else None

    def peek_on_finish(self) -> Track | None:
        position = self._position_on_finish()
        return None if position is None else self._tracks[self._order[position]]

    def advance_on_finish(self) -> Track | None:
        """Bai hat tu phat het."""
        position = self._position_on_finish()
        if position is None:
            return None
        self._pos = position
        return self.current
