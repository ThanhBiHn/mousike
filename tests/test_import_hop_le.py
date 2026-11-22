"""Moi import trong src/ phai tro toi mot mo dun co that.

Ly do co file nay: cli.py giu mot import NAP MUON trong than ham -
from musicplayer.ui.search_dialog import ... - va khi mo dun do duoc doi ten
thanh search_page thi khong test nao bat duoc. 447 test xanh, ma ban dong goi
sap ngay khi mo voi "No module named musicplayer.ui.search_dialog".

Import nap muon trong than ham la diem mu cua ca bo test: no chi chay khi ham
do chay, va command_gui thi khong test nao goi.
"""

import ast
import importlib.util
from pathlib import Path

import pytest

GOC = Path(__file__).parent.parent / "src"


def _moi_import_musicplayer():
    for tep in sorted(GOC.rglob("*.py")):
        cay = ast.parse(tep.read_text(encoding="utf-8"), filename=str(tep))
        for nut in ast.walk(cay):
            if isinstance(nut, ast.ImportFrom) and nut.module:
                if nut.module.startswith("musicplayer"):
                    yield tep, nut.lineno, nut.module
            elif isinstance(nut, ast.Import):
                for a in nut.names:
                    if a.name.startswith("musicplayer"):
                        yield tep, nut.lineno, a.name


MUC = list(_moi_import_musicplayer())


def test_co_quet_duoc_gi_do():
    """Canh chinh phep canh: quet ra rong thi test duoi luon xanh ma vo nghia."""
    assert len(MUC) > 20


@pytest.mark.parametrize(
    "tep,dong,ten", MUC, ids=[f"{t.name}:{d}:{n}" for t, d, n in MUC]
)
def test_mo_dun_duoc_import_co_that(tep, dong, ten):
    assert importlib.util.find_spec(ten) is not None, (
        f"{tep}:{dong} import {ten} - mo dun nay khong ton tai"
    )


def test_cua_so_chinh_co_duong_thoat_duoc_noi():
    """Bam X phat yeu_cau_thoat, nhung tin hieu khong ai noi thi X chi dong cua
    so ma app van chay ngam trong khay - dung thu dang muon bo."""
    ma = (GOC / "musicplayer" / "cli.py").read_text(encoding="utf-8")
    assert "cua_so.yeu_cau_thoat.connect(" in ma
    assert "cua_so.thu_vien_doi.connect(" in ma
    assert "dong_ho_luu.start(" in ma
