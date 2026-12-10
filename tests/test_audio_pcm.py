import subprocess
import wave

import numpy as np
import pytest
from PySide6.QtMultimedia import QtAudio

from musicplayer.audio_pcm import (
    EQ_BANDS,
    SAMPLE_RATE,
    AdaptiveCrossfade,
    BeatAlignedCrossfade,
    DecodedTrack,
    Equalizer,
    executable,
    replaygain_factor,
)
from musicplayer.player import Player


def _wave(path, amplitude, seconds=2):
    with wave.open(str(path), "wb") as output:
        output.setparams((2, 2, SAMPLE_RATE, 0, "NONE", ""))
        pcm = np.full((SAMPLE_RATE * seconds, 2), amplitude, dtype="<i2")
        output.writeframes(pcm.tobytes())
    return path


class _MemoryOutput:
    def __init__(self):
        self.data = bytearray()
        self.resets = 0
        self.stops = 0

    def write(self, data):
        self.data.extend(data)
        return len(data)

    def bytesFree(self):
        return 15_360

    def error(self):
        return QtAudio.Error.NoError

    def state(self):
        return QtAudio.State.IdleState

    def reset(self):
        self.resets += 1

    def stop(self):
        self.stops += 1

    def deleteLater(self):
        pass


@pytest.mark.parametrize(("fade", "skip"), [(0, False), (1, False), (1, True)])
def test_continuous_pcm_transition(qtbot, tmp_path, monkeypatch, fade, skip):
    if not executable("ffmpeg"):
        pytest.skip("FFmpeg is required")
    first = _wave(tmp_path / "first.wav", 2000)
    second = _wave(tmp_path / "second.wav", 6000)
    player = Player()
    device = _MemoryOutput()
    opens = []

    def open_output():
        opens.append(True)
        player._sink = player._output = device
        return True

    monkeypatch.setattr(player, "_open_output", open_output)
    player.configure_audio({"audio_crossfade_sec": fade})
    player.set_volume(100)
    next_path = second
    player.set_next_source(lambda: next_path)
    ended = []

    def finished():
        nonlocal next_path
        ended.append(True)
        if next_path is not None:
            player.play(next_path)
            next_path = None

    player.track_finished.connect(finished)

    try:
        player.play(first)
        player._timer.stop()
        player._preload_next()
        qtbot.waitUntil(
            lambda: all(track.total_frames is not None for track in (player._current, player._next)),
            timeout=5000,
        )
        fade_start = SAMPLE_RATE
        if skip:
            for _ in range(5):
                player._pump()
            fade_start = player._current.position
            player.play(second)
            next_path = None

        for _ in range(150):
            player._pump()
            if player.state == "stopped":
                break

        samples = np.frombuffer(device.data, dtype="<i2").reshape(-1, 2)
        assert len(opens) == 1
        assert device.resets == 0
        assert device.stops == 1
        assert len(ended) == (1 if skip else 2)
        assert len(samples) == (fade_start + 2 * SAMPLE_RATE if skip else (4 - fade) * SAMPLE_RATE)
        if fade:
            assert samples[fade_start, 0] in (2000, 2001)
            assert samples[fade_start + SAMPLE_RATE // 2, 0] == pytest.approx(4000, abs=1)
        else:
            assert samples[2 * SAMPLE_RATE - 1, 0] == 2000
            assert samples[2 * SAMPLE_RATE, 0] == 6000
        assert samples[-1, 0] == 6000
    finally:
        player.stop()


def test_eq_boosts_selected_band_across_chunks():
    frequency = 1000
    gains = [0] * len(EQ_BANDS)
    gains[EQ_BANDS.index(frequency)] = 6
    eq = Equalizer(gains)
    time = np.arange(SAMPLE_RATE // 4) / SAMPLE_RATE
    tone = np.sin(2 * np.pi * frequency * time)
    pcm = np.column_stack([tone, tone])
    eq.process(pcm[:6000])
    output = eq.process(pcm[6000:])
    assert np.max(output) == pytest.approx(10 ** (6 / 20), rel=0.01)


def test_replaygain_respects_peak_and_analyzes_untagged_file(qtbot, tmp_path):
    assert replaygain_factor("+6 dB", "0.9") == pytest.approx(1 / 0.9)
    ffmpeg = executable("ffmpeg")
    if not ffmpeg:
        pytest.skip("FFmpeg is required")
    path = tmp_path / "tone.wav"
    tone = 2000 * np.sin(2 * np.pi * 1000 * np.arange(SAMPLE_RATE) / SAMPLE_RATE)
    with wave.open(str(path), "wb") as output:
        output.setparams((2, 2, SAMPLE_RATE, 0, "NONE", ""))
        output.writeframes(np.column_stack([tone, tone]).astype("<i2").tobytes())
    track = DecodedTrack(path, 0, 1, ffmpeg, executable("ffprobe"))
    try:
        qtbot.waitUntil(lambda: track.metadata_ready, timeout=5000)
        assert track.gain is None
        track.analyze_gain()
        qtbot.waitUntil(lambda: track.analysis_done, timeout=5000)
        assert track.gain is not None and track.gain > 1
    finally:
        track.cancel()


def test_aac_decoder_excludes_container_tail_padding(qtbot, tmp_path):
    ffmpeg, ffprobe = executable("ffmpeg"), executable("ffprobe")
    if not ffmpeg or not ffprobe:
        pytest.skip("FFmpeg and ffprobe are required")
    path = tmp_path / "tone.m4a"
    subprocess.run([
        ffmpeg, "-v", "error", "-f", "lavfi", "-i", "sine=sample_rate=48000:duration=1.3",
        "-c:a", "aac", str(path),
    ], check=True)
    track = DecodedTrack(path, 0, 1, ffmpeg, ffprobe)
    try:
        qtbot.waitUntil(lambda: track.total_frames is not None, timeout=5000)
        assert track.duration_ms == 1300
        assert track.total_frames == 62_400
    finally:
        track.cancel()


def test_adaptive_crossfade_keeps_midpoint_power_for_uncorrelated_tones():
    time = np.arange(960) / SAMPLE_RATE
    outgoing = np.repeat((0.2 * np.sin(2 * np.pi * 500 * time))[:, None], 2, axis=1)
    incoming = np.repeat((0.2 * np.sin(2 * np.pi * 800 * time))[:, None], 2, axis=1)
    mixed = AdaptiveCrossfade().mix(outgoing, incoming, np.full(len(time), 0.5))
    assert np.mean(mixed**2) == pytest.approx(np.mean(outgoing**2), rel=0.01)
    assert np.mean(mixed**2) > np.mean(((outgoing + incoming) / 2)**2)


def test_adaptive_crossfade_respects_endpoints_and_full_scale():
    outgoing = np.tile([[1.0, -1.0], [1.0, -1.0]], (480, 1))
    incoming = np.tile([[1.0, 1.0], [-1.0, 1.0]], (480, 1))
    mixed = AdaptiveCrossfade().mix(outgoing, incoming, np.linspace(0, 1, len(outgoing)))
    assert mixed[0] == pytest.approx(outgoing[0])
    assert mixed[-1] == pytest.approx(incoming[-1])
    assert np.max(np.abs(mixed)) <= 1.0 + 1e-12



def _rhythmic_wave(path, seconds, phase, period, channel):
    pcm = np.zeros((round(seconds * SAMPLE_RATE), 2), dtype="<i2")
    time = np.arange(SAMPLE_RATE // 25) / SAMPLE_RATE
    click = (12000 * np.sin(2 * np.pi * 420 * time) * np.exp(-95 * time)).astype("<i2")
    for onset in np.arange(phase, seconds - 0.04, period):
        sample = round(onset * SAMPLE_RATE)
        pcm[sample:sample + len(click), channel] = click
    with wave.open(str(path), "wb") as output:
        output.setparams((2, 2, SAMPLE_RATE, 0, "NONE", ""))
        output.writeframes(pcm.tobytes())
    return path


@pytest.mark.parametrize(("incoming_period", "should_match"), [(0.5, True), (0.58, False)])
def test_beat_crossfade_aligns_offset_clicks_or_falls_back(
    qtbot, tmp_path, monkeypatch, incoming_period, should_match,
):
    if not executable("ffmpeg") or not executable("ffprobe"):
        pytest.skip("FFmpeg and ffprobe are required")
    first = _rhythmic_wave(tmp_path / "first.wav", 9, 0.17, 0.5, 0)
    second = _rhythmic_wave(tmp_path / "second.wav", 9, 0.38, incoming_period, 1)
    player = Player()
    device = _MemoryOutput()

    def open_output():
        player._sink = player._output = device
        return True

    monkeypatch.setattr(player, "_open_output", open_output)
    player.configure_audio({"audio_crossfade_sec": 3, "audio_beatmatch_crossfade": True})
    player.set_volume(100)
    next_path = second
    player.set_next_source(lambda: next_path)

    def finished():
        nonlocal next_path
        if next_path is not None:
            player.play(next_path)
            next_path = None

    player.track_finished.connect(finished)

    try:
        player.play(first)
        player._timer.stop()
        player._preload_next()
        current, upcoming = player._current, player._next
        qtbot.waitUntil(
            lambda: current.total_frames is not None and upcoming.total_frames is not None,
            timeout=5000,
        )
        player._pump()  # Starts analysis without waiting for subprocesses on the Qt thread.
        qtbot.waitUntil(
            lambda: current.beat_grids.get("tail") is not None and upcoming.beat_grids.get("head") is not None,
            timeout=5000,
        )

        beat_aligned = False
        for _ in range(250):
            player._pump()
            beat_aligned |= isinstance(player._fade_mixer, BeatAlignedCrossfade)
            if player.state == "stopped":
                break

        assert player.state == "stopped"
        assert beat_aligned == should_match
        assert device.resets == 0 and device.stops == 1
        samples = np.frombuffer(device.data, dtype="<i2").reshape(-1, 2)
        if should_match:
            # Before alignment, the kicks are 210 ms apart. After alignment,
            # both peak around the same sample midway through the transition.
            anchor = round(7.67 * SAMPLE_RATE)
            nearby = np.abs(samples[anchor - 2000:anchor + 2000])
            left, right = np.argmax(nearby, axis=0)
            assert nearby[left, 0] > 1000 and nearby[right, 1] > 1000
            assert abs(left - right) < 0.020 * SAMPLE_RATE
        else:
            assert len(samples) == 15 * SAMPLE_RATE
            # The ordinary fade still introduces the untouched 380 ms head.
            assert not np.any(samples[:round(6.35 * SAMPLE_RATE), 1])
    finally:
        player.stop()
