"""Bang mau Dark/Light, mau nhan, thang chu va so do theo phong cach ytm-rs.

Thiet ke tong noi "toan bo mau sac dat trong mot file QSS duy nhat", nhung
QStyledItemDelegate tu ve bang QPainter khong doc duoc mau tu QSS. Nen nguon
duy nhat phai la file Python nay: delegate va widget tu ve doc thang tu MAU,
con QSS duoc sinh tu MAU qua style.py.
"""

from __future__ import annotations

import sys

BANG_NEN: dict[str, dict[str, str]] = {
    "toi": {
        "nen": "#100f15",
        "nen_phu": "#17151f",
        "nen_noi": "#211e2c",
        "nen_chon": "#2a2638",
        "vien": "#353047",
        "chu": "#f5f4f8",
        "chu_vua": "#b8b3c7",
        "chu_mo": "#8e88a1",
        "loi": "#f87171",
    },
    "sang": {
        "nen": "#f6f4f8",
        "nen_phu": "#efecf3",
        "nen_noi": "#ffffff",
        "nen_chon": "#e5e0ec",
        "vien": "#ddd7e6",
        "chu": "#16141a",
        "chu_vua": "#56525e",
        "chu_mo": "#6f6878",
        "loi": "#c81e1e",
    },
}

# Moi mau nhan co cap gia tri rieng cho nen toi va nen sang de bao dam
# ti so tuong phan WCAG AA (>= 4.5:1) tren ca nen_chon lan tren_nhan.
BO_MAU_NHAN: dict[str, dict[str, dict[str, str]]] = {
    "coral": {
        "toi": {
            "nhan": "#ff667a",
            "nhan_sang": "#ff8595",
            "nhan_toi": "#e5485d",
            "tren_nhan": "#100f15",
        },
        "sang": {
            "nhan": "#b8162e",
            "nhan_sang": "#d1223c",
            "nhan_toi": "#961024",
            "tren_nhan": "#ffffff",
        },
    },
    "cobalt": {
        "toi": {
            "nhan": "#7aa2f7",
            "nhan_sang": "#9ab8ff",
            "nhan_toi": "#5d87e6",
            "tren_nhan": "#0c0a0e",
        },
        "sang": {
            "nhan": "#1d4ed8",
            "nhan_sang": "#2563eb",
            "nhan_toi": "#1e40af",
            "tren_nhan": "#ffffff",
        },
    },
    "emerald": {
        "toi": {
            "nhan": "#34d399",
            "nhan_sang": "#6ee7b7",
            "nhan_toi": "#10b981",
            "tren_nhan": "#0c0a0e",
        },
        "sang": {
            "nhan": "#046c4e",
            "nhan_sang": "#057a55",
            "nhan_toi": "#03543f",
            "tren_nhan": "#ffffff",
        },
    },
    "amber": {
        "toi": {
            "nhan": "#fbbf24",
            "nhan_sang": "#fcd34d",
            "nhan_toi": "#f59e0b",
            "tren_nhan": "#0c0a0e",
        },
        "sang": {
            "nhan": "#9a4105",
            "nhan_sang": "#b45309",
            "nhan_toi": "#78350f",
            "tren_nhan": "#ffffff",
        },
    },
    "violet": {
        "toi": {
            "nhan": "#c084fc",
            "nhan_sang": "#d8b4fe",
            "nhan_toi": "#a855f7",
            "tren_nhan": "#0c0a0e",
        },
        "sang": {
            "nhan": "#7e22ce",
            "nhan_sang": "#9333ea",
            "nhan_toi": "#6b21a8",
            "tren_nhan": "#ffffff",
        },
    },
}

TEN_CHE_DO: dict[str, str] = {
    "he_thong": "Theo Windows",
    "toi": "Tối",
    "sang": "Sáng",
}

TEN_MAU_NHAN: dict[str, str] = {
    "coral": "Coral Red",
    "cobalt": "Cobalt Blue",
    "emerald": "Emerald",
    "amber": "Warm Amber",
    "violet": "Violet",
}

