from PySide6.QtCore import (
    QAbstractListModel,
    QItemSelectionModel,
    QModelIndex,
    QObject,
    QSize,
    Qt,
    QThread,
    Signal,
    Slot,
)
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListView,
    QStackedWidget,
    QStyle,
    QStyledItemDelegate,
    QVBoxLayout,
    QWidget,
)

from musicplayer.config import load_config
from musicplayer.library import Library
from musicplayer.paths import duong_deno, duong_ffmpeg
from musicplayer.ui.empty_state import TrangThaiRong
from musicplayer.ui.motion import NutCoPhanHoi
from musicplayer.ui.row import DuLieuDong, ve_dong
from musicplayer.ui.theme import SO_DO
from musicplayer.url_parse import (
    url_danh_sach_tu_text,
    url_nguon_ngoai_tu_text,
    video_id_tu_url,
)
from musicplayer.youtube_source import MAX_DANH_SACH, YouTubeSource, filter_results

VAI_TRO_KET_QUA = Qt.ItemDataRole.UserRole + 1
VAI_TRO_DA_CO = Qt.ItemDataRole.UserRole + 2


def _tao_source_that(library: Library) -> YouTubeSource:
    config = load_config(library.paths)
    return YouTubeSource(
        config["youtube_api_key"],
        duong_ffmpeg(),
        config.get("js_runtimes"),
        duong_deno(),
    )


class YouTubeWorker(QObject):
    """Chi con tim kiem. Viec tai da chuyen sang DownloadManager.

    Tim van can luong rieng vi goi mang: goi thang tren luong giao dien thi
    cua so do va Windows bao Not Responding.

    Hai quy tac cung: khong cham widget (Qt se sap hoac hong ngam tuy hom) va
    khong cham database (ket noi SQLite rang vao luong tao ra no). Chi nhan
    gia tri thuan va chi phat tin hieu.
    """

    ket_qua_tim = Signal(list)
    that_bai = Signal(str, str)

    def __init__(self, source, parent=None):
        super().__init__(parent)
        # Nhan duoc ca mot nguon san co lan mot ham dung nguon. Dung ham thi
        # nguon chi duoc dung o lan tim dau tien, VA dung tren luong nay chu
        # khong phai luong giao dien.
        #
        # Ly do: YouTubeSource goi build() cua googleapiclient, thu nay cham
        # sau. Dung no ngay trong __init__ cua trang lam cua so chinh khong mo
        # duoc khi khong co mang - da xay ra that, ca bo test dung 94 giay roi
        # do hang loat voi google.auth.exceptions.
        self._tao_source = source if callable(source) else (lambda: source)
        self.source = None if callable(source) else source

    def _lay_source(self):
        if self.source is None:
            self.source = self._tao_source()
        return self.source

    @Slot(str)
    def tim(self, query: str) -> None:
        try:
            self.ket_qua_tim.emit(filter_results(self._lay_source().search(query)))
        except Exception as exc:
            self.that_bai.emit("tim_that_bai", str(exc))

    @Slot(str, bool)
    def playlist(self, url: str, cookies: bool) -> None:
        # Khong loc spam o day: nguoi dung da chu dong chon danh sach nay, loc se
        # am tham bo mat bai ho khong mong muon.
        try:
            self.ket_qua_tim.emit(self._lay_source().list_playlist(url, cookies))
        except Exception as exc:
            self.that_bai.emit("playlist_that_bai", str(exc))


class _ModelKetQua(QAbstractListModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._ket_qua: list = []
        self._da_co: list[bool] = []

    def rowCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._ket_qua)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not 0 <= index.row() < len(self._ket_qua):
            return None
        r = self._ket_qua[index.row()]
        if role == VAI_TRO_KET_QUA:
            return r
        if role == VAI_TRO_DA_CO:
            return self._da_co[index.row()]
        if role == Qt.ItemDataRole.DisplayRole:
            return f"{r.title} - {r.channel}"
        return None

    def flags(self, index):
        base = super().flags(index)
        # Bai da co trong thu vien khong cho chon: chon thi no se vao loat tai
        # va bi bo qua, de lam nguoi dung tuong nham la da xep.
        if index.isValid() and self._da_co[index.row()]:
            return base & ~Qt.ItemFlag.ItemIsSelectable
        return base

    def dat_ket_qua(self, ket_qua: list, da_co: list[bool]) -> None:
        self.beginResetModel()
        self._ket_qua = list(ket_qua)
        self._da_co = list(da_co)
        self.endResetModel()

    def dat_da_co(self, da_co: list[bool]) -> None:
        self._da_co = list(da_co)
        if self._ket_qua:
            self.dataChanged.emit(
                self.index(0, 0), self.index(len(self._ket_qua) - 1, 0)
            )

    def da_co_tai(self, hang: int) -> bool:
        return 0 <= hang < len(self._da_co) and self._da_co[hang]

    def ket_qua_tai(self, hang: int):
        if not 0 <= hang < len(self._ket_qua):
            return None
        return self._ket_qua[hang]


