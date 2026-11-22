"""Hen gio tat nhac (Sleep Timer) co giam dan am luong em ai 3 giay cuoi.

Ho tro hai che do:
- Dem nguoc theo phut (15 / 30 / 45 / 60 phut).
- Dung sau khi het bai hien tai.
"""

from PySide6.QtCore import QObject, QTimer, Signal

SO_GIAY_MO_DAN = 3


def _dinh_dang_dem_nguoc(giay: int) -> str:
    giay = max(0, int(giay))
    gio, du = divmod(giay, 3600)
    phut, s = divmod(du, 60)
    if gio:
        return f"{gio}:{phut:02d}:{s:02d}"
    return f"{phut}:{s:02d}"


class HenGioTat(QObject):
    """Bo dem hen gio tat nhac. Tach khoi widget de de test bang ma."""

    con_lai_doi = Signal(str)
    trang_thai_doi = Signal(bool)
    doi_am_luong_tam = Signal(int)
    het_gio = Signal()

    def __init__(self, lay_am_luong=None, parent=None):
        super().__init__(parent)
        self._lay_am_luong = lay_am_luong or (lambda: 70)
        self._giay_con_lai = 0
        self._het_bai = False
        self._am_luong_goc: int | None = None

        self._dong_ho = QTimer(self)
        self._dong_ho.setInterval(1000)
        self._dong_ho.timeout.connect(self._nhip)

    @property
    def dang_bat(self) -> bool:
        return self._het_bai or self._giay_con_lai > 0

    @property
    def che_do_het_bai(self) -> bool:
        return self._het_bai

    @property
    def giay_con_lai(self) -> int:
        return self._giay_con_lai

    @property
    def nhan_con_lai(self) -> str:
        if self._het_bai:
            return "Hết bài"
        if self._giay_con_lai > 0:
            return _dinh_dang_dem_nguoc(self._giay_con_lai)
        return ""

    def _khoi_phuc_am_luong_neu_can(self) -> None:
        if self._am_luong_goc is not None:
            goc = self._am_luong_goc
            self._am_luong_goc = None
            self.doi_am_luong_tam.emit(goc)

    def dat_phut(self, phut: int) -> None:
        if phut <= 0:
            self.huy()
            return
        self._khoi_phuc_am_luong_neu_can()
        self._het_bai = False
        self._giay_con_lai = int(phut) * 60
        self._dong_ho.start()
        self.trang_thai_doi.emit(True)
        self.con_lai_doi.emit(self.nhan_con_lai)

    def dat_het_bai(self) -> None:
        self._khoi_phuc_am_luong_neu_can()
        self._dong_ho.stop()
        self._giay_con_lai = 0
        self._het_bai = True
        self.trang_thai_doi.emit(True)
        self.con_lai_doi.emit(self.nhan_con_lai)

    def huy(self) -> None:
        da_bat = self.dang_bat
        self._dong_ho.stop()
        self._giay_con_lai = 0
        self._het_bai = False
        self._khoi_phuc_am_luong_neu_can()
        if da_bat:
            self.trang_thai_doi.emit(False)
            self.con_lai_doi.emit("")

    def bao_het_bai(self) -> None:
        """Goi khi trinh phat vua chuyen sang bai moi do bai cu ket thuc."""
        if not self._het_bai:
            return
        self._het_bai = False
        self.trang_thai_doi.emit(False)
        self.con_lai_doi.emit("")
        self.het_gio.emit()

    def _nhip(self) -> None:
        if self._giay_con_lai <= 0:
            self._dong_ho.stop()
            return
        self._giay_con_lai -= 1
        if self._giay_con_lai <= 0:
            self._dong_ho.stop()
            self.trang_thai_doi.emit(False)
            self.con_lai_doi.emit("")
            self.het_gio.emit()
            self._khoi_phuc_am_luong_neu_can()
            return

        if self._giay_con_lai <= SO_GIAY_MO_DAN:
            if self._am_luong_goc is None:
                self._am_luong_goc = int(self._lay_am_luong())
            ti_le = self._giay_con_lai / (SO_GIAY_MO_DAN + 1)
            self.doi_am_luong_tam.emit(max(0, int(round(self._am_luong_goc * ti_le))))

        self.con_lai_doi.emit(self.nhan_con_lai)
