from collections import OrderedDict
from pathlib import Path

from PySide6.QtCore import QObject, QRectF, QRunnable, Qt, QThreadPool, Signal, Slot
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen, QPixmap

from musicplayer.ui.theme import MAU


class _TinHieuNapAnh(QObject):
    xong = Signal(object, object)


def _do_sang_hang(img: QImage, y: int) -> float:
    w = img.width()
    if w <= 0:
        return 255.0
    buoc = max(1, w // 8)
    tong = 0.0
    dem = 0
    for x in range(buoc // 2, w, buoc):
        c = img.pixelColor(x, y)
        tong += 0.2126 * c.red() + 0.7152 * c.green() + 0.0722 * c.blue()
        dem += 1
    return (tong / dem) if dem else 255.0


def _cat_vien_den_youtube(img: QImage) -> QImage:
    """Tu dong cat 2 dai vien den tren/duoi cua thumbnail 4:3 (hqdefault YouTube)."""
    w, h = img.width(), img.height()
    if w <= 0 or h <= 0:
        return img
    ti_le = w / float(h)
    if not (1.22 <= ti_le <= 1.45):
        return img
    gioi_han = int(h * 0.16)
    nguong_min = int(h * 0.08)
    tren = 0
    for y in range(gioi_han):
        if _do_sang_hang(img, y) < 16.0:
            tren += 1
        else:
            break
    duoi = 0
    for y in range(h - 1, h - 1 - gioi_han, -1):
        if _do_sang_hang(img, y) < 16.0:
            duoi += 1
        else:
            break
    if tren >= nguong_min and duoi >= nguong_min and (h - tren - duoi) >= int(h * 0.6):
        return img.copy(0, tren, w, h - tren - duoi)
    return img


def cat_vuong_anh(img: QImage, kich_thuoc: int) -> QImage:
    """Cat vien den YouTube (neu co), scale giu ti le roi crop giua thanh hinh vuong 1:1."""
    kich_thuoc = max(1, int(kich_thuoc))
    sach = _cat_vien_den_youtube(img)
    phong = sach.scaled(
        kich_thuoc,
        kich_thuoc,
        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        Qt.TransformationMode.SmoothTransformation,
    )
    x = max(0, (phong.width() - kich_thuoc) // 2)
    y = max(0, (phong.height() - kich_thuoc) // 2)
    return phong.copy(x, y, kich_thuoc, kich_thuoc)


class _TacVuNapAnh(QRunnable):
    """Doc va thu nho QImage tren thread pool nen de khong giat luong giao dien."""

    def __init__(self, khoa: tuple, tep: Path, kich_thuoc: int):
        super().__init__()
        self.setAutoDelete(True)
        self._khoa = khoa
        self._tep = tep
        self._kich_thuoc = kich_thuoc
        self.tin_hieu = _TinHieuNapAnh()

    def run(self) -> None:
        img = QImage(str(self._tep))
        if img.isNull():
            self.tin_hieu.xong.emit(self._khoa, None)
            return
        img = cat_vuong_anh(img, self._kich_thuoc)
        self.tin_hieu.xong.emit(self._khoa, img)


def mau_chu_dao(pm: QPixmap | None) -> QColor | None:
    """Trich mau nhan chu dao tu anh bia va chuan hoa do sang cho nen toi."""
    if pm is None or pm.isNull():
        return None
    nho = pm.toImage().scaled(
        16, 16, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.FastTransformation
    )
    if nho.isNull():
        return None

    r_bao = g_bao = b_bao = n_bao = 0
    r_thuong = g_thuong = b_thuong = n_thuong = 0
    for y in range(nho.height()):
        for x in range(nho.width()):
            c = nho.pixelColor(x, y)
            if c.alpha() < 128:
                continue
            r, g, b = c.red(), c.green(), c.blue()
            mx, mn = max(r, g, b), min(r, g, b)
            if mx < 35 or mn > 235:
                continue
            r_thuong += r
            g_thuong += g
            b_thuong += b
            n_thuong += 1
            if mx - mn >= 24:
                r_bao += r
                g_bao += g
                b_bao += b
                n_bao += 1

    if n_bao > 0:
        goc = QColor(r_bao // n_bao, g_bao // n_bao, b_bao // n_bao)
    elif n_thuong > 0:
        goc = QColor(r_thuong // n_thuong, g_thuong // n_thuong, b_thuong // n_thuong)
    else:
        return None

    h, s, v, _ = goc.getHsvF()
    if h < 0.0:
        h = 0.62
    return QColor.fromHsvF(h, max(0.38, min(0.85, s)), max(0.68, min(0.94, v)))


def _tang_sac_do(mau: QColor, he_so_bao_hoa: float = 1.48) -> QColor:
    h, s, v, _ = mau.getHsvF()
    if h < 0.0:
        h = 0.62
    return QColor.fromHsvF(
        h,
        max(0.58, min(0.96, s * he_so_bao_hoa)),
        max(0.48, min(0.94, v * 1.12)),
    )


def _khoang_cach_hue(h1: float, h2: float) -> float:
    d = abs(h1 - h2)
    return min(d, 1.0 - d)


def bang_mau_anh_bia(
    pm: QPixmap | None, mau_mac_dinh: QColor | None = None
) -> tuple[QColor, QColor, QColor, QColor]:
    """Trich 4 dai mau tach biet ro net (theo cum sac 12 ngan) cho nen Apple Music Blur."""
    goc_fallback = mau_chu_dao(pm) if pm is not None else None
    if goc_fallback is None or not goc_fallback.isValid():
        goc_fallback = (
            QColor(mau_mac_dinh)
            if (mau_mac_dinh is not None and mau_mac_dinh.isValid())
            else QColor(MAU["nhan"])
        )
    h0, s0, v0, _ = goc_fallback.getHsvF()
    if h0 < 0.0:
        h0 = 0.62
    fallback_bo = tuple(
        QColor.fromHsvF(
            (h0 + lech_h) % 1.0,
            max(0.56, min(0.95, s0 + lech_s)),
            max(0.46, min(0.93, v0 + lech_v)),
        )
        for lech_h, lech_s, lech_v in (
            (0.0, 0.12, 0.06),
            (0.16, 0.10, 0.04),
            (-0.15, 0.08, -0.02),
            (0.32, 0.04, -0.10),
        )
    )
    if pm is None or pm.isNull():
        return fallback_bo

    nho = pm.toImage().scaled(
        28, 28, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.FastTransformation
    )
    if nho.isNull():
        return fallback_bo

    # Gom pixel theo 12 ngan sac do (moi ngan 30 do) co trong so theo do bao hoa^2 * do sang,
    # tranh viec cong trung binh RGB lam cac anh bia gan tong bi bet ve cung mot mau nau/xam.
    SO_NGAN = 12
    ngan_w = [0.0] * SO_NGAN
    ngan_r = [0.0] * SO_NGAN
    ngan_g = [0.0] * SO_NGAN
    ngan_b = [0.0] * SO_NGAN

    for y in range(nho.height()):
        for x in range(nho.width()):
            c = nho.pixelColor(x, y)
            if c.alpha() < 128:
                continue
            r, g, b = c.red(), c.green(), c.blue()
            mx, mn = max(r, g, b), min(r, g, b)
            if mx < 26 or mn > 242:
                continue
            hc, sc, vc, _ = c.getHsvF()
            if hc < 0.0 or sc < 0.10:
                continue
            # Uu tien manh cac mang mau co sac thai rieng cua tung bia.
            trong_so = (sc * sc + 0.04) * (0.35 + 0.65 * vc)
            idx = int(hc * SO_NGAN) % SO_NGAN
            ngan_w[idx] += trong_so
            ngan_r[idx] += r * trong_so
            ngan_g[idx] += g * trong_so
            ngan_b[idx] += b * trong_so

    ung_vien: list[tuple[float, QColor]] = []
    for i in range(SO_NGAN):
        w = ngan_w[i]
        if w > 0.0:
            mau = _tang_sac_do(
                QColor(int(ngan_r[i] / w), int(ngan_g[i] / w), int(ngan_b[i] / w))
            )
            ung_vien.append((w, mau))
    ung_vien.sort(key=lambda item: item[0], reverse=True)

    if not ung_vien:
        return fallback_bo

    ket_qua: list[QColor] = [ung_vien[0][1]]
    # Chon them toi da 3 cum mau cach biet ro tren vong mau (>= 40 do) de moi bai co dai mau rieng.
    for nguong_cach in (0.14, 0.11, 0.08):
        for _, mau in ung_vien[1:]:
            if len(ket_qua) >= 4:
                break
            hm = mau.getHsvF()[0]
            if all(_khoang_cach_hue(hm, da_co.getHsvF()[0]) >= nguong_cach for da_co in ket_qua):
                ket_qua.append(mau)
        if len(ket_qua) >= 4:
            break

    # Neu anh bia don sac (chi co 1-2 cum mau), mo rong nhip sac hai hoa rong hon de luon co tuong phan.
    h_chinh, s_chinh, v_chinh, _ = ket_qua[0].getHsvF()
    if h_chinh < 0.0:
        h_chinh = 0.62
    bu_lech = ((0.16, 0.06, 0.06), (-0.15, 0.04, -0.02), (0.30, -0.02, -0.10))
    idx_bu = 0
    while len(ket_qua) < 4:
        dh, ds, dv = bu_lech[idx_bu % len(bu_lech)]
        idx_bu += 1
        h_moi = (h_chinh + dh) % 1.0
        # Tranh trung hue voi cac mau da chon
        if any(_khoang_cach_hue(h_moi, c.getHsvF()[0]) < 0.08 for c in ket_qua):
            h_moi = (h_moi + 0.12) % 1.0
        ket_qua.append(
            QColor.fromHsvF(
                h_moi,
                max(0.54, min(0.95, s_chinh + ds)),
                max(0.42, min(0.93, v_chinh + dv)),
            )
        )

    # Bao dam mau chu dao (slot 0) noi bat nhat va cac dai mau khong bi dinh sat nhau.
    c0 = ket_qua[0]
    h0_c, s0_c, v0_c, _ = c0.getHsvF()
    ket_qua[0] = QColor.fromHsvF(
        h0_c if h0_c >= 0.0 else 0.62,
        max(0.64, min(0.98, s0_c * 1.08)),
        max(0.56, min(0.95, v0_c * 1.06)),
    )
    return (ket_qua[0], ket_qua[1], ket_qua[2], ket_qua[3])


def bo_goc_pixmap(pm: QPixmap, rong: int, cao: int, ban_kinh: float) -> QPixmap:
    """Cat giua va bo goc pixmap theo dung kich thuoc rong x cao, kem vien manh 1px.

    Vien manh 1px (chi tiet vo hinh kieu Apple/Linear) giup anh bia nen toi
    khong bi hoa tan vao nen cua ung dung.
    """
    scaled = pm.scaled(
        rong,
        cao,
        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        Qt.TransformationMode.SmoothTransformation,
    )
    x = max(0, (scaled.width() - rong) // 2)
    y = max(0, (scaled.height() - cao) // 2)
    cat = scaled.copy(x, y, rong, cao)

    ra = QPixmap(rong, cao)
    ra.fill(Qt.GlobalColor.transparent)
    p = QPainter(ra)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    duong = QPainterPath()
    duong.addRoundedRect(QRectF(0, 0, rong, cao), ban_kinh, ban_kinh)
    p.setClipPath(duong)
    p.drawPixmap(0, 0, cat)
    p.setClipping(False)
    vien = QColor(MAU["vien"])
    vien.setAlpha(150)
    p.setPen(QPen(vien, 1.0))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRoundedRect(QRectF(0.5, 0.5, rong - 1.0, cao - 1.0), ban_kinh, ban_kinh)
    p.end()
    return ra


class BoNhoDemAnhBia(QObject):
    """Giu QPixmap da nap trong bo nho (LRU co gioi han).

    Ly do phai co: delegate ve lai hang chuc lan moi giay khi cuon, doc dia
    trong paint() se giat thay ro. Co gioi han toi da de thu vien hang nghin
    bai khong phinh RAM vo han.
    """

    da_nap = Signal()

    def __init__(self, covers_dir: Path, toi_da: int = 256, parent=None):
        super().__init__(parent)
        self.covers_dir = Path(covers_dir)
        self.toi_da = max(1, int(toi_da))
        self._dem: OrderedDict[tuple, QPixmap] = OrderedDict()
        self._dang_nap: set[tuple] = set()
        self._khong_ton_tai: set[tuple] = set()

    def _luu(self, khoa: tuple, pm: QPixmap) -> QPixmap:
        self._dem[khoa] = pm
        while len(self._dem) > self.toi_da:
            self._dem.popitem(last=False)
        return pm

    def lay_bat_dong_bo(self, cover_path: str | None, kich_thuoc: int) -> QPixmap | None:
        """Tra ve pixmap neu da co trong cache, nguoc lai nap o nen roi bao da_nap."""
        if not cover_path:
            return None
        khoa = (cover_path, kich_thuoc)
        if khoa in self._dem:
            self._dem.move_to_end(khoa)
            return self._dem[khoa]
        if khoa in self._khong_ton_tai or khoa in self._dang_nap:
            return None

        tep = self.covers_dir / cover_path
        if not tep.exists():
            self._khong_ton_tai.add(khoa)
            return None

        self._dang_nap.add(khoa)
        tac_vu = _TacVuNapAnh(khoa, tep, kich_thuoc)
        tac_vu.tin_hieu.xong.connect(self._on_nap_anh_xong)
        QThreadPool.globalInstance().start(tac_vu)
        return None

    @Slot(object, object)
    def _on_nap_anh_xong(self, khoa: tuple, img: QImage | None) -> None:
        self._dang_nap.discard(khoa)
        if img is None or img.isNull():
            self._khong_ton_tai.add(khoa)
            return
        pm = QPixmap.fromImage(img)
        if pm.isNull():
            self._khong_ton_tai.add(khoa)
            return
        self._luu(khoa, pm)
        self.da_nap.emit()

    def lay(self, cover_path: str | None, kich_thuoc: int) -> QPixmap | None:
        if not cover_path:
            return None
        khoa = (cover_path, kich_thuoc)
        if khoa in self._dem:
            self._dem.move_to_end(khoa)
            return self._dem[khoa]

        tep = self.covers_dir / cover_path
        if not tep.exists():
            return None
        img = QImage(str(tep))
        if img.isNull():
            return None
        pm = QPixmap.fromImage(cat_vuong_anh(img, kich_thuoc))
        if pm.isNull():
            return None
        return self._luu(khoa, pm)

    def lay_bo_goc(
        self, cover_path: str | None, rong: int, cao: int, ban_kinh: float = 8.0
    ) -> QPixmap | None:
        if not cover_path:
            return None
        khoa = (cover_path, rong, cao, int(ban_kinh))
        if khoa in self._dem:
            self._dem.move_to_end(khoa)
            return self._dem[khoa]

        tep = self.covers_dir / cover_path
        if not tep.exists():
            return None
        img = QImage(str(tep))
        if img.isNull():
            return None
        pm = QPixmap.fromImage(_cat_vien_den_youtube(img))
        if pm.isNull():
            return None
        return self._luu(khoa, bo_goc_pixmap(pm, rong, cao, ban_kinh))
