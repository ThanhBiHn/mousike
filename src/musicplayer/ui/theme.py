"""Bang mau, thang chu va so do. Nguon duy nhat.

Thiet ke tong noi "toan bo mau sac dat trong mot file QSS duy nhat", nhung
QStyledItemDelegate tu ve bang QPainter khong doc duoc mau tu QSS. Lam dung
nguyen van se thanh: chinh mau trong QSS ma danh sach bai khong doi mau.

Nen nguon duy nhat phai la file Python nay, con QSS thi sinh ra tu no.
Delegate doc thang tu day, widget khac an QSS - ca hai cung mot nguon.
"""

MAU = {
    "nen": "#0f0d0a",
    "nen_phu": "#171410",
    "nen_noi": "#211d17",
    "nen_chon": "#2b261e",
    "vien": "#2b2620",
    "chu": "#f6f3ee",
    "chu_vua": "#b4a999",
    "chu_mo": "#7a7167",
    "nhan": "#f5a524",
    "nhan_sang": "#ffbe4d",
    "nhan_toi": "#d98c10",
    "tren_nhan": "#2a1a00",
    "loi": "#f0616d",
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
