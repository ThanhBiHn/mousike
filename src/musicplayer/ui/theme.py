"""Bang mau, thang chu va so do. Nguon duy nhat.

Thiet ke tong noi "toan bo mau sac dat trong mot file QSS duy nhat", nhung
QStyledItemDelegate tu ve bang QPainter khong doc duoc mau tu QSS. Lam dung
nguyen van se thanh: chinh mau trong QSS ma danh sach bai khong doi mau.

Nen nguon duy nhat phai la file Python nay, con QSS thi sinh ra tu no.
Delegate doc thang tu day, widget khac an QSS - ca hai cung mot nguon.
"""

MAU = {
    "nen": "#0a0a0c",
    "nen_phu": "#101014",
    "nen_noi": "#18181e",
    "nen_chon": "#23232c",
    "vien": "#292933",
    "chu": "#f4f4f6",
    "chu_vua": "#a0a0b0",
    "chu_mo": "#727282",
    "nhan": "#7aa2f7",
    "nhan_sang": "#9ab8ff",
    "nhan_toi": "#5d87e6",
    "tren_nhan": "#091122",
    "loi": "#f87171",
}

# Thang chu. Truoc ban nay toan app chi co dung mot co 13px, va phan biet duy
# nhat la mau mo - do la ly do goc khien moi thu trong phang nhu nhau.
CO_CHU = {
    "lon": 15,
    "vua": 13,
    "thuong": 12,
    "nho": 11,
    "rat_nho": 9,
}

SO_DO = {
    "sidebar_rong": 200,
    "dong_cao": 58,
    "bia_nho": 44,
    "bia_lon": 56,
    "thanh_duoi_cao": 84,
    "bo_goc": 8,
    "bo_goc_bia": 6,
    "bo_goc_nut": 19,
    "le_nho": 8,
    "le": 12,
    "le_lon": 20,
}
