from musicplayer.ui.icons import ho_font_qss
from musicplayer.ui.theme import CO_CHU, MAU, SO_DO

_MAU_QSS = """
QWidget {{
    background-color: {nen};
    color: {chu};
    font-family: "Segoe UI", sans-serif;
    font-size: {thuong}px;
}}

QWidget#sidebar {{
    background-color: {nen_phu};
    border: none;
    border-right: 1px solid {vien};
}}

QLabel {{
    /* Luat QWidget o tren dat background-color cho MOI widget, ke ca QLabel.
       Nhan con ben trong mot nut se to nen `nen` de len nen cua nut va hien ra
       thanh mot o toi hinh chu nhat. Da do that o muc thanh ben dang chon. */
    background-color: transparent;
}}

QLabel#ten_app {{
    font-size: {lon}px;
    font-weight: 700;
    letter-spacing: 0.3px;
    color: {chu};
}}

QLabel#tieu_de_trang {{
    font-size: 18px;
    font-weight: 700;
    color: {chu};
}}

QLabel#thong_ke_trang {{
    font-size: {nho}px;
    color: {chu_mo};
}}

QPushButton#muc_sidebar {{
    background-color: transparent;
    border: none;
    color: {chu_vua};
    text-align: left;
    border-radius: {bo_goc}px;
    outline: none;
}}

QPushButton#muc_sidebar:hover {{
    background-color: {nen_noi};
    color: {chu};
}}

QPushButton#muc_sidebar:checked {{
    background-color: {nen_chon};
    color: {nhan};
    font-weight: 600;
}}

QLabel#badge_tai {{
    background-color: {nhan};
    color: {tren_nhan};
    font-size: {rat_nho}px;
    font-weight: 700;
    min-width: 18px;
    border-radius: 9px;
    padding: 0 5px;
}}

QLabel#badge_tai_loi {{
    background-color: {loi};
    color: {nen};
    font-size: {rat_nho}px;
    font-weight: 700;
    min-width: 18px;
    border-radius: 9px;
    padding: 0 5px;
}}

QWidget#the_dang_phat {{
    background-color: {nen_noi};
    border: 1px solid {vien};
    /* Bo goc dong tam: 14px ngoai - 8px padding = 6px bo goc anh bia ben trong. */
    border-radius: 14px;
}}

QLabel#nhan_dang_phat_nho {{
    color: {nhan};
    font-size: {rat_nho}px;
    font-weight: 700;
    letter-spacing: 0.8px;
}}

QLabel#ten_dang_phat_nho {{
    color: {chu};
    font-size: {thuong}px;
    font-weight: 600;
}}

QLabel#nghe_si_dang_phat_nho {{
    color: {chu_vua};
    font-size: {nho}px;
}}

QLineEdit {{
    background-color: {nen_noi};
    border: 1px solid {vien};
    border-radius: {bo_goc}px;
    padding: 7px {le}px;
    color: {chu};
    selection-background-color: {nhan};
    selection-color: {tren_nhan};
}}

QLineEdit:hover {{
    border: 1px solid {chu_mo};
}}

QLineEdit:focus {{
    border: 1px solid {nhan};
    background-color: {nen_phu};
}}

QListView {{
    background-color: {nen};
    border: none;
    outline: none;
}}

QWidget#thanh_duoi {{
    background-color: {nen_phu};
    border-top: 1px solid {vien};
}}

QPushButton {{
    background-color: {nen_noi};
    border: 1px solid {vien};
    color: {chu};
    padding: 7px {le}px;
    border-radius: {bo_goc}px;
}}

QPushButton:hover {{
    background-color: {nen_chon};
    border: 1px solid {chu_mo};
}}

QPushButton:disabled {{
    color: {chu_mo};
    border: 1px solid {nen_noi};
}}

QPushButton#nut_chinh {{
    background-color: {nhan};
    border: none;
    color: {tren_nhan};
    font-weight: 600;
    min-height: 20px;
    border-radius: 17px;
    padding: 7px {le_lon}px;
}}

QPushButton#nut_chinh:hover {{
    background-color: {nhan_sang};
}}

QPushButton#nut_chinh:pressed {{
    background-color: {nhan_toi};
}}

QPushButton#nut_chinh:disabled {{
    background-color: {nen_chon};
    color: {chu_mo};
}}

QPushButton#nut_phang, QPushButton#nut_phat, QLabel#nhan_icon {{
    font-family: {ho_icon};
}}

QPushButton#nut_phang {{
    background-color: transparent;
    border: none;
    color: {chu_vua};
    padding: 0;
    border-radius: 15px;
}}

QLabel#nhan_icon {{
    color: {chu_vua};
}}

QPushButton#nut_phang:hover {{
    background-color: {nen_noi};
    color: {chu};
}}

QPushButton#nut_phang:checked {{
    background-color: {nen_chon};
    color: {nhan};
}}

QPushButton#nut_phat {{
    background-color: {nhan};
    border: none;
    color: {tren_nhan};
    /* padding: 0 la bat buoc. QSS ap max-width len vung NOI DUNG chu khong
       len widget, nen padding cua luat QPushButton chung cong them vao: da do
       that, nut ra 62x52 thay vi 38x38 va bo goc 19px thanh hinh chu nhat. */
    padding: 0;
    border-radius: 19px;
}}

QPushButton#nut_phat:hover {{
    background-color: {nhan_sang};
}}

QPushButton#nut_phat:pressed {{
    background-color: {nhan_toi};
}}

QSlider::groove:horizontal {{
    height: 4px;
    background: {nen_chon};
    border-radius: 2px;
}}

QSlider::sub-page:horizontal {{
    background: {nhan};
    border-radius: 2px;
}}

QSlider::handle:horizontal {{
    background: {chu};
    width: 11px;
    height: 11px;
    margin: -4px 0;
    border-radius: 5px;
}}

QSlider::handle:horizontal:hover {{
    background: {nhan_sang};
}}

QLabel#tieu_de_nhom {{
    color: {chu_mo};
    font-size: {nho}px;
    font-weight: 700;
    letter-spacing: 0.8px;
}}

QLabel#duong_dan {{
    color: {chu_vua};
    font-size: {nho}px;
}}

QWidget#the_nhom {{
    background-color: {nen_phu};
    border: 1px solid {vien};
    border-radius: 12px;
}}

QCheckBox {{
    color: {chu};
    spacing: {le_nho}px;
    background-color: transparent;
}}

QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border-radius: 4px;
    border: 1px solid {vien};
    background-color: {nen_noi};
}}

QCheckBox::indicator:checked {{
    background-color: {nhan};
    border: 1px solid {nhan};
}}

QCheckBox::indicator:hover {{
    border: 1px solid {nhan_sang};
}}

QLabel#chu_mo {{
    color: {chu_mo};
    font-size: {nho}px;
}}

QLabel#chu_vua {{
    color: {chu_vua};
    font-size: {nho}px;
}}

QLabel#chu_loi {{
    color: {loi};
}}

QLabel#rong_tieu_de {{
    color: {chu};
    font-size: {vua}px;
    font-weight: 600;
}}

QMenu {{
    background-color: {nen_noi};
    border: 1px solid {vien};
    /* Bo goc dong tam: 10px ngoai - 4px padding = 6px bo goc tung muc. */
    border-radius: 10px;
    padding: 4px;
}}

QMenu::item {{
    color: {chu};
    padding: 7px {le}px;
    border-radius: 6px;
}}

QMenu::item:selected {{
    background-color: {nen_chon};
    color: {nhan};
}}

QMenu::separator {{
    height: 1px;
    background-color: {vien};
    margin: 4px 8px;
}}

QPushButton#nut_loc_nho {{
    background-color: {nen_noi};
    border: 1px solid {vien};
    color: {chu_vua};
    font-size: {nho}px;
    padding: 4px 10px;
    border-radius: {bo_goc}px;
}}

QPushButton#nut_loc_nho:hover {{
    background-color: {nen_chon};
    color: {chu};
    border: 1px solid {chu_mo};
}}

QPushButton#nut_loc_nho:checked {{
    background-color: {nen_chon};
    border: 1px solid {nhan};
    color: {nhan};
    font-weight: 600;
}}

QComboBox {{
    background-color: {nen_noi};
    border: 1px solid {vien};
    border-radius: {bo_goc}px;
    padding: 4px 10px;
    color: {chu_vua};
    font-size: {nho}px;
}}

QComboBox:hover {{
    border: 1px solid {chu_mo};
    color: {chu};
}}

QComboBox::drop-down {{
    border: none;
    width: 18px;
}}

QComboBox QAbstractItemView {{
    background-color: {nen_noi};
    border: 1px solid {vien};
    border-radius: {bo_goc}px;
    color: {chu};
    selection-background-color: {nen_chon};
    selection-color: {nhan};
    outline: none;
    padding: 4px;
}}

QScrollBar:vertical {{
    background: transparent;
    width: 8px;
    margin: 2px 0;
}}

QScrollBar::handle:vertical {{
    background: {nen_chon};
    border-radius: 4px;
    min-height: 32px;
}}

QScrollBar::handle:vertical:hover {{
    background: {chu_mo};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}

QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: transparent;
}}
"""


def sinh_qss() -> str:
    """Sinh chuoi QSS tu theme.py.

    Moi ma mau trong QSS deu den tu MAU, nen doi mau o theme.py la doi ca
    widget lan delegate.
    """
    return _MAU_QSS.format(**MAU, **SO_DO, **CO_CHU, ho_icon=ho_font_qss())
