from pathlib import Path

from musicplayer.chuyen_thu_muc import chuyen, kiem_truoc


def dung_thu_vien(goc: Path, so_bai: int = 3) -> Path:
    goc.mkdir(parents=True, exist_ok=True)
    for i in range(so_bai):
        thu_muc = goc / f"Nghe si {i}"
        thu_muc.mkdir()
        (thu_muc / f"bai {i}.m4a").write_bytes(b"x" * (100 + i))
    return goc


def test_dich_trung_nguon_thi_tu_choi(tmp_path):
    nguon = dung_thu_vien(tmp_path / "nhac")
    assert kiem_truoc(nguon, nguon) != ""


def test_dich_nam_trong_nguon_thi_tu_choi(tmp_path):
    """Chuyen thu muc vao chinh no la chep vo han."""
    nguon = dung_thu_vien(tmp_path / "nhac")
    assert kiem_truoc(nguon, nguon / "ben trong") != ""


def test_dich_da_co_file_thi_tu_choi(tmp_path):
    """Tron hai thu vien vao nhau thi khong go ra duoc."""
    nguon = dung_thu_vien(tmp_path / "nhac")
    dich = tmp_path / "cho moi"
    dich.mkdir()
    (dich / "da co san.m4a").write_bytes(b"y")
    assert kiem_truoc(nguon, dich) != ""


def test_dich_rong_thi_cho_di_tiep(tmp_path):
    nguon = dung_thu_vien(tmp_path / "nhac")
    dich = tmp_path / "cho moi"
    dich.mkdir()
    assert kiem_truoc(nguon, dich) == ""


def test_dich_chua_ton_tai_thi_cho_di_tiep(tmp_path):
    nguon = dung_thu_vien(tmp_path / "nhac")
    assert kiem_truoc(nguon, tmp_path / "chua co") == ""


def test_nguon_khong_ton_tai_thi_tu_choi(tmp_path):
    assert kiem_truoc(tmp_path / "khong co", tmp_path / "dich") != ""


def test_khong_du_dung_luong_thi_tu_choi_truoc_khi_chep(tmp_path, monkeypatch):
    import musicplayer.chuyen_thu_muc as ctm

    nguon = dung_thu_vien(tmp_path / "nhac")
    dich = tmp_path / "cho moi"

    class ODiaDay:
        total = 1000
        used = 999
        free = 1

    monkeypatch.setattr(ctm.shutil, "disk_usage", lambda _p: ODiaDay())
    assert "dung lượng" in kiem_truoc(nguon, dich).lower()
    assert not dich.exists()


def test_chuyen_xong_thi_dich_du_file_va_nguon_bien_mat(tmp_path):
    nguon = dung_thu_vien(tmp_path / "nhac", so_bai=3)
    dich = tmp_path / "cho moi"

    ra = chuyen(nguon, dich)

    assert ra.ok is True
    assert ra.so_file == 3
    assert ra.tong_byte == 100 + 101 + 102
    assert not nguon.exists()
    assert (dich / "Nghe si 1" / "bai 1.m4a").read_bytes() == b"x" * 101


def test_chuyen_bao_tien_trinh(tmp_path):
    nguon = dung_thu_vien(tmp_path / "nhac", so_bai=4)
    moc = []
    chuyen(nguon, tmp_path / "cho moi", bao_tien_trinh=lambda a, b: moc.append((a, b)))
    assert moc[-1] == (4, 4)
    assert [a for a, _ in moc] == [1, 2, 3, 4]


