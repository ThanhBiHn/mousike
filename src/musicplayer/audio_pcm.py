"""Local decoding and DSP for a continuous stereo PCM stream."""

import json
import logging
import math
import re
import shutil
import subprocess
from pathlib import Path
from queue import Empty, Full, Queue
from threading import Event, Lock, Thread

import numpy as np
from scipy.signal import butter, sosfilt

from musicplayer.beatmatch import ANALYSIS_RATE, ANALYSIS_SECONDS, BeatGrid, detect_beat_grid
from musicplayer.config import DEFAULT_CROSSFADE_SEC
from musicplayer.paths import duong_ffmpeg

SAMPLE_RATE = 48_000
BLOCK_FRAMES = 4096
CHUNK_FRAMES = 960
MAX_CROSSFADE_SEC = 10
EQ_BANDS = (31, 62, 125, 250, 500, 1000, 2000, 4000, 8000, 16000)
LOG = logging.getLogger(__name__)


def audio_options(config: dict) -> tuple[list[int], bool, int, bool, bool]:
    gains = config.get("audio_eq_db")
    if not isinstance(gains, list) or len(gains) != len(EQ_BANDS):
        gains = [0] * len(EQ_BANDS)
    gains = [max(-12, min(12, gain)) if type(gain) is int else 0 for gain in gains]
    fade = config.get("audio_crossfade_sec", DEFAULT_CROSSFADE_SEC)
    fade = max(0, min(MAX_CROSSFADE_SEC, fade)) if type(fade) is int else DEFAULT_CROSSFADE_SEC
    return (
        gains,
        config.get("audio_gapless", True) is True,
        fade,
        config.get("audio_replaygain", False) is True,
        config.get("audio_adaptive_crossfade", True) is True,
    )


def executable(name: str) -> str | None:
    for filename in (f"{name}.exe", name):
        bundled = duong_ffmpeg() / filename
        if bundled.is_file():
            return str(bundled)
    return shutil.which(name)


def replaygain_factor(gain_db, peak=0) -> float | None:
    try:
        db = float(str(gain_db).lower().removesuffix("db").strip())
        peak = float(peak or 0)
    except (ValueError, TypeError):
        return None
    if not math.isfinite(db) or not math.isfinite(peak):
        return None
    factor = 10 ** (max(-60, min(30, db)) / 20)
    return min(factor, 1 / peak) if peak > 0 else factor


def _tagged_gain(metadata: dict) -> float | None:
    tags = {}
    for section in (metadata.get("format", {}), *metadata.get("streams", [])):
        tags.update({key.lower(): value for key, value in section.get("tags", {}).items()})
    return replaygain_factor(tags.get("replaygain_track_gain"), tags.get("replaygain_track_peak"))


