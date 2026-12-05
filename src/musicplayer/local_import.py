"""Nhap nhac cuc bo tu file hoac thu muc tren may vao thu vien Mousike.

Module Python thuan (khong import PySide6) de tai su dung duoc o ca UI lan CLI/test.
"""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

from musicplayer.library import Library, NewTrack
from musicplayer.metadata import safe_filename

DUOI_NHAP = {".mp3", ".m4a", ".flac", ".wav", ".opus", ".ogg", ".webm"}


def _duoi_anh_tu_mime(mime: str | None, du_lieu: bytes) -> str:
    if mime and "png" in mime.lower():
        return ".png"
    if du_lieu.startswith(b"\x89PNG"):
        return ".png"
    return ".jpg"


def _lay_chuoi_tag(val) -> str:
    if val is None:
        return ""
    if hasattr(val, "text") and val.text:
        return str(val.text[0]).strip()
    if isinstance(val, (list, tuple)) and val:
        return str(val[0]).strip()
    return str(val).strip()


def doc_metadata_file(tep: Path) -> tuple[str, str, int, bytes | None, str]:
    """Doc (ten_bai, nghe_si, thoi_luong_giay, anh_bia_bytes, duoi_anh) tu file nhac."""
    ten_mac_dinh = tep.stem
    nghe_si_mac_dinh = tep.parent.name or "Không rõ"
    title = ""
    artist = ""
    duration_sec = 0
    anh_bia: bytes | None = None
    duoi_anh = ".jpg"

    try:
        import mutagen

        audio = mutagen.File(tep, easy=False)
    except Exception:
        audio = None

    if audio is not None:
        info = getattr(audio, "info", None)
        if info is not None and getattr(info, "length", None):
            try:
                duration_sec = max(0, int(round(float(info.length))))
            except (TypeError, ValueError):
                duration_sec = 0

        tags = getattr(audio, "tags", None)
        if tags is not None:
            # ID3 (MP3 / WAV)
            for k in ("TIT2", "\xa9nam", "title", "TITLE"):
                if k in tags:
                    title = _lay_chuoi_tag(tags[k])
                    if title:
                        break
            for k in ("TPE1", "\xa9ART", "artist", "ARTIST", "albumartist"):
                if k in tags:
                    artist = _lay_chuoi_tag(tags[k])
                    if artist:
                        break

            # Anh bia nhung trong ID3 (APIC)
            for khoa, gia_tri in tags.items():
                if str(khoa).startswith("APIC") and getattr(gia_tri, "data", None):
                    anh_bia = bytes(gia_tri.data)
                    duoi_anh = _duoi_anh_tu_mime(getattr(gia_tri, "mime", None), anh_bia)
                    break

            # Anh bia nhung trong MP4 / M4A (covr)
            if anh_bia is None and "covr" in tags and tags["covr"]:
                bia = tags["covr"][0]
                du_lieu = bytes(bia)
                img_fmt = getattr(bia, "imageformat", None)
                duoi_anh = ".png" if img_fmt == 14 or du_lieu.startswith(b"\x89PNG") else ".jpg"
                anh_bia = du_lieu

        # Anh bia trong FLAC
        if anh_bia is None and getattr(audio, "pictures", None):
            pics = audio.pictures
            if pics:
                pic = pics[0]
                du_lieu = bytes(pic.data)
                anh_bia = du_lieu
                duoi_anh = _duoi_anh_tu_mime(getattr(pic, "mime", None), du_lieu)

    return (
        title or ten_mac_dinh,
        artist or nghe_si_mac_dinh,
        duration_sec,
        anh_bia,
        duoi_anh,
    )


def ma_video_cuc_bo(tep: Path) -> str:
    """Sinh ma dinh danh on dinh loc_<10_ky_tu> tu kich thuoc va 64KB dau cua file."""
    stat = tep.stat()
    h = hashlib.sha1()
    h.update(str(stat.st_size).encode("ascii"))
    with tep.open("rb") as f:
        h.update(f.read(65536))
    return f"loc_{h.hexdigest()[:10]}"


def thu_thap_file_nhac(duong_dan: list[Path]) -> list[Path]:
    """Gom tat ca file nhac hop le tu danh sach file va thu muc (bo trung lap)."""
    ket_qua: list[Path] = []
    da_thay: set[Path] = set()
    for goc in duong_dan:
        p = Path(goc)
        if p.is_file():
            cac_tep = [p]
        elif p.is_dir():
            cac_tep = sorted(x for x in p.rglob("*") if x.is_file())
        else:
            continue
        for tep in cac_tep:
            if tep.suffix.lower() not in DUOI_NHAP:
                continue
            chuan = tep.resolve()
            if chuan not in da_thay:
                da_thay.add(chuan)
                ket_qua.append(tep)
    return ket_qua


def nhap_nhac_cuc_bo(library: Library, duong_dan: list[Path]) -> tuple[int, int]:
    """Chep file nhac cuc bo vao music_dir va ghi vao thu vien.

    Tra ve (so_da_nhap, so_bo_qua). Bo qua file da co trong thu vien dua
    tren ma bam ma_video_cuc_bo de tranh nhap trung lap.
    """
    cac_tep = thu_thap_file_nhac(duong_dan)
    if not cac_tep:
        return 0, 0

    da_co = set(library.tat_ca_video_id())
    da_nhap = 0
    bo_qua = 0
    for tep in cac_tep:
        try:
            ma = ma_video_cuc_bo(tep)
        except OSError:
            bo_qua += 1
            continue
        if ma in da_co:
            bo_qua += 1
            continue

        title, artist, duration_sec, anh_bia, duoi_anh = doc_metadata_file(tep)
        ten_thu_muc_ns = safe_filename(artist) or "Khong ro"
        thu_muc_ns = library.paths.music_dir / ten_thu_muc_ns
        thu_muc_ns.mkdir(parents=True, exist_ok=True)
        ten_file = f"{safe_filename(title) or tep.stem} [{ma}]{tep.suffix.lower()}"
        dich = thu_muc_ns / ten_file

        try:
            shutil.copy2(tep, dich)
        except OSError:
            bo_qua += 1
            continue

        cover_name: str | None = None
        if anh_bia:
            library.paths.covers_dir.mkdir(parents=True, exist_ok=True)
            cover_name = f"{ma}{duoi_anh}"
            try:
                (library.paths.covers_dir / cover_name).write_bytes(anh_bia)
            except OSError:
                cover_name = None

        try:
            library.add(
                NewTrack(
                    video_id=ma,
                    title=title,
                    artist=artist,
                    duration_sec=duration_sec,
                    file_path=str(dich.relative_to(library.paths.music_dir)),
                    cover_path=cover_name,
                    source="local",
                )
            )
            da_co.add(ma)
            da_nhap += 1
        except ValueError:
            bo_qua += 1

    return da_nhap, bo_qua
