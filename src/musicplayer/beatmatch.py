"""Beat analysis and transition planning for local audio."""

from dataclasses import dataclass
import math

import numpy as np
from scipy.signal import correlate, find_peaks

ANALYSIS_RATE = 12_000
ANALYSIS_SECONDS = 14
_HOP = 60
_WINDOW = 240
_TICKS_PER_SECOND = ANALYSIS_RATE / _HOP
_MAX_DRIFT_SECONDS = 0.07


@dataclass(frozen=True)
class BeatGrid:
    period: float
    first: float
    last: float


@dataclass(frozen=True)
class BeatTransition:
    frames: int
    incoming_offset: int
    beat_frames: float


def detect_beat_grid(samples: np.ndarray, start_seconds: float = 0) -> BeatGrid | None:
    """Estimate a stable beat grid from spectral onsets in a short PCM excerpt."""
    if len(samples) < 4 * ANALYSIS_RATE:
        return None

    frames = np.lib.stride_tricks.sliding_window_view(samples, _WINDOW)[::_HOP]
    spectrum = np.abs(np.fft.rfft(frames * np.hanning(_WINDOW)))
    spectrum = np.log1p(32 * spectrum)
    flux = np.maximum(0, np.diff(spectrum, axis=0, prepend=spectrum[:1]))
    # Separate low, mid and high frequency onsets so the kick is not drowned
    # out by higher frequency material.
    bands = np.vstack([flux[:, start:end].mean(axis=1) for start, end in ((1, 5), (5, 30), (30, 110))])
    scales = np.maximum(np.quantile(bands, 0.95, axis=1), 0.08)
    onset = np.clip(bands / scales[:, None], 0, 4).T @ np.array([0.5, 0.3, 0.2])

    peaks, properties = find_peaks(onset, prominence=max(0.12, np.quantile(onset, 0.90) * 0.4),
                                   distance=round(0.08 * _TICKS_PER_SECOND))
    if len(peaks) < 5:
        return None

    centered = onset - np.mean(onset)
    ac = correlate(centered, centered, method="fft")[len(onset) - 1:]
    minimum = round(60 / 200 * _TICKS_PER_SECOND)
    maximum = round(60 / 65 * _TICKS_PER_SECOND)
    lags = find_peaks(ac[:maximum + 2])[0]
    lags = lags[(lags >= minimum) & (lags <= maximum)]
    if not len(lags) or ac[0] <= 0:
        return None

    strength = ac[lags].max()
    if strength < 0.22 * ac[0]:
        return None
    lag = int(lags[ac[lags] >= 0.88 * strength][0])
    # A small sub-frame correction keeps phase stable across the analysis window.
    left, middle, right = ac[lag - 1:lag + 2]
    period = lag + 0.5 * (left - right) / min(-1e-12, left - 2 * middle + right)
    weights = properties["prominences"]
    angles = peaks * (2 * np.pi / period)
    phase_vector = np.sum(weights * np.exp(1j * angles))
    if abs(phase_vector) < 0.28 * weights.sum():
        return None
    phase = float(np.angle(phase_vector) * period / (2 * np.pi))
    beat_numbers = np.rint((peaks - phase) / period)
    residuals = peaks - (phase + beat_numbers * period)
    inliers = np.abs(residuals) <= min(0.13 * period, 0.06 * _TICKS_PER_SECOND)
    aligned_peaks = peaks[inliers]
    beat_numbers = beat_numbers[inliers]
    if len(np.unique(beat_numbers)) < 5:
        return None
    if len(aligned_peaks) < 0.65 * (beat_numbers[-1] - beat_numbers[0] + 1):
        return None

    fitted_period, intercept = np.polyfit(beat_numbers, aligned_peaks, 1, w=np.sqrt(weights[inliers]))
    if abs(fitted_period - period) > 0.05 * period:
        return None

    # Flux peaks are timed near the middle of the analysis window.
    origin = start_seconds + _WINDOW / (2 * ANALYSIS_RATE)
    return BeatGrid(
        period=float(fitted_period / _TICKS_PER_SECOND),
        first=float(origin + (intercept + beat_numbers[0] * fitted_period) / _TICKS_PER_SECOND),
        last=float(origin + (intercept + beat_numbers[-1] * fitted_period) / _TICKS_PER_SECOND),
    )


def plan_beat_transition(
    outgoing: BeatGrid,
    incoming: BeatGrid,
    outgoing_end: float,
    maximum_frames: int,
    sample_rate: int,
) -> BeatTransition | None:
    """Find an audible, beat-aligned entry within the requested fade window."""
    window = maximum_frames / sample_rate
    earliest = outgoing_end - window
    beat = math.ceil((earliest - outgoing.first) / outgoing.period - 1e-7)
    launch = outgoing.first + beat * outgoing.period
    duration = outgoing_end - launch
    if duration < 1.75 * outgoing.period or not outgoing.first <= launch <= outgoing.last:
        return None
    if outgoing_end - outgoing.last > 1.5 * outgoing.period:
        return None
    if not -0.015 <= incoming.first <= incoming.period:
        return None
    if incoming.last - incoming.first + incoming.period < duration:
        return None
    beats = duration / outgoing.period
    if abs(outgoing.period - incoming.period) * beats > _MAX_DRIFT_SECONDS:
        return None

    return BeatTransition(
        frames=min(maximum_frames, round(duration * sample_rate)),
        incoming_offset=max(0, round(incoming.first * sample_rate)),
        beat_frames=outgoing.period * sample_rate,
    )
