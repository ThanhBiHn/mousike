import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtGui import QColor, QImageReader, QPainter, QPixmap  # noqa: E402
from PySide6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from musicplayer.paths import resolve_paths  # noqa: E402


def kiem_offscreen() -> bool:
    app = QApplication.instance() or QApplication([])
    w = QWidget()
    bo_cuc = QVBoxLayout(w)
    nhan = QLabel("thu")
    bo_cuc.addWidget(nhan)
    w.resize(400, 300)
    w.show()
    app.processEvents()
    ok = w.isVisible() and nhan.text() == "thu"
    print(f"Widget chay voi offscreen: {'OK' if ok else 'KHONG'}")
    w.close()
    return ok


def kiem_dinh_dang_anh() -> bool:
    ho_tro = {bytes(f).decode().lower() for f in QImageReader.supportedImageFormats()}
    co_webp = "webp" in ho_tro
    print(f"Qt doc duoc webp: {'OK' if co_webp else 'KHONG'}")
    print(f"  cac dinh dang: {', '.join(sorted(ho_tro))}")
    return co_webp


def kiem_anh_bia_that() -> bool:
    paths = resolve_paths(Path("."))
    anh = sorted(paths.covers_dir.glob("*"))
    if not anh:
        print("Khong co anh bia nao trong data/covers, bo qua phep thu nay.")
        return True
    tep = anh[0]
    pm = QPixmap(str(tep))
    ok = not pm.isNull()
    print(f"Nap anh bia that {tep.name}: {'OK' if ok else 'THAT BAI'}")
    if ok:
        print(f"  kich thuoc {pm.width()}x{pm.height()}")
    return ok


def kiem_delegate_ve_dung_mau() -> bool:
    """Ve mot mau len QPixmap roi doc lai dung pixel do.

    Delegate tu ve bang QPainter khong doc duoc mau tu QSS, nen phai chung
    minh duoc rang mau lay tu Python ra dung mau tren mat giay.
    """
    mau = QColor("#1db954")
    pm = QPixmap(10, 10)
    pm.fill(QColor("#121212"))
    ho = QPainter(pm)
    ho.fillRect(0, 0, 5, 5, mau)
    ho.end()

    anh = pm.toImage()
    ve_dung = QColor(anh.pixel(2, 2)).name() == mau.name()
    nen_giu = QColor(anh.pixel(8, 8)).name() == "#121212"
    ok = ve_dung and nen_giu
    print(f"QPainter ve dung mau tu Python: {'OK' if ok else 'KHONG'}")
    return ok


if __name__ == "__main__":
    print("=== Kiem chung giao dien ===")
    ket_qua = [
        kiem_offscreen(),
        kiem_dinh_dang_anh(),
        kiem_anh_bia_that(),
        kiem_delegate_ve_dung_mau(),
    ]
    print("\n=== Ket qua ===")
    print("SAN SANG" if all(ket_qua) else "CON VAN DE, xem cac dong ben tren")