class _DelegateKetQua(QStyledItemDelegate):
    def sizeHint(self, option, index) -> QSize:
        return QSize(0, SO_DO["dong_cao"])

    def paint(self, painter, option, index) -> None:
        r = index.data(VAI_TRO_KET_QUA)
        if r is None:
            return
        phut, giay = divmod(r.duration_sec, 60)
        da_co = bool(index.data(VAI_TRO_DA_CO))
        ve_dong(
            painter,
            option.rect,
            DuLieuDong(
                ten=r.title,
                phu=f"{r.channel} · {r.view_count:,} lượt xem",
                # Bai da co hien nhan thay cho thoi luong, de biet ngay ma khong
                # phai doan tu viec nut tai khong sang.
                chu_phai="Đã có" if da_co else f"{phut}:{giay:02d}",
                chu_dau=(r.title or "?")[:1].upper(),
                mau_chu_phai="nhan" if da_co else "chu_mo",
            ),
            di_qua=bool(option.state & QStyle.StateFlag.State_MouseOver),
            dang_chon=bool(option.state & QStyle.StateFlag.State_Selected),
        )


class SearchPage(QWidget):
    """Tim bai roi xep vao hang doi tai.

    Trang nay KHONG tu tai. Co hang doi roi ma van giu duong tai rieng o day
    thi du an se co hai duong tai song song, va moi loi phai sua hai cho.
    Tien trinh hien o muc "Dang tai".

    Truoc ban nay day la QDialog, nen Windows cap cho no mot thanh tieu de
    rieng - hai lop chrome long nhau trong cung mot app. Thanh trang thi khong.
    """

    da_xep_hang = Signal()
    yeu_cau_nhap_cuc_bo = Signal()
    yeu_cau_mo_cai_dat = Signal()

    # Tin hieu nay la cach DUY NHAT dung de nho worker lam viec.
    # Goi thang self.worker.tim(...) se chay ngay tren luong giao dien du
    # worker da moveToThread - luc do QThread chi la trang tri va cua so van
    # do y nhu cu. Noi qua tin hieu thi Qt tu dung ket noi kieu hang doi.
    yeu_cau_tim = Signal(str)
    # Playlist di qua tin hieu rieng de worker khong doc config (no doc tu luong
    # giao dien). Co bool la lua chon dung cookie Chrome, chot o luong chinh.
    yeu_cau_playlist = Signal(str, bool)

    def __init__(self, library: Library, parent=None, tao_source=None, xep_hang=None, xep_hang_nhieu=None):
        super().__init__(parent)
        self.library = library
        self._xep_hang = xep_hang
        self._xep_hang_nhieu = xep_hang_nhieu

        self.o_tim = QLineEdit()
        self.o_tim.setPlaceholderText(
            "Tên bài hát, link YouTube / SoundCloud / TikTok / Bandcamp..."
        )
        self.o_tim.setClearButtonEnabled(True)
        self.o_tim.returnPressed.connect(self._on_tim)
        self.nut_tim = NutCoPhanHoi("Tìm")
        self.nut_tim.setObjectName("nut_chinh")
        self.nut_tim.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_tim.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.nut_tim.setAccessibleName("Tìm kiếm bài hát hoặc playlist")
        self.nut_tim.clicked.connect(self._on_tim)

        self.nut_nhap_cuc_bo = NutCoPhanHoi("Nhập từ máy")
        self.nut_nhap_cuc_bo.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_nhap_cuc_bo.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.nut_nhap_cuc_bo.setAccessibleName("Nhập file nhạc từ máy tính")
        self.nut_nhap_cuc_bo.setToolTip("Chọn file nhạc từ máy tính hoặc kéo-thả vào cửa sổ")
        self.nut_nhap_cuc_bo.clicked.connect(self.yeu_cau_nhap_cuc_bo)

        hang_tim = QHBoxLayout()
        hang_tim.setContentsMargins(0, 0, 0, 0)
        hang_tim.setSpacing(SO_DO["le_nho"])
        hang_tim.addWidget(self.o_tim, 1)
        hang_tim.addWidget(self.nut_tim)
        hang_tim.addWidget(self.nut_nhap_cuc_bo)

        self.danh_sach = QListView()
        self._model = _ModelKetQua()
        self.danh_sach.setModel(self._model)
        self.danh_sach.setItemDelegate(_DelegateKetQua(self))
        self.danh_sach.setMouseTracking(True)
        self.danh_sach.setSelectionMode(QListView.SelectionMode.ExtendedSelection)
        self.danh_sach.setVerticalScrollMode(QListView.ScrollMode.ScrollPerPixel)
        self.danh_sach.doubleClicked.connect(lambda _i: self._on_tai_mot())
        self._model.dataChanged.connect(lambda *_: self._cap_nhat_nut_tai())
        self.danh_sach.selectionModel().selectionChanged.connect(
            lambda *_: self._cap_nhat_nut_tai()
        )

        self.rong = TrangThaiRong(
            "Gõ tên bài hát rồi Enter", "Kết quả sẽ hiện ở đây"
        )
        self.chong = QStackedWidget()
        self.chong.addWidget(self.danh_sach)
        self.chong.addWidget(self.rong)
        self.chong.setCurrentWidget(self.rong)

        self.nut_tai = NutCoPhanHoi("Xếp vào hàng đợi")
        self.nut_tai.setObjectName("nut_chinh")
        self.nut_tai.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_tai.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.nut_tai.setAccessibleName("Xếp các bài đã chọn vào hàng đợi tải")
        self.nut_tai.setEnabled(False)
        self.nut_tai.clicked.connect(self._on_tai)

        self.nut_chon_chua_co = NutCoPhanHoi("Chọn mới")
        self.nut_chon_chua_co.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nut_chon_chua_co.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.nut_chon_chua_co.setAccessibleName("Chọn tất cả bài chưa có trong thư viện")
        self.nut_chon_chua_co.clicked.connect(self._chon_tat_ca_chua_co)

        self.nhan_trang_thai = QLabel("")
        self.nhan_trang_thai.setObjectName("chu_mo")
        # Khong xuong dong thi chu dai (vd "Da xep 37 bai, bo qua 13...") day
        # be rong toi thieu cua ca cua so len, lam hong kha nang snap man 1366.
        self.nhan_trang_thai.setWordWrap(True)

        hang_duoi = QHBoxLayout()
        hang_duoi.setContentsMargins(0, 0, 0, 0)
        hang_duoi.addWidget(self.nhan_trang_thai, 1)
        hang_duoi.addWidget(self.nut_chon_chua_co)
        hang_duoi.addWidget(self.nut_tai)

        goc = QVBoxLayout(self)
        goc.setContentsMargins(0, 0, 0, 0)
        goc.setSpacing(SO_DO["le"])
        goc.addLayout(hang_tim)
        goc.addWidget(self.chong, 1)
        goc.addLayout(hang_duoi)

        # Truyen HAM dung nguon, khong truyen nguon da dung san: xem ghi chu
        # trong YouTubeWorker.__init__.
        self._tao_source = tao_source or (lambda: _tao_source_that(library))
        self.luong: QThread | None = None
        self.worker: YouTubeWorker | None = None

    def _dam_bao_luong(self) -> None:
        """Dung luong o lan tim dau tien, khong dung trong __init__.

        Trang nay nam san trong cua so chinh nen no duoc dung moi lan mo cua
        so - ke ca khi nguoi dung khong bao gio tim gi. Dung luong ngay tu dau
        thi moi cua so de mot QThread khong ai dung, va khi widget bi thu gom
        thi Qt xoa QThread dang chay: treo cung.

        Da xay ra that - mot test dung hai MainWindow lien tiep treo vinh vien.
        """
        if self.luong is not None:
            return
        self.luong = QThread(self)
        self.worker = YouTubeWorker(self._tao_source)
        self.worker.moveToThread(self.luong)
        self.worker.ket_qua_tim.connect(self._on_co_ket_qua)
        self.worker.that_bai.connect(self._on_that_bai)
        # Noi qua tin hieu de ham chay o luong worker, khong phai luong giao dien.
        self.yeu_cau_tim.connect(self.worker.tim)
        self.yeu_cau_playlist.connect(self.worker.playlist)
        self.luong.start()

    @property
    def _ket_qua(self) -> list:
        return self._model._ket_qua

    def _cap_nhat_rong(self, da_tim: bool) -> None:
        if self._model.rowCount():
            self.chong.setCurrentWidget(self.danh_sach)
            return
        if da_tim:
            self.rong.dat_chu("Không tìm thấy kết quả nào", "Thử từ khoá khác")
        else:
            self.rong.dat_chu("Gõ tên bài hát rồi Enter", "Kết quả sẽ hiện ở đây")
        self.chong.setCurrentWidget(self.rong)

    def _on_tim(self) -> None:
        chu = self.o_tim.text().strip()
        if not chu:
            return
        url_danh_sach = url_danh_sach_tu_text(chu)
        if url_danh_sach is not None:
            self._dam_bao_luong()
            self._model.dat_ket_qua([], [])
            self.chong.setCurrentWidget(self.rong)
            self.rong.dat_chu("Đang đọc danh sách...", chu)
            self.nhan_trang_thai.setText("Đang đọc danh sách...")
            self.yeu_cau_playlist.emit(url_danh_sach, self._dung_cookie_chrome())
            return

        # Link video le: xep thang vao hang doi tai, khong ton quota YouTube API.
        video_id = video_id_tu_url(chu)
        if video_id is not None and self._xep_hang is not None:
            if self._xep_hang(video_id, video_id):
                self.nhan_trang_thai.setText(
                    f"Đã xếp link YouTube vào hàng đợi ({video_id})"
                )
                self.o_tim.clear()
                self.da_xep_hang.emit()
            else:
                self.nhan_trang_thai.setText(
                    "Bài này đã có trong thư viện hoặc hàng đợi."
                )
            return

        # Link nguon ngoai duoc yt-dlp ho tro (SoundCloud, Bandcamp, TikTok, Bilibili).
        url_ngoai = url_nguon_ngoai_tu_text(chu)
        if url_ngoai is not None and self._xep_hang is not None:
            if self._xep_hang(url_ngoai, url_ngoai):
                self.nhan_trang_thai.setText(
                    f"Đã xếp link nguồn ngoài vào hàng đợi ({url_ngoai})"
                )
                self.o_tim.clear()
                self.da_xep_hang.emit()
            else:
                self.nhan_trang_thai.setText(
                    "Bài này đã có trong thư viện hoặc hàng đợi."
                )
            return

        self._dam_bao_luong()
        self._model.dat_ket_qua([], [])
        self.chong.setCurrentWidget(self.rong)
        self.rong.dat_chu("Đang tìm...", chu)
        self.nhan_trang_thai.setText("Đang tìm...")
        self.yeu_cau_tim.emit(chu)

    def lam_moi_da_co(self) -> None:
        """Doc lai thu vien va cap nhat nhan "Đã có". Goi khi tai xong hoac mo lai trang."""
        if not self._ket_qua:
            return
        da_co_tap = self.library.tat_ca_video_id()
        self._model.dat_da_co([r.video_id in da_co_tap for r in self._ket_qua])
        self._cap_nhat_nut_tai()

    def showEvent(self, event) -> None:
        # Nguoi dung co the tai bai o cua so khac roi quay lai: nhan phai doi theo.
        self.lam_moi_da_co()
        super().showEvent(event)

    def _dung_cookie_chrome(self) -> bool:
        return bool(load_config(self.library.paths).get("playlist_dung_chrome_cookie", False))

    def _on_co_ket_qua(self, ket_qua: list) -> None:
        da_co_tap = self.library.tat_ca_video_id()
        da_co = [r.video_id in da_co_tap for r in ket_qua]
        self._model.dat_ket_qua(ket_qua, da_co)
        ghi_chu = f" (chỉ lấy {MAX_DANH_SACH} bài đầu)" if len(ket_qua) >= MAX_DANH_SACH else ""
        self.nhan_trang_thai.setText(f"{len(ket_qua)} kết quả{ghi_chu}")
        self._cap_nhat_rong(da_tim=True)
        self._cap_nhat_nut_tai()

    def _hang_duoc_chon(self) -> list[int]:
        return sorted(i.row() for i in self.danh_sach.selectionModel().selectedRows())

    def _cap_nhat_nut_tai(self) -> None:
        so_bai = sum(1 for h in self._hang_duoc_chon() if not self._model.da_co_tai(h))
        self.nut_tai.setEnabled(so_bai > 0)
        self.nut_tai.setText(
            f"Xếp {so_bai} bài" if so_bai else "Xếp vào hàng đợi"
        )

    def _chon_tat_ca_chua_co(self) -> None:
        # Khong dung selectAll(): no chon ca dong da co. Chon tung dong chua co.
        model = self.danh_sach.model()
        chon = self.danh_sach.selectionModel()
        chon.clearSelection()
        for hang in range(model.rowCount()):
            if not self._model.da_co_tai(hang):
                chon.select(model.index(hang, 0), QItemSelectionModel.SelectionFlag.Select)

    def _on_tai_mot(self) -> None:
        # Double-click chi xep mot bai, dung duong cu.
        hang = self.danh_sach.currentIndex().row()
        if self._model.da_co_tai(hang):
            return
        self._xep_cac_hang([hang])

    def _on_tai(self) -> None:
        self._xep_cac_hang(self._hang_duoc_chon())

    def _xep_cac_hang(self, hang_can_xep: list[int]) -> None:
        muc = []
        for hang in hang_can_xep:
            chon = self._model.ket_qua_tai(hang)
            if chon is not None and not self._model.da_co_tai(hang):
                muc.append((chon.video_id, chon.title))
        if not muc:
            return

        if len(muc) == 1 and self._xep_hang is not None:
            video_id, tieu_de = muc[0]
            if not self._xep_hang(video_id, tieu_de):
                self.nhan_trang_thai.setText("Bài này đã có trong thư viện hoặc hàng đợi.")
                return
            self.nhan_trang_thai.setText(f"Đã xếp hàng: {tieu_de}")
        elif self._xep_hang_nhieu is not None:
            da_xep, bo_qua = self._xep_hang_nhieu(muc)
            self.nhan_trang_thai.setText(
                f"Đã xếp {da_xep} bài, bỏ qua {bo_qua} bài đã có hoặc đang chờ"
            )
        else:
            return
        self.lam_moi_da_co()
        self.danh_sach.clearSelection()
        self.da_xep_hang.emit()

    def _on_that_bai(self, ma_loi: str, thong_bao: str) -> None:
        thieu_key = "api" in thong_bao.lower() or "key" in thong_bao.lower()
        if thieu_key:
            huong_dan = "Chưa có hoặc sai khoá YouTube API v3. Vào Cài đặt → Tải nhạc để điền khoá."
            self.nhan_trang_thai.setText(huong_dan)
            self.rong.dat_chu("Chưa cấu hình khoá tìm kiếm", huong_dan)
        else:
            self.nhan_trang_thai.setText(f"Thất bại [{ma_loi}]: {thong_bao[:120]}")
            self.rong.dat_chu("Tìm thất bại", thong_bao[:120])
        self.chong.setCurrentWidget(self.rong)

    def dat_xep_hang(self, xep_hang, xep_hang_nhieu=None) -> None:
        self._xep_hang = xep_hang
        self._xep_hang_nhieu = xep_hang_nhieu

    def dung(self) -> None:
        """Dung luong worker. Goi tu MainWindow luc dong app.

        Chua tim lan nao thi chua co luong nao de dung - do la truong hop
        thuong gap nhat, vi trang nay duoc dung moi lan mo cua so.
        """
        if self.luong is None:
            return
        self.luong.quit()
        self.luong.wait(2000)
        self.luong = None
        self.worker = None

    def closeEvent(self, event) -> None:
        self.dung()
        super().closeEvent(event)
