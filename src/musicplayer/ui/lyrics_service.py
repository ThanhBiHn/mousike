"""Dich vu tai va cache loi bai hat dung chung cho ngan keo Loi va ManHinhDangPhat."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal, Slot

from musicplayer.lyrics import (
    doc_lrc_cuc_bo,
    luu_lrc_cuc_bo,
    phan_tich_lrc,
    tim_loi_lrclib,
)


class _TinHieuTaiLoi(QObject):
    xong = Signal(int, int, object, bool, object, str)


class _TacVuTaiLoi(QRunnable):
    def __init__(
        self,
        phien: int,
        track_id: int,
        title: str,
        artist: str,
        duration_sec: int,
        duong_dan_nhac: Path | None,
    ):
        super().__init__()
        self.setAutoDelete(True)
        self._phien = phien
        self._track_id = track_id
        self._title = title
        self._artist = artist
        self._duration_sec = duration_sec
        self._duong_dan_nhac = duong_dan_nhac
        self.tin_hieu = _TinHieuTaiLoi()

    def run(self) -> None:
        try:
            loi, dong_bo = tim_loi_lrclib(
                self._title, self._artist, self._duration_sec
            )
            args = (self._phien, self._track_id, loi, dong_bo, self._duong_dan_nhac, "")
        except Exception as exc:
            args = (self._phien, self._track_id, None, False, self._duong_dan_nhac, str(exc))
        try:
            self.tin_hieu.xong.emit(*args)
        except RuntimeError:
            pass


class DichVuLoiBaiHat(QObject):
    """Tai, cache trong RAM va phat tin hieu thong nhat cho ca hai khung hien loi."""

    # (track_id, van_ban, dong_bo, trang_thai, ghi_chu)
    # trang_thai in {"trong", "cho_mang", "dang_tai", "co_loi", "khong_co", "loi_mang"}
    trang_thai_doi = Signal(int, object, bool, str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._phien = 0
        self._track_id_hien_tai: int | None = None
        # track_id -> (van_ban, dong_bo, trang_thai, ghi_chu)
        self._cache: dict[int, tuple[str | None, bool, str, str]] = {}

    def ket_qua_hien_tai(
        self, track_id: int
    ) -> tuple[str | None, bool, str, str] | None:
        return self._cache.get(track_id)

    def tai_loi(
        self,
        track,
        duong_dan_nhac: Path | None,
        ep_tai_lai: bool = False,
        tu_dong_tai_mang: bool = True,
    ) -> None:
        if track is None:
            self._phien += 1
            self._track_id_hien_tai = None
            self.trang_thai_doi.emit(-1, None, False, "trong", "Chưa có bài đang phát")
            return

        tid = int(track.id)
        self._track_id_hien_tai = tid

        if not ep_tai_lai and tid in self._cache:
            van_ban, dong_bo, tt, ghi_chu = self._cache[tid]
            if tt == "co_loi" or (not tu_dong_tai_mang and tt != "cho_mang"):
                self.trang_thai_doi.emit(tid, van_ban, dong_bo, tt, ghi_chu)
                return

        if not ep_tai_lai and duong_dan_nhac is not None:
            cuc_bo = doc_lrc_cuc_bo(duong_dan_nhac)
            if cuc_bo:
                dong_bo = bool(phan_tich_lrc(cuc_bo))
                ghi_chu = (
                    "Lời đồng bộ · Bấm vào câu hát để tua tới"
                    if dong_bo
                    else "Lời bài hát"
                )
                self._cache[tid] = (cuc_bo, dong_bo, "co_loi", ghi_chu)
                self.trang_thai_doi.emit(tid, cuc_bo, dong_bo, "co_loi", ghi_chu)
                return

        if not tu_dong_tai_mang:
            ghi_chu = "Bấm “Tải lại lời” khi có mạng."
            self.trang_thai_doi.emit(tid, None, False, "cho_mang", ghi_chu)
            return

        self._phien += 1
        phien_nay = self._phien
        ghi_chu = f"Đang tìm lời cho “{track.title}”..."
        self.trang_thai_doi.emit(tid, None, False, "dang_tai", ghi_chu)

        tac_vu = _TacVuTaiLoi(
            phien_nay,
            tid,
            track.title,
            track.artist,
            getattr(track, "duration_sec", 0),
            duong_dan_nhac,
        )
        tac_vu.tin_hieu.xong.connect(self._on_tai_xong)
        QThreadPool.globalInstance().start(tac_vu)

    @Slot(int, int, object, bool, object, str)
    def _on_tai_xong(
        self,
        phien: int,
        track_id: int,
        van_ban: str | None,
        dong_bo: bool,
        duong_dan_nhac,
        loi_mang: str,
    ) -> None:
        if phien != self._phien:
            return
        if loi_mang:
            ghi_chu = "Không tải được lời (lỗi mạng). Bấm Tải lại lời để thử lại."
            self._cache[track_id] = (None, False, "loi_mang", ghi_chu)
            self.trang_thai_doi.emit(track_id, None, False, "loi_mang", ghi_chu)
            return
        if van_ban and duong_dan_nhac is not None:
            try:
                if Path(duong_dan_nhac).parent.is_dir():
                    luu_lrc_cuc_bo(Path(duong_dan_nhac), van_ban)
            except OSError:
                pass
        if van_ban:
            ghi_chu = (
                "Lời đồng bộ (LRCLIB) · Bấm vào câu hát để tua tới"
                if dong_bo
                else "Lời bài hát (LRCLIB)"
            )
            self._cache[track_id] = (van_ban, dong_bo, "co_loi", ghi_chu)
            self.trang_thai_doi.emit(track_id, van_ban, dong_bo, "co_loi", ghi_chu)
        else:
            ghi_chu = "Không tìm thấy lời cho bài này."
            self._cache[track_id] = (None, False, "khong_co", ghi_chu)
            self.trang_thai_doi.emit(track_id, None, False, "khong_co", ghi_chu)
