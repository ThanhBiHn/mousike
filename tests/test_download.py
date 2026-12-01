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
    assert "ejs:github" in opts["remote_components"]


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


def test_thu_muc_tam_tach_rieng_khong_xoa_nham_worker_khac(tmp_path, monkeypatch):
    """Hai worker chay song song: worker A xong hoac hong KHONG duoc xoa
    file dang tai do cua worker B trong .tmp/vidB."""
    import yt_dlp

    music_dir = tmp_path / "music"
    covers_dir = tmp_path / "covers"
    music_dir.mkdir()
    covers_dir.mkdir()

    # Gia lap worker B dang tai do trong .tmp/vidB
    file_worker_b = music_dir / ".tmp" / "vidB" / "vidB.m4a.part"
    file_worker_b.parent.mkdir(parents=True)
    file_worker_b.write_bytes(b"dang tai do")

    class YdlGia:
        def __init__(self, opts):
            self.outtmpl = opts["outtmpl"]

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def extract_info(self, url, download=True):
            # Ghi file vao dung thu muc tam ma _try_download chi dinh
            duong = tmp_path / "music" / ".tmp" / "vidA" / "vidA.m4a"
            duong.write_bytes(b"nhac A")
            return {"title": "Ca si - Bai A", "uploader": "Ca si", "duration": 180}

    monkeypatch.setattr(yt_dlp, "YoutubeDL", YdlGia)
    source = YouTubeSource.__new__(YouTubeSource)
    source.ffmpeg_dir = tmp_path
    source.js_runtimes = None
    source.deno_path = None

    ket_qua = source._try_download("vidA", "default", music_dir, covers_dir)

    assert ket_qua.file_path.exists()
    assert not (music_dir / ".tmp" / "vidA").exists()
    assert file_worker_b.exists()


def test_thu_muc_tam_hong_cung_khong_xoa_nham_worker_khac(tmp_path, monkeypatch):
    import yt_dlp

    music_dir = tmp_path / "music"
    covers_dir = tmp_path / "covers"
    music_dir.mkdir()
    covers_dir.mkdir()

    file_worker_b = music_dir / ".tmp" / "vidB" / "vidB.m4a.part"
    file_worker_b.parent.mkdir(parents=True)
    file_worker_b.write_bytes(b"dang tai do")

    class YdlLoi:
        def __init__(self, opts):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def extract_info(self, url, download=True):
            raise RuntimeError("mang dut giua chung")

    monkeypatch.setattr(yt_dlp, "YoutubeDL", YdlLoi)
    source = YouTubeSource.__new__(YouTubeSource)
    source.ffmpeg_dir = tmp_path
    source.js_runtimes = None
    source.deno_path = None

    with pytest.raises(DownloadFailed):
        source._try_download("vidA", "default", music_dir, covers_dir)

    assert not (music_dir / ".tmp" / "vidA").exists()
    assert file_worker_b.exists()