class DecodedTrack:
    """Decode ahead on a worker. The Qt thread consumes complete PCM frames."""

    def __init__(self, path: Path, start_ms: int, rate: float, ffmpeg: str, ffprobe: str | None):
        self.path = path
        try:
            stat = path.stat()
            self.cache_key = (path, stat.st_size, stat.st_mtime_ns)
        except OSError:
            self.cache_key = (path, None, None)
        self.start_ms = start_ms
        self.rate = rate
        self.duration_ms = 0
        self.metadata_ready = False
        self.gain = None
        self.analysis_started = False
        self.analysis_done = False
        self.beat_grids: dict[str, BeatGrid | None] = {}
        self.total_frames: int | None = None
        self._produced_frames = 0
        self.failed = False
        self.position = 0
        self.applied_gain = None

        self._ffmpeg = ffmpeg
        self._ffprobe = ffprobe
        self._blocks = Queue(maxsize=math.ceil((MAX_CROSSFADE_SEC + 2) * SAMPLE_RATE / BLOCK_FRAMES))
        self._pending = np.empty((0, 2), dtype=np.float32)
        self._cancelled = Event()
        self._lock = Lock()
        self._processes = set()
        Thread(target=self._decode, daemon=True).start()

    def _spawn(self, args, *, stderr=subprocess.DEVNULL):
        with self._lock:
            if self._cancelled.is_set():
                raise OSError("Decoder cancelled")
            process = subprocess.Popen(
                args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=stderr,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            self._processes.add(process)
        return process

    def _done(self, process):
        with self._lock:
            self._processes.discard(process)

    def cancel(self):
        with self._lock:
            self._cancelled.set()
            for process in self._processes:
                try:
                    process.kill()
                except OSError:
                    pass

    def _probe(self) -> dict:
        if self._ffprobe is None:
            return {}
        process = self._spawn([
            self._ffprobe, "-v", "error", "-select_streams", "a:0",
            "-show_streams", "-show_format", "-of", "json", str(self.path),
        ])
        try:
            try:
                output, _ = process.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.communicate()
                return {}
            return json.loads(output) if process.returncode == 0 else {}
        finally:
            self._done(process)

    def _decode(self):
        frames = 0
        try:
            metadata = self._probe()
            stream = next(iter(metadata.get("streams", [])), {})
            container = metadata.get("format", {})
            try:
                duration = float(stream.get("duration") or container.get("duration") or 0)
                self.duration_ms = round(duration * 1000) if math.isfinite(duration) else 0
            except (TypeError, ValueError):
                pass
            self.gain = _tagged_gain(metadata)
            self.metadata_ready = True

            filters = []
            # AAC in MP4 may decode a partial final frame as a full frame.
            # The stream duration excludes this encoder padding.
            if stream.get("codec_name") == "aac" and "mp4" in container.get("format_name", ""):
                if self.duration_ms:
                    filters.append(f"atrim=duration={max(0, duration - self.start_ms / 1000):.9f}")
            if self.rate > 2:
                filters.extend(("atempo=2", f"atempo={self.rate / 2:.6f}"))
            elif self.rate != 1:
                filters.append(f"atempo={self.rate:.6f}")
            args = [self._ffmpeg, "-nostdin", "-v", "error", "-threads", "1"]
            if self.start_ms:
                args += ["-ss", f"{self.start_ms / 1000:.3f}"]
            args += ["-i", str(self.path), "-map", "0:a:0"]
            if filters:
                args += ["-af", ",".join(filters)]
            args += ["-ac", "2", "-ar", str(SAMPLE_RATE), "-f", "f32le", "pipe:1"]
            process = self._spawn(args)
            try:
                with process.stdout as output:
                    while not self._cancelled.is_set():
                        data = output.read(BLOCK_FRAMES * 8)
                        if not data:
                            break
                        block = np.frombuffer(data, dtype="<f4").reshape(-1, 2)
                        while not self._cancelled.is_set():
                            try:
                                self._blocks.put(block, timeout=0.05)
                                frames += len(block)
                                self._produced_frames = frames
                                break
                            except Full:
                                continue
                self.failed = process.wait() != 0
            finally:
                self._done(process)
        except (OSError, ValueError) as error:
            if not self._cancelled.is_set():
                LOG.warning("Không giải mã được %s: %s", self.path.name, error)
            self.failed = True
        finally:
            self.total_frames = frames

    def available(self) -> int:
        return max(0, self._produced_frames - self.position)

    def take(self, count: int) -> np.ndarray:
        parts = []
        remaining = count
        while remaining:
            if not len(self._pending):
                try:
                    self._pending = self._blocks.get_nowait()
                except Empty:
                    break
            part = self._pending[:remaining]
            parts.append(part)
            self._pending = self._pending[len(part):]
            remaining -= len(part)
        self.position += count - remaining
        if not parts:
            return self._pending
        return parts[0] if len(parts) == 1 else np.concatenate(parts)

    def analyze_beats(self, edge: str):
        if self.rate != 1 or not self.metadata_ready or edge in self.beat_grids:
            return
        if edge == "tail" and not self.duration_ms:
            return
        self.beat_grids[edge] = None
        Thread(target=self._analyze_beats, args=(edge,), daemon=True).start()

    def _analyze_beats(self, edge: str):
        start = max(0, self.duration_ms / 1000 - ANALYSIS_SECONDS) if edge == "tail" else 0
        try:
            process = self._spawn([
                self._ffmpeg, "-nostdin", "-v", "error", "-threads", "1",
                "-ss", f"{start:.3f}", "-i", str(self.path), "-map", "0:a:0",
                "-t", str(ANALYSIS_SECONDS), "-ac", "1", "-ar", str(ANALYSIS_RATE),
                "-f", "f32le", "pipe:1",
            ])
            try:
                try:
                    raw, _ = process.communicate(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.communicate()
                    return
                if process.returncode == 0 and not self._cancelled.is_set():
                    self.beat_grids[edge] = detect_beat_grid(np.frombuffer(raw, dtype="<f4"), start)
            finally:
                self._done(process)
        except (OSError, ValueError):
            return

    def analyze_gain(self):
        if self.analysis_started:
            return
        self.analysis_started = True
        Thread(target=self._analyze_gain, daemon=True).start()

    def _analyze_gain(self):
        try:
            process = self._spawn([
                self._ffmpeg, "-nostdin", "-hide_banner", "-nostats", "-threads", "1",
                "-i", str(self.path), "-map", "0:a:0",
                "-af", "aformat=channel_layouts=stereo:sample_rates=44100,replaygain",
                "-f", "null", "-",
            ], stderr=subprocess.PIPE)
            try:
                try:
                    _, log = process.communicate(timeout=180)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.communicate()
                    return
                match = re.search(rb"track_gain = ([+\-\d.]+) dB[\s\S]*?track_peak = ([\d.]+)", log)
                if process.returncode == 0 and match:
                    self.gain = replaygain_factor(*(value.decode() for value in match.groups()))
            finally:
                self._done(process)
        except OSError:
            pass
        finally:
            self.analysis_done = True


class AdaptiveCrossfade:
    """Blend linear and equal-power fades using the overlap's correlation."""

    def __init__(self):
        self._moments = None
        self._blend = None

    def mix(self, outgoing: np.ndarray, incoming: np.ndarray, progress: np.ndarray) -> np.ndarray:
        moments = np.array([
            np.mean(outgoing * outgoing),
            np.mean(incoming * incoming),
            np.mean(outgoing * incoming),
        ])
        # Average over about 120 ms so beats and individual samples do not
        # cause abrupt gain changes between output chunks.
        if self._moments is None:
            self._moments = moments
        else:
            alpha = -math.expm1(-len(outgoing) / (0.12 * SAMPLE_RATE))
            self._moments += alpha * (moments - self._moments)
        outgoing_power, incoming_power, cross_power = self._moments
        normalization = math.sqrt(outgoing_power * incoming_power)
        correlation = cross_power / normalization if normalization > 1e-10 else 0.0
        target = 1 - float(np.clip(correlation, 0, 1))
        previous = target if self._blend is None else self._blend
        blend = np.linspace(previous, target, len(outgoing) + 1)[1:]
        self._blend = target

        weight = progress[:, None]
        linear = outgoing * (1 - weight) + incoming * weight
        angle = weight * (math.pi / 2)
        extra = outgoing * np.cos(angle) + incoming * np.sin(angle) - linear
        # Apply one gain to both channels. Limit only the extra contribution
        # where the equal-power curve would exhaust the PCM headroom.
        peak = np.max(np.abs(linear), axis=1)
        extra_peak = np.max(np.abs(extra), axis=1)
        headroom = np.maximum(0, 1 - peak) / np.maximum(extra_peak, 1e-12)
        return linear + extra * np.minimum(blend, headroom)[:, None]


class BeatAlignedCrossfade:
    """Crossfade highs while exchanging bass near the beat at the midpoint."""

    def __init__(self, frames: int, beat_frames: float, adaptive: bool):
        self._high_mixer = AdaptiveCrossfade() if adaptive else None
        self._lowpass = butter(2, 150, fs=SAMPLE_RATE, output="sos")
        self._out_state = np.zeros((len(self._lowpass), 2, 2))
        self._in_state = np.zeros_like(self._out_state)
        midpoint = round(frames / (2 * beat_frames)) * beat_frames
        self._bass_center = min(0.7, max(0.3, midpoint / frames))
        self._bass_width = min(0.26, 0.45 * beat_frames / frames)

    def mix(self, outgoing: np.ndarray, incoming: np.ndarray, progress: np.ndarray) -> np.ndarray:
        out_low, self._out_state = sosfilt(self._lowpass, outgoing, axis=0, zi=self._out_state)
        in_low, self._in_state = sosfilt(self._lowpass, incoming, axis=0, zi=self._in_state)
        out_high, in_high = outgoing - out_low, incoming - in_low
        weight = progress[:, None]
        if self._high_mixer is None:
            high = out_high * (1 - weight) + in_high * weight
        else:
            high = self._high_mixer.mix(out_high, in_high, progress)
        bass = np.clip((weight - self._bass_center) / self._bass_width + 0.5, 0, 1)
        bass = bass * bass * (3 - 2 * bass)
        return high + out_low * (1 - bass) + in_low * bass


class Equalizer:
    def __init__(self, gains: list[int]):
        sections = []
        for frequency, gain in zip(EQ_BANDS, gains):
            if not gain:
                continue
            amplitude = 10 ** (gain / 40)
            omega = 2 * math.pi * frequency / SAMPLE_RATE
            alpha = math.sin(omega) / (2 * 1.4)
            mid = -2 * math.cos(omega)
            a0 = 1 + alpha / amplitude
            sections.append([
                (1 + alpha * amplitude) / a0, mid / a0, (1 - alpha * amplitude) / a0,
                1, mid / a0, (1 - alpha / amplitude) / a0,
            ])
        self._sections = np.asarray(sections)
        self.reset()

    def reset(self):
        self._history = np.zeros((len(self._sections), 2, 2))

    def process(self, pcm: np.ndarray) -> np.ndarray:
        if len(self._sections):
            pcm, self._history = sosfilt(
                self._sections, pcm, axis=0, zi=self._history,
            )
        return pcm
