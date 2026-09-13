import sys
from pathlib import Path

from PySide6.QtCore import QTimer, QUrl
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import QApplication

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from musicplayer.library import Library  # noqa: E402
from musicplayer.paths import resolve_paths  # noqa: E402


def main() -> int:
    paths = resolve_paths(Path("."))
    library = Library(paths)
    tracks = library.all_tracks()
    if not tracks:
        print("Thu vien trong. Chay 'add' de tai mot bai truoc.")
        return 1

    track = tracks[0]
    file_path = paths.music_dir / track.file_path
    print(f"Bai thu: {track.artist} - {track.title}")
    print(f"File   : {file_path}")
    print(f"Ton tai: {file_path.exists()}")
    if not file_path.exists():
        return 1

    app = QApplication(sys.argv)
    player = QMediaPlayer()
    audio = QAudioOutput()
    player.setAudioOutput(audio)
    audio.setVolume(0.5)

    ket_qua = {"loi": None, "thoi_luong": 0, "vi_tri_cuoi": 0}

    def bao_loi(err, chuoi):
        ket_qua["loi"] = f"{err}: {chuoi}"

    def bao_thoi_luong(ms):
        ket_qua["thoi_luong"] = ms

    def bao_vi_tri(ms):
        # Ghi lai vi tri LON NHAT tung thay, khong phai vi tri cuoi cung.
        # Ly do: player.stop() dat lai vi tri ve 0 va phat luon
        # positionChanged(0), se ghi de mat ket qua da do duoc.
        ket_qua["vi_tri_cuoi"] = max(ket_qua["vi_tri_cuoi"], ms)

    player.errorOccurred.connect(bao_loi)
    player.durationChanged.connect(bao_thoi_luong)
    player.positionChanged.connect(bao_vi_tri)

    player.setSource(QUrl.fromLocalFile(str(file_path)))
    player.play()
    print("\nDang phat 5 giay, nghe thu bang tai...")

    QTimer.singleShot(5000, app.quit)
    app.exec()
    player.stop()

    print(f"\nLoi          : {ket_qua['loi'] or 'khong co'}")
    print(f"Thoi luong   : {ket_qua['thoi_luong']} ms")
    print(f"Vi tri cuoi  : {ket_qua['vi_tri_cuoi']} ms")

    ok = (
        ket_qua["loi"] is None
        and ket_qua["thoi_luong"] > 0
        and ket_qua["vi_tri_cuoi"] > 1000
    )
    print("\n=== Ket qua ===")
    print("PHAT DUOC m4a" if ok else "KHONG PHAT DUOC, doc cac dong tren")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
