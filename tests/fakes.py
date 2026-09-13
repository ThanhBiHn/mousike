"""Ban gia dung chung cho nhieu test.

De rieng mot file thay vi de trong test_playback.py, vi test nay import
test kia la mot mui code xau: thu tu thu gom cua pytest se quyet dinh test
nao chay duoc, va xoa mot test co the lam gay test khac.
"""


def _thanh_ham_goi_duoc(dich):
    """Qt cho phep noi tin hieu sang tin hieu, khong chi sang ham.

    Khi dich la mot Signal cua Qt thi no khong goi truc tiep duoc, phai goi
    .emit cua no. Khong xu ly cho nay thi ban gia se nem TypeError trong khi
    Qt that chay binh thuong - tuc la ban gia noi doi ve code that.
    """
    return getattr(dich, "emit", dich)


class TinHieuGia:
    """Bat chuoc Signal cua Qt: co connect va emit, khong can Qt that."""

    def __init__(self):
        self._ham = []

    def connect(self, ham):
        self._ham.append(_thanh_ham_goi_duoc(ham))

    def emit(self):
        for ham in self._ham:
            ham()


class TinHieuMotThamSo:
    """Giong TinHieuGia nhung emit co mot tham so."""

    def __init__(self):
        self._ham = []

    def connect(self, ham):
        self._ham.append(_thanh_ham_goi_duoc(ham))

    def emit(self, gia_tri):
        for ham in self._ham:
            ham(gia_tri)


class PlayerGia:
    """Cung giao dien voi Player that, nhung khong phat gi ca.

    Co du bon tin hieu dung nhu Player that, nho vay Playback khong phai
    biet minh dang noi chuyen voi ban gia hay ban that.
    """

    def __init__(self):
        self.da_phat = []
        self.state = "stopped"
        self.position_ms = 0
        self.duration_ms = 200000
        self.volume = 70
        self.track_finished = TinHieuGia()
        self.position_changed = TinHieuMotThamSo()
        self.duration_changed = TinHieuMotThamSo()
        self.state_changed = TinHieuMotThamSo()

    def play(self, file_path):
        self.da_phat.append(file_path)
        self.state = "playing"
        self.position_ms = 0

    def pause(self):
        self.state = "paused"

    def resume(self):
        self.state = "playing"

    def stop(self):
        self.state = "stopped"

    def seek(self, ms):
        self.position_ms = ms

    def set_volume(self, level):
        self.volume = max(0, min(100, level))

    def gia_lap_het_bai(self):
        self.track_finished.emit()