TEN_KIEU_NEN: dict[str, str] = {
    "mesh_dong": "Nền động (Apple Music)",
    "mica": "Kính Windows (Mica)",
    "tinh": "Nền tĩnh",
}

# Token be mat kinh ban trong suot (tach rieng de giu MAU thuan hex #rrggbb).
KINH: dict[str, dict[str, str]] = {
    "toi": {
        "kinh_thanh_tren": "rgba(14, 13, 21, 138)",
        "kinh_sidebar": "rgba(14, 13, 21, 122)",
        "kinh_thanh_duoi": "rgba(14, 13, 21, 168)",
        "kinh_thanh_duoi_dang_phat": "rgba(10, 9, 16, 86)",
        "kinh_the": "rgba(255, 255, 255, 16)",
        "kinh_the_hover": "rgba(255, 255, 255, 28)",
        "kinh_the_chon": "rgba(255, 255, 255, 40)",
        "vien_kinh": "rgba(255, 255, 255, 24)",
        "kinh_o_tim": "rgba(255, 255, 255, 18)",
    },
    "sang": {
        "kinh_thanh_tren": "rgba(250, 249, 253, 178)",
        "kinh_sidebar": "rgba(247, 246, 252, 162)",
        "kinh_thanh_duoi": "rgba(250, 249, 253, 198)",
        "kinh_thanh_duoi_dang_phat": "rgba(10, 9, 16, 92)",
        "kinh_the": "rgba(16, 15, 24, 12)",
        "kinh_the_hover": "rgba(16, 15, 24, 22)",
        "kinh_the_chon": "rgba(16, 15, 24, 34)",
        "vien_kinh": "rgba(16, 15, 24, 24)",
        "kinh_o_tim": "rgba(255, 255, 255, 195)",
    },
}

_ANH_XA_THEME_CU: dict[str, str] = {
    "obsidian": "cobalt",
    "violet": "violet",
    "emerald": "emerald",
    "amber": "amber",
    "rose": "coral",
}


def _ghep_bang_mau(che_do: str, mau_nhan: str) -> dict[str, str]:
    nen = BANG_NEN.get(che_do, BANG_NEN["toi"])
    nhan = BO_MAU_NHAN.get(mau_nhan, BO_MAU_NHAN["coral"]).get(
        che_do, BO_MAU_NHAN["coral"]["toi"]
    )
    ket_qua = dict(nen)
    ket_qua.update(nhan)
    return ket_qua


THEMES: dict[str, dict[str, str]] = {
    "dark_coral": _ghep_bang_mau("toi", "coral"),
    "light_coral": _ghep_bang_mau("sang", "coral"),
    "obsidian": _ghep_bang_mau("toi", "cobalt"),
    "violet": _ghep_bang_mau("toi", "violet"),
    "emerald": _ghep_bang_mau("toi", "emerald"),
    "amber": _ghep_bang_mau("toi", "amber"),
    "rose": _ghep_bang_mau("toi", "coral"),
}

TEN_THEME: dict[str, str] = {
    "dark_coral": "ytm-rs Dark",
    "light_coral": "ytm-rs Light",
    "obsidian": "Obsidian Blue",
    "violet": "Midnight Violet",
    "emerald": "Emerald Studio",
    "amber": "Warm Vinyl",
    "rose": "Coral Red",
}

_MAC_DINH_MAU = dict(THEMES["dark_coral"])
MAU: dict[str, str] = dict(_MAC_DINH_MAU)
_THEME_HIEN_TAI = "dark_coral"
_CHE_DO_HIEN_TAI = "toi"
_MAU_NHAN_HIEN_TAI = "coral"


def che_do_windows() -> str:
    """Doc che do Dark/Light ung dung cua Windows 10/11 (fallback ve toi)."""
    if sys.platform != "win32":
        return "toi"
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
        ) as key:
            gia_tri, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
            return "sang" if int(gia_tri) == 1 else "toi"
    except Exception:
        return "toi"


def giai_ma_che_do(che_do_mau: str | None) -> str:
    if che_do_mau == "sang":
        return "sang"
    if che_do_mau == "toi":
        return "toi"
    return che_do_windows()


