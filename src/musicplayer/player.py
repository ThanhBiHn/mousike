from pathlib import Path

from PySide6.QtCore import QObject, QUrl, Signal
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer, QtAudio


class Player(QObject):
    """Vo mong boc QMediaPlayer. Chi phat file tu o cung.

    Khong biet hang doi, khong doc database, khong cham mang. Giu mong nhu
    vay de sau nay can doi tang am thanh (vi du de lam equalizer, thu ma
    QMediaPlayer khong ho tro) thi chi phai viet lai mot file nay.
    """

    track_finished = Signal()
    # QMediaPlayer phat positionChanged va durationChanged kieu qlonglong.
    # PySide6 so khop chu ky tin hieu theo dung TEN kieu chu khong quy ve kieu
    # nen, nen Signal(int) va ca Signal("qint64") deu bi tu choi du qint64 va
    # qlonglong la mot. Phai viet dung "qlonglong". Trong Python van la int.
    position_changed = Signal("qlonglong")
    duration_changed = Signal("qlonglong")
    state_changed = Signal(str)

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._player = QMediaPlayer(self)
        self._audio = QAudioOutput(self)
        self._player.setAudioOutput(self._audio)
        self._state = "stopped"
        self._vi_tri_cho_ms: int | None = None
        self._playback_rate = 1.0

        self._player.positionChanged.connect(self.position_changed)
        self._player.durationChanged.connect(self.duration_changed)
        self._player.mediaStatusChanged.connect(self._on_media_status)
        self._player.playbackStateChanged.connect(self._on_playback_state)

        self.set_volume(70)

    def _on_media_status(self, status: QMediaPlayer.MediaStatus) -> None:
        if (
            status
            in (
                QMediaPlayer.MediaStatus.LoadedMedia,
                QMediaPlayer.MediaStatus.BufferedMedia,
            )
            and self._vi_tri_cho_ms is not None
        ):
            vi_tri = self._vi_tri_cho_ms
            self._vi_tri_cho_ms = None
            self._player.setPosition(vi_tri)
            return

        # Chi day la "het bai" that su. QMediaPlayer bao StoppedState cho ca
        # truong hop nguoi dung bam dung, nen khong duoc dua vao trang thai do:
        # nham cho nay se thanh tu nhay bai moi lan bam dung.
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            self._vi_tri_cho_ms = None
            self._set_state("stopped")
            self.track_finished.emit()

    def _on_playback_state(self, state: QMediaPlayer.PlaybackState) -> None:
        if state == QMediaPlayer.PlaybackState.PlayingState:
            self._set_state("playing")
        elif state == QMediaPlayer.PlaybackState.PausedState:
            self._set_state("paused")
        else:
            self._set_state("stopped")

    def _set_state(self, state: str) -> None:
        if state != self._state:
            self._state = state
            self.state_changed.emit(state)

    def play(self, file_path: Path) -> None:
        self._vi_tri_cho_ms = None
        self._player.setSource(QUrl.fromLocalFile(str(Path(file_path).resolve())))
        self._player.play()

    def pause(self) -> None:
        self._player.pause()

    def resume(self) -> None:
        self._player.play()

    def stop(self) -> None:
        self._vi_tri_cho_ms = None
        self._player.stop()

    def seek(self, ms: int) -> None:
        muc = max(0, int(ms))
        # QMediaPlayer bo qua setPosition khi file dang nap (LoadingMedia)
        # hoac chua co nguon. Giu lai de ap dung ngay khi media nap xong.
        if self._player.mediaStatus() in (
            QMediaPlayer.MediaStatus.NoMedia,
            QMediaPlayer.MediaStatus.LoadingMedia,
        ):
            self._vi_tri_cho_ms = muc
        else:
            self._vi_tri_cho_ms = None
        self._player.setPosition(muc)

    def set_volume(self, level: int) -> None:
        muc = max(0, min(100, int(level)))
        # Tai nguoi nghe theo thang lo-ga-rit. Gan thang muc/100 se cho cam giac
        # nhay het co o nua dau thanh truot roi gan nhu khong doi o nua sau.
        self._audio.setVolume(
            QtAudio.convertVolume(
                muc / 100.0,
                QtAudio.VolumeScale.LogarithmicVolumeScale,
                QtAudio.VolumeScale.LinearVolumeScale,
            )
        )

    def set_playback_rate(self, rate: float) -> None:
        toc_do = max(0.5, min(2.5, float(rate)))
        self._playback_rate = toc_do
        self._player.setPlaybackRate(toc_do)

    @property
    def playback_rate(self) -> float:
        return self._playback_rate

    @property
    def position_ms(self) -> int:
        return self._player.position()

    @property
    def duration_ms(self) -> int:
        return self._player.duration()

    @property
    def state(self) -> str:
        return self._state
