"""Sinh build/mousike.ico cho PyInstaller.

Chay o tien trinh rieng vi ve icon can QApplication, ma file .spec cua
PyInstaller duoc exec truoc khi bat ky Qt nao khoi dong.
"""

import sys
from pathlib import Path

GOC = Path(__file__).parent.parent
sys.path.insert(0, str(GOC / "src"))

from PySide6.QtWidgets import QApplication  # noqa: E402

from musicplayer.ui.logo import luu_ico  # noqa: E402

app = QApplication([])
ra = luu_ico(GOC / "build" / "mousike.ico")
print("da sinh:", ra, f"({ra.stat().st_size} byte)")