def anh_xa_cau_hinh_mau(config: dict) -> tuple[str, str]:
    """Lay (che_do_mau, mau_nhan) tu config, tu dong nang cap khoa theme cu."""
    che_do = config.get("che_do_mau")
    if che_do not in TEN_CHE_DO:
        che_do = "he_thong"

    mau_nhan = config.get("mau_nhan")
    if mau_nhan not in BO_MAU_NHAN:
        theme_cu = config.get("theme", "")
        mau_nhan = _ANH_XA_THEME_CU.get(theme_cu, "coral")
    return che_do, mau_nhan


def theme_hien_tai() -> str:
    return _THEME_HIEN_TAI


def che_do_hien_tai() -> str:
    return _CHE_DO_HIEN_TAI


def la_nen_sang() -> bool:
    return _CHE_DO_HIEN_TAI == "sang"


def mau_nhan_hien_tai() -> str:
    return _MAU_NHAN_HIEN_TAI


def kinh_hien_tai() -> dict[str, str]:
    return KINH.get(_CHE_DO_HIEN_TAI, KINH["toi"])


def anh_xa_kieu_nen(config: dict) -> str:
    kieu = config.get("kieu_nen")
    return kieu if kieu in TEN_KIEU_NEN else "mesh_dong"


def ap_dung_theme(
    ten: str = "dark_coral",
    mau_dong: tuple[str, str, str] | None = None,
    che_do_mau: str | None = None,
    mau_nhan: str | None = None,
) -> str:
    """Cap nhat bang MAU tai cho theo che do sang/toi va mau nhan.

    Cap nhat tai cho de moi module da `from theme import MAU` deu thay ngay
    gia tri moi ma khong can nap lai module.
    """
    global _THEME_HIEN_TAI, _CHE_DO_HIEN_TAI, _MAU_NHAN_HIEN_TAI

    if che_do_mau is not None or mau_nhan is not None:
        che_do_thuc = giai_ma_che_do(che_do_mau or "he_thong")
        nhan_thuc = mau_nhan if mau_nhan in BO_MAU_NHAN else "coral"
        _CHE_DO_HIEN_TAI = che_do_thuc
        _MAU_NHAN_HIEN_TAI = nhan_thuc
        khoa = f"{'light' if che_do_thuc == 'sang' else 'dark'}_{nhan_thuc}"
        _THEME_HIEN_TAI = khoa if khoa in THEMES else ten
        MAU.update(_ghep_bang_mau(che_do_thuc, nhan_thuc))
    else:
        khoa = ten if ten in THEMES else "dark_coral"
        _THEME_HIEN_TAI = khoa
        _CHE_DO_HIEN_TAI = "sang" if khoa.startswith("light_") else "toi"
        if khoa in _ANH_XA_THEME_CU:
            _MAU_NHAN_HIEN_TAI = _ANH_XA_THEME_CU[khoa]
        elif "_" in khoa:
            _MAU_NHAN_HIEN_TAI = khoa.split("_", 1)[1]
        else:
            _MAU_NHAN_HIEN_TAI = "coral"
        MAU.update(THEMES[khoa])

    if mau_dong is not None:
        nhan, nhan_sang, nhan_toi = mau_dong
        MAU["nhan"] = nhan
        MAU["nhan_sang"] = nhan_sang
        MAU["nhan_toi"] = nhan_toi
        MAU["tren_nhan"] = "#ffffff" if _CHE_DO_HIEN_TAI == "sang" else "#0c0a0e"
    return _THEME_HIEN_TAI


# Thang chu co phan cap ro rang giua tieu de, dong chinh, chu phu va so lieu.
CO_CHU = {
    "lon": 20,
    "vua": 14,
    "thuong": 13,
    "nho": 12,
    "rat_nho": 10,
}

SO_DO = {
    "titlebar_cao": 52,
    "sidebar_rong": 224,
    "sidebar_thu_gon": 64,
    "dong_cao": 56,
    "bia_nho": 42,
    "bia_lon": 48,
    "thanh_duoi_cao": 76,
    "bo_goc": 8,
    "bo_goc_bia": 6,
    "bo_goc_nut": 18,
    "le_nho": 8,
    "le": 12,
    "le_lon": 20,
}