def test_hong_giua_chung_thi_nguon_con_nguyen_va_dich_sach(tmp_path, monkeypatch):
    """Day la luc duy nhat co the mat nhac. Nguon phai con nguyen ven."""
    import musicplayer.chuyen_thu_muc as ctm

    nguon = dung_thu_vien(tmp_path / "nhac", so_bai=3)
    dich = tmp_path / "cho moi"

    that = ctm.shutil.copy2
    dem = {"n": 0}

    def chep_hong(a, b):
        dem["n"] += 1
        if dem["n"] == 2:
            raise OSError("o dia rut ra giua chung")
        return that(a, b)

    monkeypatch.setattr(ctm.shutil, "copy2", chep_hong)

    ra = chuyen(nguon, dich)

    assert ra.ok is False
    assert ra.ly_do != ""
    assert nguon.exists()
    assert len(list(nguon.rglob("*.m4a"))) == 3
    assert not dich.exists()
    assert list(tmp_path.glob("*.dangchuyen")) == []


def test_so_file_lech_thi_khong_xoa_nguon(tmp_path, monkeypatch):
    """Chep khong nem loi nhung thieu file - phai bat duoc bang phep dem."""
    import musicplayer.chuyen_thu_muc as ctm

    nguon = dung_thu_vien(tmp_path / "nhac", so_bai=3)
    dich = tmp_path / "cho moi"

    that = ctm.shutil.copy2
    dem = {"n": 0}

    def chep_thieu(a, b):
        dem["n"] += 1
        if dem["n"] == 2:
            return b  # lam nhu da chep ma khong chep gi
        return that(a, b)

    monkeypatch.setattr(ctm.shutil, "copy2", chep_thieu)

    ra = chuyen(nguon, dich)

    assert ra.ok is False
    assert nguon.exists()
    assert len(list(nguon.rglob("*.m4a"))) == 3
    assert not dich.exists()


def test_thu_muc_rong_cung_chuyen_duoc(tmp_path):
    nguon = tmp_path / "nhac"
    nguon.mkdir()
    ra = chuyen(nguon, tmp_path / "cho moi")
    assert ra.ok is True
    assert ra.so_file == 0
    assert (tmp_path / "cho moi").exists()


def test_giu_nguyen_cay_thu_muc_con(tmp_path):
    nguon = tmp_path / "nhac"
    (nguon / "A" / "B sau").mkdir(parents=True)
    (nguon / "A" / "B sau" / "bai.m4a").write_bytes(b"z" * 10)
    ra = chuyen(nguon, tmp_path / "cho moi")
    assert ra.ok is True
    assert (tmp_path / "cho moi" / "A" / "B sau" / "bai.m4a").exists()


def test_chuyen_tu_choi_thi_khong_de_lai_thu_muc_tam(tmp_path):
    nguon = dung_thu_vien(tmp_path / "nhac")
    ra = chuyen(nguon, nguon)
    assert ra.ok is False
    assert list(tmp_path.glob("*.dangchuyen")) == []


def test_doi_ten_hong_thi_van_khong_xoa_nguon(tmp_path, monkeypatch):
    """Dong nguy hiem nhat ca du an: xoa nguon PHAI nam sau khi doi ten xong.

    Dao thu tu hai dong do la nhac bien mat ma khong co ban nao thay the.
    """
    nguon = dung_thu_vien(tmp_path / "nhac", so_bai=2)
    dich = tmp_path / "cho moi"

    def doi_ten_hong(self, _dich):
        raise OSError("o dia chi doc")

    monkeypatch.setattr(Path, "rename", doi_ten_hong)

    ra = chuyen(nguon, dich)

    assert ra.ok is False
    assert nguon.exists()
    assert len(list(nguon.rglob("*.m4a"))) == 2


def test_chuyen_vao_thu_muc_dich_rong_da_ton_tai(tmp_path):
    """Nguoi dung thuong tao san mot thu muc trong roi moi chon trong QFileDialog.
    Tren Windows Path.rename nem FileExistsError neu khong don thu muc rong truoc."""
    nguon = dung_thu_vien(tmp_path / "nhac", so_bai=2)
    dich = tmp_path / "cho moi"
    dich.mkdir()

    ra = chuyen(nguon, dich)

    assert ra.ok is True
    assert ra.so_file == 2
    assert not nguon.exists()
    assert (dich / "Nghe si 0" / "bai 0.m4a").exists()
