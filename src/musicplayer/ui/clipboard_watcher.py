import logging

from PySide6.QtCore import QObject, QTimer, Signal

from musicplayer.url_parse import video_id_tu_url

log = logging.getLogger("musicplayer.clipboard")


class ClipboardWatcher(QObject):
    """Phat hien link YouTube duoc copy, roi HOI truoc khi tai.

    Khong bao gio tu tai ma khong hoi: nguoi ta copy link vi nhieu ly do khac
    nhau, tu tai la hanh vi xam pham.
    """

    HET_HAN_GIAY = 8

    yeu_cau_hoi = Signal(str, str)  # video_id, url

    def __init__(self, clipboard, parent=None):
        super().__init__(parent)
        self._clipboard = clipboard
        self._dang_chay = False
        self._link_vua_hoi = ""
        self._dang_cho: str | None = None

        self._dong_ho = QTimer(self)
        self._dong_ho.setSingleShot(True)
        self._dong_ho.timeout.connect(self._het_han)

    def bat_dau(self) -> None:
        if self._dang_chay:
            return
        self._dang_chay = True
        self._clipboard.dataChanged.connect(self._on_doi)

    def dung(self) -> None:
        self._dang_chay = False
        self._dong_ho.stop()
        self._dang_cho = None

    def _het_han(self) -> None:
        self._dang_cho = None

    def _on_doi(self) -> None:
        if not self._dang_chay:
            return
        chu = self._clipboard.text() or ""
        video_id = video_id_tu_url(chu)
        if video_id is None:
            return
        # Clipboard ban tin hieu rat nhieu; copy lai chinh no khong duoc hoi
        # hai lan.
        if chu == self._link_vua_hoi:
            return
        self._link_vua_hoi = chu
        self._dang_cho = video_id
        self._dong_ho.start(self.HET_HAN_GIAY * 1000)
        log.info("Phat hien link YouTube trong clipboard: %s", video_id)
        self.yeu_cau_hoi.emit(video_id, chu)

    def xac_nhan(self) -> str | None:
        """Tra video ID dang cho roi xoa no di.

        Chi dung duoc mot lan: messageClicked cua khay khong cho biet bam vao
        thong bao nao, nen bam vao mot thong bao cu phai khong lam gi ca.
        """
        video_id = self._dang_cho
        self._dang_cho = None
        self._dong_ho.stop()
        return video_id
