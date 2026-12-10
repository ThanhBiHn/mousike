from collections import OrderedDict
from pathlib import Path

import numpy as np
from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtMultimedia import QAudioFormat, QAudioSink, QMediaDevices, QtAudio

from musicplayer.audio_pcm import (
    CHUNK_FRAMES,
    SAMPLE_RATE,
    AdaptiveCrossfade,
    BeatAlignedCrossfade,
    DecodedTrack,
    Equalizer,
    audio_options,
    executable,
)
from musicplayer.beatmatch import plan_beat_transition


class Player(QObject):
    """Play local files through a single PCM output, with one preloaded successor."""

    track_finished = Signal()
    position_changed = Signal("qlonglong")
    duration_changed = Signal("qlonglong")
    state_changed = Signal(str)
    error = Signal(str)

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._state = "stopped"
        self._playback_rate = 1.0
        self._position_ms = 0
        self._duration_ms = 0
        self._current = None
        self._next = None
        self._next_path = None
        self._next_source = lambda: None
        self._handoff = False
        self._manual_fade = None
        self._fade_frames = 0
        self._fade_done = 0
        self._fade_mixer = None
        self._gain_cache = OrderedDict()
        self._sink = None
        self._output = None
        self._pending = b""
        self._ffmpeg = executable("ffmpeg")
        self._ffprobe = executable("ffprobe")
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.setInterval(10)
        self._timer.timeout.connect(self._pump)

        self._eq_gains = None
        self.configure_audio({})
        self.set_volume(70)

    def configure_audio(self, config: dict) -> None:
        gains, self._gapless, fade, self._replaygain, self._adaptive_fade = audio_options(config)
        self._crossfade_frames = fade * SAMPLE_RATE
        self._beatmatch = config.get("audio_beatmatch_crossfade", False) is True
        if gains != self._eq_gains:
            self._equalizer = Equalizer(gains)
            self._eq_gains = gains

    def set_next_source(self, source) -> None:
        """Set a callable returning the path of the next automatic queue entry."""
        self._next_source = source

    def _set_state(self, state: str) -> None:
        if state != self._state:
            self._state = state
            self.state_changed.emit(state)

    def _set_position(self, ms: int) -> None:
        if ms != self._position_ms:
            self._position_ms = ms
            self.position_changed.emit(ms)

    def _set_duration(self, ms: int) -> None:
        if ms != self._duration_ms:
            self._duration_ms = ms
            self.duration_changed.emit(ms)

    def _decoder(self, path: Path, start_ms: int = 0) -> DecodedTrack:
        return DecodedTrack(path, start_ms, self._playback_rate, self._ffmpeg, self._ffprobe)

    def _open_output(self) -> bool:
        fmt = QAudioFormat()
        fmt.setSampleRate(SAMPLE_RATE)
        fmt.setChannelCount(2)
        fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)
        device = QMediaDevices.defaultAudioOutput()
        if device.isNull() or not device.isFormatSupported(fmt):
            self._fail("Thiết bị âm thanh không hỗ trợ PCM stereo 48 kHz.")
            return False
        self._sink = QAudioSink(device, fmt, self)
        self._sink.setBufferSize(CHUNK_FRAMES * 4 * 4)
        self._output = self._sink.start()
        if self._output is None or self._sink.error() != QtAudio.Error.NoError:
            self._fail("Không mở được thiết bị âm thanh.")
            return False
        return True

    def play(self, file_path: Path) -> None:
        path = Path(file_path).resolve()
        if self._handoff and self._current is not None and path == self._current.path:
            self._handoff = False
            return
        if not self._use_preloaded_crossfade(path):
            self._start(path, 0, "playing")

    def _use_preloaded_crossfade(self, path: Path) -> bool:
        outgoing, incoming = self._current, self._next
        if self._state != "playing" or incoming is None or incoming.path != path or incoming.failed:
            return False

        frames = self._fade_frames
        done = self._fade_done
        mixer = self._fade_mixer
        if not frames:
            frames = min(self._crossfade_frames, outgoing.available(), incoming.available() // 2)
            if not frames:
                return False
            mixer = AdaptiveCrossfade() if self._adaptive_fade else None

        self._cancel_manual_fade()
        self._current, self._next = incoming, None
        self._discard_next()
        self._manual_fade = (outgoing, frames, done, mixer)
        # Publish the new decoder's progress on the next pump, after track_changed.
        self._position_ms = 0
        self._duration_ms = 0
        return True

    def _cancel_manual_fade(self):
        if self._manual_fade is not None:
            self._manual_fade[0].cancel()
            self._manual_fade = None

    def _start(self, path: Path, ms: int, state: str, duration: int = 0) -> None:
        self._clear_stream()
        if not self._ffmpeg:
            self._fail("Không tìm thấy FFmpeg để phát nhạc.")
            return
        if not self._open_output():
            return
        self._current = self._decoder(path, ms)
        self._set_position(ms)
        self._set_duration(duration)
        self._set_state(state)
        if state == "paused":
            self._sink.suspend()
        self._timer.start()

    def pause(self) -> None:
        if self._state == "playing":
            self._sink.suspend()
            self._set_state("paused")

    def resume(self) -> None:
        if self._state == "paused":
            self._sink.resume()
            self._set_state("playing")

    def _discard_next(self):
        if self._next is not None:
            self._next.cancel()
            self._next = None
        self._next_path = None
        self._fade_frames = self._fade_done = 0
        self._fade_mixer = None

    def _clear_stream(self, *, drain=False):
        self._timer.stop()
        self._handoff = False
        self._discard_next()
        self._cancel_manual_fade()
        if self._current is not None:
            self._current.cancel()
            self._current = None
        if self._sink is not None:
            if drain:
                self._sink.stop()
            else:
                self._sink.reset()
            self._sink.deleteLater()
            self._sink = self._output = None
        self._pending = b""
        self._equalizer.reset()

    def stop(self) -> None:
        self._clear_stream()
        self._set_state("stopped")
        self._set_position(0)

    def _fail(self, message: str):
        self.stop()
        self.error.emit(message)

    def seek(self, ms: int) -> None:
        if self._current is not None:
            ms = max(0, int(ms))
            if self._duration_ms:
                ms = min(self._duration_ms, ms)
            self._start(self._current.path, ms, self._state, self._duration_ms)

    def set_volume(self, level: int) -> None:
        self._volume = QtAudio.convertVolume(
            max(0, min(100, int(level))) / 100,
            QtAudio.VolumeScale.LogarithmicVolumeScale,
            QtAudio.VolumeScale.LinearVolumeScale,
        )

    def set_playback_rate(self, rate: float) -> None:
        rate = max(0.5, min(2.5, float(rate)))
        if rate != self._playback_rate:
            self._playback_rate = rate
            self.seek(self._position_ms)

    @property
    def playback_rate(self) -> float:
        return self._playback_rate

    @property
    def position_ms(self) -> int:
        return self._position_ms

    @property
    def duration_ms(self) -> int:
        return self._duration_ms

    @property
    def state(self) -> str:
        return self._state

    def _preload_next(self):
        path = self._next_source() if self._gapless or self._crossfade_frames else None
        if path == self._next_path:
            return
        self._discard_next()
        if path is not None:
            self._next_path = path
            self._next = self._decoder(path.resolve())

    def _prepare_gain(self, track: DecodedTrack):
        if not self._replaygain or not track.metadata_ready:
            return
        key = track.cache_key
        if track.gain is None and key in self._gain_cache:
            track.gain = self._gain_cache[key]
            self._gain_cache.move_to_end(key)
        elif track.gain is None:
            track.analyze_gain()
        elif track.analysis_done and key not in self._gain_cache:
            self._gain_cache[key] = track.gain
            if len(self._gain_cache) > 256:
                self._gain_cache.popitem(last=False)

    def _apply_replaygain(self, track: DecodedTrack, pcm: np.ndarray) -> np.ndarray:
        target = track.gain if self._replaygain and track.gain is not None else 1.0
        previous = track.applied_gain
        track.applied_gain = target
        if previous is not None and previous != target:
            return pcm * np.linspace(previous, target, len(pcm))[:, None]
        return pcm if target == 1 else pcm * target

    def _render(self, count: int) -> bytes:
        current, upcoming = self._current, self._next
        remaining = None if current.total_frames is None else current.total_frames - current.position
        if self._manual_fade is None and remaining is not None and upcoming is not None and not upcoming.failed:
            if not self._fade_frames:
                # Preserve at least half of each track outside its outgoing fade.
                next_frames = upcoming.total_frames
                if next_frames is None:
                    next_frames = round(upcoming.duration_ms * SAMPLE_RATE / (1000 * upcoming.rate))
                fade = min(self._crossfade_frames, current.total_frames // 2, next_frames // 2)
                plan = self._beat_transition(current, upcoming, fade, remaining)
                if plan is not None:
                    fade = plan.frames
                if remaining > fade:
                    count = min(count, remaining - fade)
                elif fade and upcoming.available() >= remaining:
                    self._fade_frames = remaining
                    if plan is not None:
                        upcoming.take(plan.incoming_offset)
                        self._fade_mixer = BeatAlignedCrossfade(remaining, plan.beat_frames, self._adaptive_fade)
                    else:
                        self._fade_mixer = AdaptiveCrossfade() if self._adaptive_fade else None
            if self._fade_frames:
                count = min(count, remaining)

        if self._manual_fade is not None:
            outgoing, frames, done, mixer = self._manual_fade
            count = min(count, frames - done)

        pcm = current.take(count)
        if not len(pcm):
            return b""
        pcm = self._apply_replaygain(current, pcm)
        if self._manual_fade is not None:
            tail = self._apply_replaygain(outgoing, outgoing.take(len(pcm)))
            pcm = self._mix_fade(tail, pcm, done, frames, mixer)
            done += len(pcm)
            if done == frames:
                self._cancel_manual_fade()
            else:
                self._manual_fade = (outgoing, frames, done, mixer)
        elif self._fade_frames:
            incoming = self._apply_replaygain(upcoming, upcoming.take(len(pcm)))
            pcm = self._mix_fade(pcm, incoming, self._fade_done, self._fade_frames, self._fade_mixer)
            self._fade_done += len(pcm)
        pcm = self._equalizer.process(pcm) * self._volume
        return np.clip(pcm * 32768, -32768, 32767).astype("<i2").tobytes()

    def _beat_transition(self, current, upcoming, fade, remaining):
        if not self._beatmatch or not fade or remaining > fade + CHUNK_FRAMES:
            return None
        if current.rate != 1 or upcoming.rate != 1:
            return None
        tail, head = current.beat_grids.get("tail"), upcoming.beat_grids.get("head")
        if tail is None or head is None:
            return None
        end = current.start_ms / 1000 + current.total_frames / SAMPLE_RATE
        plan = plan_beat_transition(tail, head, end, fade, SAMPLE_RATE)
        if plan is None or remaining < plan.frames or upcoming.available() < plan.frames + plan.incoming_offset:
            return None
        return plan

    @staticmethod
    def _mix_fade(outgoing, incoming, done, frames, mixer):
        progress = (done + np.arange(1, len(outgoing) + 1)) / frames
        if mixer is None:
            weight = progress[:, None]
            return outgoing * (1 - weight) + incoming * weight
        return mixer.mix(outgoing, incoming, progress)

    def _finish(self):
        current, upcoming = self._current, self._next
        if current.failed or (current.total_frames == 0 and current.start_ms == 0):
            self._fail(f"Không phát được tệp {current.path.name}.")
            return
        continuous = self._gapless or self._fade_done > 0
        if continuous and upcoming is not None and not upcoming.failed and upcoming.available():
            current.cancel()
            self._current, self._next = upcoming, None
            self._next_path = None
            self._fade_frames = self._fade_done = 0
            self._fade_mixer = None
            self._handoff = True
            self.track_finished.emit()
            if self._current is upcoming:
                self._publish_progress(new_track=True)
            self._handoff = False
        elif self._sink.state() == QtAudio.State.IdleState:
            # Qt's queue is empty. Let the audio backend drain its final samples.
            self._clear_stream(drain=True)
            self._set_state("stopped")
            self.track_finished.emit()

    def _publish_progress(self, new_track=False):
        current = self._current
        duration = current.duration_ms or (0 if new_track else self._duration_ms)
        if not duration and current.total_frames is not None:
            duration = current.start_ms + round(current.total_frames * current.rate * 1000 / SAMPLE_RATE)
        ms = current.start_ms + round(current.position * current.rate * 1000 / SAMPLE_RATE)
        position = min(ms, duration) if duration else ms
        if new_track:
            self._duration_ms, self._position_ms = duration, position
            self.duration_changed.emit(duration)
            self.position_changed.emit(position)
        else:
            self._set_duration(duration)
            self._set_position(position)

    def _pump(self):
        if self._state != "playing":
            return
        if self._sink.error() not in (QtAudio.Error.NoError, QtAudio.Error.UnderrunError):
            self._fail("Thiết bị âm thanh đã ngừng hoạt động.")
            return
        self._preload_next()
        current = self._current
        self._prepare_gain(current)
        if self._next is not None:
            self._prepare_gain(self._next)
            if self._beatmatch and self._crossfade_frames:
                current.analyze_beats("tail")
                self._next.analyze_beats("head")
        # Keep queued audio short so controls stay responsive.
        for _ in range(4):
            free = self._sink.bytesFree()
            if self._pending:
                written = self._output.write(self._pending[:free]) if free else 0
                if written < 0:
                    self._fail("Không ghi được dữ liệu âm thanh.")
                    return
                self._pending = self._pending[written:]
                if self._pending:
                    break
            if current.position == current.total_frames:
                self._publish_progress()
                self._finish()
                if self._state != "playing" or self._current is current or self._current is None:
                    return
                current = self._current
            frames = min(CHUNK_FRAMES, self._sink.bytesFree() // 4)
            if not frames:
                break
            self._pending = self._render(frames)
            if not self._pending:
                break
        self._publish_progress()
