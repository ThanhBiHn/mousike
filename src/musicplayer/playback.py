from pathlib import Path

from PySide6.QtCore import QObject, Signal

from musicplayer.library import AppState, Library
from musicplayer.player import Player
from musicplayer.queue import Queue, RepeatMode

# Bam "bai truoc" sau khi da nghe qua nguong nay thi tua ve dau bai hien tai,
# thay vi lui han mot bai. Hanh vi quen thuoc o moi trinh phat nhac.
NGUONG_LUI_BAI_MS = 3000

# Nghe du lau moi tinh la "da nghe". Ghi ngay luc bam phat thi luot qua 20 bai
# se khien ca 20 vao muc Nghe gan day, lam muc do vo dung.
NGUONG_DA_NGHE_MS = 10000


class Playback(QObject):
    """Noi Queue, Player va Library.

    Day la khoi ma giao dien dung lai nguyen ven: no chi goi cac ham o day
    chu khong tu dau day lai Queue voi Player. Neu giao dien tu noi, ta se co
    hai ban logic phat nhac lech nhau va moi sua loi phai lam hai lan.
    """

    track_changed = Signal(object)
    state_changed = Signal(str)
    queue_changed = Signal()
    # Bai hoc 2a: PySide6 so khop chu ky tin hieu theo dung TEN kieu. Signal(int)
    # va ca Signal("qint64") deu bi tu choi du qint64 voi qlonglong la mot.
    position_changed = Signal("qlonglong")
    duration_changed = Signal("qlonglong")

    def __init__(
        self,
        library: Library,
        player: Player,
        queue: Queue,
        save_interval_sec: int = 5,
        parent: QObject | None = None,
    ):
        super().__init__(parent)
        self.library = library
        self.player = player
        self.queue = queue
        self.save_interval_sec = save_interval_sec
        self._volume = 70
        self._playback_rate = 1.0
        self._da_ghi_nghe: set[int] = set()
        self._id_khoi_phuc: int | None = None
        self._vi_tri_khoi_phuc_ms: int = 0
        player.track_finished.connect(self._on_track_finished)
        player.position_changed.connect(self._on_vi_tri_doi)
        player.position_changed.connect(self.position_changed)
        player.duration_changed.connect(self.duration_changed)
        player.state_changed.connect(self.state_changed)
        self.preload_blocked = lambda: False
        if hasattr(player, "set_next_source"):
            player.set_next_source(self._next_source)

    def _next_source(self) -> Path | None:
        if self.preload_blocked():
            return None
        track = self.queue.peek_on_finish()
        return self.library.paths.music_dir / track.file_path if track is not None else None

    @property
    def volume(self) -> int:
        return self._volume

    @property
    def vi_tri_khoi_phuc_ms(self) -> int:
        """Vi tri dang cho khoi phuc cua bai hien tai (neu chua bam phat)."""
        track = self.queue.current
        if track is not None and track.id == self._id_khoi_phuc:
            return self._vi_tri_khoi_phuc_ms
        return 0

    def _duong_dan(self, track) -> Path:
        return (self.library.paths.music_dir / track.file_path).resolve()

    def _ghi_da_nghe_neu_du(self, track, vi_tri_ms: int) -> None:
        if (
            track is not None
            and track.id not in self._da_ghi_nghe
            and vi_tri_ms >= NGUONG_DA_NGHE_MS
        ):
            self.library.mark_played(track.id)
            self._da_ghi_nghe.add(track.id)

    def _on_vi_tri_doi(self, ms: int) -> None:
        # Ghi nhan nghe gan day ngay trong luc phat, khong phu thuoc vao viec
        # nguoi dung co dong cua so hay thu nho ve khay hay khong.
        if self.player.state == "playing":
            self._ghi_da_nghe_neu_du(self.queue.current, int(ms))

    def _phat_bai(self, track, giu_khoi_phuc: bool = False) -> None:
        """Mot cho duy nhat phat nhac va bao doi bai.

        Gom lai day de khong co duong nao doi bai ma quen phat track_changed,
        giao dien se hien sai bai.
        """
        if track is None:
            self._id_khoi_phuc = None
            self._vi_tri_khoi_phuc_ms = 0
            self.player.stop()
            self.track_changed.emit(None)
            return

        vi_tri = (
            self._vi_tri_khoi_phuc_ms
            if giu_khoi_phuc and self._id_khoi_phuc == track.id
            else 0
        )
        self._id_khoi_phuc = None
        self._vi_tri_khoi_phuc_ms = 0

        self.player.play(self._duong_dan(track))
        if hasattr(self.player, "set_playback_rate") and self._playback_rate != 1.0:
            self.player.set_playback_rate(self._playback_rate)
        if vi_tri > 0:
            self.player.seek(vi_tri)
        self.track_changed.emit(track)
        self.queue_changed.emit()

    def _on_track_finished(self) -> None:
        self._phat_bai(self.queue.advance_on_finish())

    def play_current(self) -> None:
        track = self.queue.current
        if track is None:
            return
        self._phat_bai(track, giu_khoi_phuc=True)

    def play_index(self, index: int) -> None:
        track = self.queue.jump_to(index)
        if track is None:
            return
        self._phat_bai(track)

    def play_tracks(self, tracks: list, index: int = 0) -> None:
        """Thay ca hang doi bang danh sach dua vao roi phat bai thu index.

        Giao dien dung ham nay chu khong dung play_index: chi so DONG tren man
        hinh khong phai chi so trong HANG DOI. Loc thu vien roi bam dup, hoac
        bam mot bai vua tai ve, se phat sai bai neu lan lon hai thu do.
        """
        self._phat_bai(self.queue.dat_tracks(tracks, index))

    def toggle_pause(self) -> None:
        if self.player.state == "playing":
            self.player.pause()
        elif self.player.state == "paused":
            self.player.resume()
        else:
            self.play_current()

    def next(self) -> None:
        self._phat_bai(self.queue.next())

    def previous(self) -> None:
        if self.player.position_ms > NGUONG_LUI_BAI_MS:
            self.player.seek(0)
            return
        truoc = self.queue.previous()
        if truoc is None:
            return
        self._phat_bai(truoc)

    def seek(self, ms: int) -> None:
        self._id_khoi_phuc = None
        self._vi_tri_khoi_phuc_ms = 0
        self.player.seek(max(0, int(ms)))

    def tua_tuong_doi(self, delta_ms: int) -> None:
        """Tua nhanh/lui theo khoang tuong doi (dung cho phim tat mui ten)."""
        if self.queue.current is None:
            return
        hien_tai = self.player.position_ms
        if hien_tai == 0 and self.vi_tri_khoi_phuc_ms > 0:
            hien_tai = self.vi_tri_khoi_phuc_ms
        tong = getattr(self.player, "duration_ms", 0) or (
            self.queue.current.duration_sec * 1000
        )
        dich = max(0, hien_tai + int(delta_ms))
        if tong > 0:
            dich = min(tong, dich)
        self.seek(dich)

    def set_volume(self, level: int) -> None:
        self._volume = max(0, min(100, int(level)))
        self.player.set_volume(self._volume)

    def doi_am_luong_tuong_doi(self, delta: int) -> int:
        self.set_volume(self._volume + int(delta))
        return self._volume

    def chen_ke_tiep(self, tracks: list) -> int:
        truoc_rong = self.queue.current is None
        so = self.queue.chen_ke_tiep(tracks)
        if truoc_rong and self.queue.current is not None:
            self.track_changed.emit(self.queue.current)
        if so:
            self.queue_changed.emit()
        return so

    def them_vao_cuoi(self, tracks: list) -> int:
        truoc_rong = self.queue.current is None
        so = self.queue.them_vao_cuoi(tracks)
        if truoc_rong and self.queue.current is not None:
            self.track_changed.emit(self.queue.current)
        if so:
            self.queue_changed.emit()
        return so

    def cap_nhat_track(self, track) -> None:
        if track is None:
            return
        self.queue.cap_nhat_track(track)
        if self.queue.current is not None and self.queue.current.id == track.id:
            self.track_changed.emit(track)
        self.queue_changed.emit()

    def nhay_toi_vi_tri_hang(self, vi_tri: int) -> None:
        track = self.queue.nhay_toi_vi_tri_hang(vi_tri)
        if track is not None:
            self._phat_bai(track)

    def di_chuyen_trong_hang(self, tu_vi_tri: int, toi_vi_tri: int) -> bool:
        ok = self.queue.di_chuyen_trong_hang(tu_vi_tri, toi_vi_tri)
        if ok:
            self.queue_changed.emit()
        return ok

    def go_khoi_hang(self, vi_tri: int) -> bool:
        ok = self.queue.go_khoi_hang(vi_tri)
        if ok:
            self.queue_changed.emit()
        return ok

    @property
    def playback_rate(self) -> float:
        return self._playback_rate

    def set_playback_rate(self, rate: float) -> float:
        toc_do = max(0.5, min(2.5, float(rate)))
        self._playback_rate = toc_do
        if hasattr(self.player, "set_playback_rate"):
            self.player.set_playback_rate(toc_do)
        return toc_do

    def set_repeat(self, mode: RepeatMode) -> None:
        self.queue.set_repeat(mode)

    def set_shuffle(self, on: bool) -> None:
        self.queue.set_shuffle(on)
        self.queue_changed.emit()

    def save_state(self) -> None:
        track = self.queue.current
        self._ghi_da_nghe_neu_du(track, self.player.position_ms)

        # Mo app roi dong ngay truoc khi bam phat thi player.position_ms la 0
        # (chua nap file). Giu lai vi tri khoi phuc de khong ghi de thanh 0.
        vi_tri = self.player.position_ms
        if (
            track is not None
            and self._id_khoi_phuc == track.id
            and self.player.state == "stopped"
            and vi_tri == 0
        ):
            vi_tri = self._vi_tri_khoi_phuc_ms

        self.library.save_state(
            AppState(
                current_track_id=track.id if track else None,
                position_ms=vi_tri,
                volume=self._volume,
                repeat_mode=str(self.queue.repeat),
                shuffle=self.queue.shuffle,
                # Giu lai hinh hoc cua so ma ke hoach 2b se dung, dung de
                # moi lan luu trang thai phat nhac lai xoa mat no.
                window_geometry=self.library.load_state().window_geometry,
            )
        )

    def restore_state(self) -> None:
        state = self.library.load_state()
        self.set_volume(state.volume)
        self.queue.set_repeat(RepeatMode(state.repeat_mode))
        self.queue.set_shuffle(state.shuffle)

        track = self.library.track_by_id(state.current_track_id)
        if track is None:
            return
        for i, t in enumerate(self.queue.tracks):
            if t.id == track.id:
                self.queue.jump_to(i)
                break
        # Khoi phuc o trang thai tam dung, khong tu phat. Luu vi tri de ap
        # dung dung luc bam phat lan dau (player chua co nguon luc nay).
        vi_tri = max(0, int(state.position_ms))
        self._id_khoi_phuc = track.id
        self._vi_tri_khoi_phuc_ms = vi_tri
        self.player.seek(vi_tri)
