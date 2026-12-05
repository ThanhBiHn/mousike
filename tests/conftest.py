import subprocess
from pathlib import Path

import pytest

from musicplayer.ui.theme import ap_dung_theme

FFMPEG = Path(__file__).parent.parent / "ffmpeg" / "ffmpeg.exe"
FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(autouse=True)
def _khoi_phuc_theme_sau_moi_test():
    """Giu bang mau mac dinh dark_coral sau moi test co doi Light/Dark."""
    yield
    ap_dung_theme("dark_coral")


@pytest.fixture(scope="session")
def file_m4a_ngan() -> Path:
    """Mot file m4a hai giay im lang, sinh mot lan roi dung lai.

    Test tu sinh file mau bang ffmpeg co san trong du an, khong lay tu thu
    vien nhac cua nguoi dung. Ba ly do: test khong phu thuoc vao viec ho da
    tai bai nao, chay nhanh vi chi hai giay, va khong dua nhac co ban quyen
    vao repo.
    """
    FIXTURES.mkdir(exist_ok=True)
    duong_dan = FIXTURES / "im_lang_2s.m4a"
    if duong_dan.exists():
        return duong_dan
    if not FFMPEG.exists():
        pytest.skip(f"Khong tim thay ffmpeg tai {FFMPEG}")

    ket_qua = subprocess.run(
        [
            str(FFMPEG), "-y",
            "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
            "-t", "2", "-c:a", "aac", "-b:a", "64k",
            str(duong_dan),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if ket_qua.returncode != 0 or not duong_dan.exists():
        pytest.skip(f"ffmpeg khong sinh duoc file mau: {ket_qua.stderr[-500:]}")
    return duong_dan
