from pathlib import Path

from musicplayer.paths import resolve_paths


def test_portable_khi_co_thu_muc_data(tmp_path):
    (tmp_path / "data").mkdir()
    paths = resolve_paths(tmp_path)
    assert paths.data_dir == tmp_path / "data"
    assert paths.music_dir == tmp_path / "music"
    assert paths.db_path == tmp_path / "data" / "db.sqlite3"


def test_khong_portable_thi_dung_appdata(tmp_path, monkeypatch):
    fake_appdata = tmp_path / "AppData"
    monkeypatch.setenv("APPDATA", str(fake_appdata))
    paths = resolve_paths(tmp_path / "khong_co_data")
    assert paths.data_dir == fake_appdata / "MusicPlayer"


def test_tao_thu_muc_con_khi_thieu(tmp_path):
    (tmp_path / "data").mkdir()
    paths = resolve_paths(tmp_path)
    assert paths.covers_dir.exists()
    assert paths.music_dir.exists()
