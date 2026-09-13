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
    assert paths.data_dir == fake_appdata / "Mousike"


def test_di_tru_thu_muc_cu_sang_ten_moi(tmp_path, monkeypatch):
    """Ai dang chay che do cai dat se mo app len thay thu vien TRONG neu
    khong co buoc nay - du lieu van con, chi la app khong nhin vao do nua."""
    appdata = tmp_path / "AppData"
    cu = appdata / "MusicPlayer"
    (cu / "logs").mkdir(parents=True)
    (cu / "db.sqlite3").write_bytes(b"du lieu cu")
    monkeypatch.setenv("APPDATA", str(appdata))

    paths = resolve_paths(tmp_path / "khong_co_data")

    assert paths.data_dir == appdata / "Mousike"
    assert (appdata / "Mousike" / "db.sqlite3").read_bytes() == b"du lieu cu"
    assert not cu.exists()


def test_da_co_thu_muc_moi_thi_khong_dong_vao_cai_cu(tmp_path, monkeypatch):
    """Di tru chi chay mot lan. Co ca hai thi ban moi thang, ban cu de nguyen."""
    appdata = tmp_path / "AppData"
    (appdata / "MusicPlayer").mkdir(parents=True)
    (appdata / "MusicPlayer" / "db.sqlite3").write_bytes(b"cu")
    (appdata / "Mousike").mkdir(parents=True)
    (appdata / "Mousike" / "db.sqlite3").write_bytes(b"moi")
    monkeypatch.setenv("APPDATA", str(appdata))

    paths = resolve_paths(tmp_path / "khong_co_data")

    assert (paths.data_dir / "db.sqlite3").read_bytes() == b"moi"
    assert (appdata / "MusicPlayer" / "db.sqlite3").read_bytes() == b"cu"


def test_khong_co_thu_muc_cu_thi_khong_sao(tmp_path, monkeypatch):
    appdata = tmp_path / "AppData"
    monkeypatch.setenv("APPDATA", str(appdata))
    paths = resolve_paths(tmp_path / "khong_co_data")
    assert paths.data_dir == appdata / "Mousike"
    assert paths.data_dir.exists()


def test_che_do_portable_khong_dong_toi_appdata(tmp_path, monkeypatch):
    """Di tru chi danh cho che do cai dat. Ban portable khong duoc doi ten
    thu muc nao trong %APPDATA% ca."""
    appdata = tmp_path / "AppData"
    cu = appdata / "MusicPlayer"
    cu.mkdir(parents=True)
    monkeypatch.setenv("APPDATA", str(appdata))

    (tmp_path / "data").mkdir()
    resolve_paths(tmp_path)

    assert cu.exists()
    assert not (appdata / "Mousike").exists()


def test_tao_thu_muc_con_khi_thieu(tmp_path):
    (tmp_path / "data").mkdir()
    paths = resolve_paths(tmp_path)
    assert paths.covers_dir.exists()
    assert paths.music_dir.exists()


def test_chuoi_rong_thi_giu_nguyen(tmp_path):
    from musicplayer.paths import ap_dung_music_dir

    (tmp_path / "data").mkdir()
    goc = resolve_paths(tmp_path)
    assert ap_dung_music_dir(goc, "") == goc


def test_duong_dan_that_thi_doi_music_dir(tmp_path):
    from musicplayer.paths import ap_dung_music_dir

    (tmp_path / "data").mkdir()
    moi = tmp_path / "nhac-cho-khac"
    moi.mkdir()
    goc = resolve_paths(tmp_path)
    ra = ap_dung_music_dir(goc, str(moi))
    assert ra.music_dir == moi
    assert ra.data_dir == goc.data_dir


def test_duong_dan_khong_ton_tai_thi_van_dung(tmp_path):
    """Nguoi dung chon thu muc roi xoa no ben ngoai app. Tao lai chu khong im
    lang quay ve mac dinh - quay ve mac dinh thi thu vien trong nhu mat."""
    from musicplayer.paths import ap_dung_music_dir

    (tmp_path / "data").mkdir()
    moi = tmp_path / "chua-co"
    ra = ap_dung_music_dir(resolve_paths(tmp_path), str(moi))
    assert ra.music_dir == moi
    assert moi.exists()


def test_duong_dan_rac_thi_giu_nguyen(tmp_path):
    """Mot dong config hong khong bao gio duoc lam app khong mo duoc."""
    from musicplayer.paths import ap_dung_music_dir

    (tmp_path / "data").mkdir()
    goc = resolve_paths(tmp_path)
    assert ap_dung_music_dir(goc, "\x00khong-hop-le") == goc


def test_music_dir_co_trong_defaults():
    from musicplayer.config import DEFAULTS

    assert DEFAULTS["music_dir"] == ""
