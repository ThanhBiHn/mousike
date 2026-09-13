from musicplayer import keyboard


def test_khong_co_phim_thi_tra_none(monkeypatch):
    monkeypatch.setattr(keyboard, "_kbhit", lambda: False)
    assert keyboard.doc_phim() is None


def test_co_phim_thi_tra_ky_tu_thuong(monkeypatch):
    monkeypatch.setattr(keyboard, "_kbhit", lambda: True)
    monkeypatch.setattr(keyboard, "_getwch", lambda: "N")
    assert keyboard.doc_phim() == "n"


def test_phim_dac_biet_bi_bo_qua(monkeypatch):
    """Phim mui ten gui hai byte, byte dau la 0x00 hoac 0xe0."""
    lan_luot = iter(["\x00", "H"])
    monkeypatch.setattr(keyboard, "_kbhit", lambda: True)
    monkeypatch.setattr(keyboard, "_getwch", lambda: next(lan_luot))
    assert keyboard.doc_phim() is None


def test_phim_dac_biet_e0_cung_bi_bo_qua(monkeypatch):
    lan_luot = iter(["\xe0", "K"])
    monkeypatch.setattr(keyboard, "_kbhit", lambda: True)
    monkeypatch.setattr(keyboard, "_getwch", lambda: next(lan_luot))
    assert keyboard.doc_phim() is None


def test_nuot_het_ca_hai_byte_cua_phim_dac_biet(monkeypatch):
    """Neu chi doc byte dau thi byte sau se bi hieu nham thanh phim khac."""
    da_doc = []

    def gia_lap_doc():
        ky_tu = ["\x00", "H"][len(da_doc)]
        da_doc.append(ky_tu)
        return ky_tu

    monkeypatch.setattr(keyboard, "_kbhit", lambda: True)
    monkeypatch.setattr(keyboard, "_getwch", gia_lap_doc)
    keyboard.doc_phim()
    assert da_doc == ["\x00", "H"]


def test_phim_cach_giu_nguyen(monkeypatch):
    monkeypatch.setattr(keyboard, "_kbhit", lambda: True)
    monkeypatch.setattr(keyboard, "_getwch", lambda: " ")
    assert keyboard.doc_phim() == " "


def test_khong_co_msvcrt_thi_tra_none(monkeypatch):
    monkeypatch.setattr(keyboard, "CO_TREN_WINDOWS", False)
    assert keyboard.doc_phim() is None
