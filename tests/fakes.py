"""Ban gia dung chung cho nhieu test.

De rieng mot file thay vi de trong test_playback.py, vi test nay import
test kia la mot mui code xau: thu tu thu gom cua pytest se quyet dinh test
nao chay duoc, va xoa mot test co the lam gay test khac.
"""


class TinHieuGia:
    """Bat chuoc Signal cua Qt: co connect va emit, khong can Qt that."""

    def __init__(self):
        self._ham = []

    def connect(self, ham):
        self._ham.append(ham)

    def emit(self):
        for ham in self._ham:
            ham()


class PlayerGia:
    """Cung giao dien voi Player that, nhung khong phat gi ca.

    Co track_finished dung nhu Player that, nho vay Playback khong phai
    biet minh dang noi chuyen voi ban gia hay ban that.
    """

    def __init__(self):
        self.da_phat = []
        self.state = "stopped"
        self.position_ms = 0
        self.duration_ms = 200000
        self.volume = 70
        self.track_finished = TinHieuGia()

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
