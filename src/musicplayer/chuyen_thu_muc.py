"""Chep - kiem - xoa mot thu muc.

Day la phan duy nhat trong ca du an co the lam mat nhac cua nguoi dung, nen
no tach han ra khoi Qt de test duoc kin.

Khong dung shutil.move: move giua hai o dia la chep roi xoa, va no xoa tung
file NGAY sau khi chep file do. Dut giua chung thi thu vien nam rai hai noi
va khong biet cai nao du. O day chep het, dem lai, khop moi xoa.
"""

import logging
import shutil
from dataclasses import dataclass
from pathlib import Path

log = logging.getLogger("musicplayer.chuyen")

DUOI_TAM = ".dangchuyen"


@dataclass
class KetQuaChuyen:
    ok: bool
    so_file: int = 0
    tong_byte: int = 0
    ly_do: str = ""


def _dem(thu_muc: Path) -> tuple[int, int]:
    so, tong = 0, 0
    for tep in thu_muc.rglob("*"):
        if tep.is_file():
            so += 1
            tong += tep.stat().st_size
    return so, tong


def kiem_truoc(nguon: Path, dich: Path) -> str:
    """Tra ly do tu choi, hoac chuoi rong neu di tiep duoc.

    Kiem het o day, TRUOC khi dong vao file nao. Phat hien van de giua chung
    thi da co file nam hai noi roi.
    """
    nguon, dich = Path(nguon), Path(dich)
    if not nguon.is_dir():
        return f"Thư mục nguồn không tồn tại: {nguon}"

    try:
        nguon_that = nguon.resolve()
        dich_that = dich.resolve()
    except OSError:
        return "Đường dẫn không hợp lệ."
    if nguon_that == dich_that:
        return "Thư mục mới trùng với thư mục hiện tại."
    if nguon_that in dich_that.parents:
        return "Không thể chuyển một thư mục vào bên trong chính nó."

    if dich.exists() and any(dich.iterdir()):
        return f"Thư mục đích đã có sẵn nội dung: {dich}"

    _, tong = _dem(nguon)
    o_dia = dich if dich.exists() else dich.parent
    while not o_dia.exists() and o_dia.parent != o_dia:
        o_dia = o_dia.parent
    try:
        con_trong = shutil.disk_usage(o_dia).free
    except OSError:
        return "Không đọc được dung lượng trống của ổ đĩa."
    if con_trong < tong:
        return (
            f"Không đủ dung lượng: cần {tong / 1024 / 1024:.0f} MB, "
            f"còn trống {con_trong / 1024 / 1024:.0f} MB."
        )
    return ""


def chuyen(nguon: Path, dich: Path, bao_tien_trinh=None) -> KetQuaChuyen:
    """Chep sang thu muc tam, dem, khop thi doi ten va xoa nguon.

    Dung thu muc tam chu khong chep thang vao dich: dut giua chung ma da chep
    thang thi dich con lai mot dong file do, va lan sau luat "dich da co file"
    se chan chinh nguoi dung thu lai.
    """
    nguon, dich = Path(nguon), Path(dich)
    ly_do = kiem_truoc(nguon, dich)
    if ly_do:
        return KetQuaChuyen(ok=False, ly_do=ly_do)

    can_so, can_byte = _dem(nguon)
    tam = dich.parent / (dich.name + DUOI_TAM)
    shutil.rmtree(tam, ignore_errors=True)

    try:
        tam.mkdir(parents=True)
        da = 0
        for tep in sorted(nguon.rglob("*")):
            trong = tep.relative_to(nguon)
            if tep.is_dir():
                (tam / trong).mkdir(parents=True, exist_ok=True)
                continue
            (tam / trong).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(tep, tam / trong)
            da += 1
            if bao_tien_trinh is not None:
                bao_tien_trinh(da, can_so)

        co_so, co_byte = _dem(tam)
        if (co_so, co_byte) != (can_so, can_byte):
            raise OSError(
                f"chép thiếu: có {co_so} file / {co_byte} byte, "
                f"cần {can_so} / {can_byte}"
            )

        # kiem_truoc cho phep dich la thu muc rong da ton tai, nhung tren
        # Windows Path.rename nem FileExistsError neu dich da co san.
        if dich.exists():
            dich.rmdir()
        tam.rename(dich)
        shutil.rmtree(nguon)
    except OSError as exc:
        shutil.rmtree(tam, ignore_errors=True)
        # Chi don dich khi nguon con nguyen. Neu nguon da bi xoa thi dich la
        # ban duy nhat con lai, xoa no la mat sach.
        if nguon.exists():
            shutil.rmtree(dich, ignore_errors=True)
        log.warning("Chuyen thu muc that bai: %s", exc)
        return KetQuaChuyen(ok=False, ly_do=f"Chuyển thất bại: {exc}")

    log.info(
        "Da chuyen %s file (%s byte) tu %s sang %s", can_so, can_byte, nguon, dich
    )
    return KetQuaChuyen(ok=True, so_file=can_so, tong_byte=can_byte)
