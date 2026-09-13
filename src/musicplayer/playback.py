from pathlib import Path

from musicplayer.library import AppState, Library
from musicplayer.player import Player
from musicplayer.queue import Queue, RepeatMode

# Bam "bai truoc" sau khi da nghe qua nguong nay thi tua ve dau bai hien tai,
# thay vi lui han mot bai. Hanh vi quen thuoc o moi trinh phat nhac.
NGUONG_LUI_BAI_MS = 3000


class Playback:
    """Noi Queue, Player va Library.

    Day la khoi ma ke hoach 2b dung lai nguyen ven: giao dien Qt chi goi
    cac ham o day chu khong tu dau day lai Queue voi Player.
    """

    def __init__(
        self,
        library: Library,
        player: Player,
        queue: Queue,
        save_interval_sec: int = 5,
    ):
        self.library = library
        self.player = player
        self.queue = queue
        self.save_interval_sec = save_interval_sec
        self._volume = 70
        player.track_finished.connect(self._on_track_finished)

    @property
    def volume(self) -> int:
        return self._volume

    def _duong_dan(self, track) -> Path:
        return (self.library.paths.music_dir / track.file_path).resolve()

    def _on_track_finished(self) -> None:
        tiep = self.queue.advance_on_finish()
        if tiep is None:
            self.player.stop()
            return
        self.player.play(self._duong_dan(tiep))

    def play_current(self) -> None:
        track = self.queue.current
        if track is None:
            return
        self.player.play(self._duong_dan(track))

    def play_index(self, index: int) -> None:
        if self.queue.jump_to(index) is None:
            return
        self.play_current()

    def toggle_pause(self) -> None:
        if self.player.state == "playing":
            self.player.pause()
        elif self.player.state == "paused":
            self.player.resume()
        else:
            self.play_current()

    def next(self) -> None:
        tiep = self.queue.next()
        if tiep is None:
            self.player.stop()
            return
        self.player.play(self._duong_dan(tiep))

    def previous(self) -> None:
        if self.player.position_ms > NGUONG_LUI_BAI_MS:
            self.player.seek(0)
            return
        truoc = self.queue.previous()
        if truoc is None:
            return
        self.player.play(self._duong_dan(truoc))

    def set_volume(self, level: int) -> None:
        self._volume = max(0, min(100, int(level)))
        self.player.set_volume(self._volume)

    def set_repeat(self, mode: RepeatMode) -> None:
        self.queue.set_repeat(mode)

    def set_shuffle(self, on: bool) -> None:
        self.queue.set_shuffle(on)

    def save_state(self) -> None:
        track = self.queue.current
        self.library.save_state(
            AppState(
                current_track_id=track.id if track else None,
                position_ms=self.player.position_ms,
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
        # Khoi phuc o trang thai tam dung, khong tu phat.
        self.player.seek(state.position_ms)
