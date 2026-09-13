import pytest

from musicplayer.youtube_source import (
    DownloadFailed,
    YouTubeSource,
    build_ydl_opts,
    classify_error,
)


def test_tuy_chon_ydl_co_client_va_ffmpeg(tmp_path):
    opts = build_ydl_opts("web_safari", tmp_path / "out.%(ext)s", tmp_path / "ffmpeg")
    assert opts["extractor_args"]["youtube"]["player_client"] == ["web_safari"]
    assert str(tmp_path / "ffmpeg") == opts["ffmpeg_location"]
    assert "bestaudio" in opts["format"]


@pytest.mark.parametrize(
    "message,expected",
    [
        ("HTTP Error 429: Too Many Requests", "rate_limited"),
        ("Sign in to confirm you're not a bot", "bot_check"),
        ("Video unavailable. This video is age-restricted", "age_restricted"),
        ("Requested format is not available", "format_unavailable"),
        ("Cai gi do la lam", "unknown"),
    ],
)
def test_phan_loai_loi(message, expected):
    assert classify_error(message) == expected


def test_thu_lan_luot_cac_client(tmp_path, monkeypatch):
    goi = []

    def fake_try(self, video_id, client, music_dir, covers_dir, progress_hooks=None):
        goi.append(client)
        if client != "tv":
            raise DownloadFailed(video_id, "format_unavailable", "khong co dinh dang")
        return "xong"

    monkeypatch.setattr(YouTubeSource, "_try_download", fake_try)
    source = YouTubeSource.__new__(YouTubeSource)
    source.ffmpeg_dir = tmp_path
    ket_qua = source.download("abc", tmp_path, tmp_path, ["default", "web_safari", "tv"])
    assert ket_qua == "xong"
    assert goi == ["default", "web_safari", "tv"]


def test_bao_loi_khi_moi_client_deu_that_bai(tmp_path, monkeypatch):
    def fake_try(self, video_id, client, music_dir, covers_dir, progress_hooks=None):
        raise DownloadFailed(video_id, "bot_check", "bi chan")

    monkeypatch.setattr(YouTubeSource, "_try_download", fake_try)
    source = YouTubeSource.__new__(YouTubeSource)
    source.ffmpeg_dir = tmp_path
    with pytest.raises(DownloadFailed) as loi:
        source.download("abc", tmp_path, tmp_path, ["default", "tv"])
    assert loi.value.error_code == "bot_check"
