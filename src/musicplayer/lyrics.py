"""Phan tich va tim kiem loi bai hat dong bo (.lrc) qua LRCLIB hoac file cuc bo.

Module Python thuan, khong phu thuoc PySide6.
"""

from __future__ import annotations

import bisect
import json
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

_MOC_THOI_GIAN = re.compile(r"\[(\d+):(\d{1,2})(?:[.:](\d{1,3}))?\]")
_THE_TAG = re.compile(r"\[[^\]]*\]")


@dataclass(frozen=True)
class DongLoi:
    thoi_gian_ms: int
    noi_dung: str


def phan_tich_lrc(van_ban: str) -> list[DongLoi]:
    """Tach chuoi LRC thanh danh sach DongLoi da sap xep theo thoi gian."""
    if not van_ban:
        return []
    ket_qua: list[DongLoi] = []
    for dong in van_ban.splitlines():
        cac_moc = list(_MOC_THOI_GIAN.finditer(dong))
        if not cac_moc:
            continue
        noi_dung = _THE_TAG.sub("", dong).strip()
        for m in cac_moc:
            phut = int(m.group(1))
            giay = int(m.group(2))
            phan_le = m.group(3) or ""
            if len(phan_le) == 3:
                ms_le = int(phan_le)
            elif len(phan_le) == 2:
                ms_le = int(phan_le) * 10
            elif len(phan_le) == 1:
                ms_le = int(phan_le) * 100
            else:
                ms_le = 0
            tong_ms = (phut * 60 + giay) * 1000 + ms_le
            ket_qua.append(DongLoi(thoi_gian_ms=tong_ms, noi_dung=noi_dung))
    ket_qua.sort(key=lambda d: d.thoi_gian_ms)
    return ket_qua


def dong_hien_tai(danh_sach: list[DongLoi], vi_tri_ms: int) -> int:
    """Tim chi so dong loi ung voi vi_tri_ms bang tim kiem nhi phan."""
    if not danh_sach:
        return -1
    moc = [d.thoi_gian_ms for d in danh_sach]
    idx = bisect.bisect_right(moc, int(vi_tri_ms)) - 1
    return idx if idx >= 0 else -1


def duong_dan_lrc(duong_dan_nhac: Path) -> Path:
    return Path(duong_dan_nhac).with_suffix(".lrc")


def doc_lrc_cuc_bo(duong_dan_nhac: Path) -> str | None:
    tep = duong_dan_lrc(duong_dan_nhac)
    if not tep.is_file():
        return None
    try:
        noi_dung = tep.read_text(encoding="utf-8")
        return noi_dung if noi_dung.strip() else None
    except OSError:
        return None


def luu_lrc_cuc_bo(duong_dan_nhac: Path, noi_dung: str) -> Path:
    tep = duong_dan_lrc(duong_dan_nhac)
    tep.parent.mkdir(parents=True, exist_ok=True)
    tep.write_text(noi_dung, encoding="utf-8")
    return tep


def _goi_lrclib_json(url: str, timeout: int) -> object | None:
    req = urllib.request.Request(url, headers={"User-Agent": "Mousike/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _chon_ket_qua_lrclib(item: dict) -> tuple[str | None, bool]:
    if not isinstance(item, dict):
        return None, False
    synced = (item.get("syncedLyrics") or "").strip()
    if synced:
        return synced, True
    plain = (item.get("plainLyrics") or "").strip()
    if plain:
        return plain, False
    return None, False


def tim_loi_lrclib(
    title: str, artist: str, duration_sec: int = 0, timeout: int = 8
) -> tuple[str | None, bool]:
    """Lay loi tu LRCLIB (khong can API key). Tra ve (noi_dung, co_dong_bo)."""
    if not title:
        return None, False
    tham_so = {"track_name": title, "artist_name": artist or ""}
    if duration_sec and duration_sec > 0:
        tham_so["duration"] = str(int(duration_sec))
    try:
        url = "https://lrclib.net/api/get?" + urllib.parse.urlencode(tham_so)
        du_lieu = _goi_lrclib_json(url, timeout)
        loi, dong_bo = _chon_ket_qua_lrclib(du_lieu)
        if loi:
            return loi, dong_bo
    except Exception:
        pass

    try:
        q = f"{artist} {title}".strip()
        url = "https://lrclib.net/api/search?" + urllib.parse.urlencode({"q": q})
        danh_sach = _goi_lrclib_json(url, timeout)
        if isinstance(danh_sach, list):
            for item in danh_sach:
                loi, dong_bo = _chon_ket_qua_lrclib(item)
                if loi and dong_bo:
                    return loi, True
            for item in danh_sach:
                loi, dong_bo = _chon_ket_qua_lrclib(item)
                if loi:
                    return loi, False
    except Exception:
        pass

    return None, False
