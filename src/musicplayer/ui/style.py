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
    font-weight: 600;
    color: {chu};
}}

QPushButton#muc_sidebar {{
    background-color: transparent;
    /* Vien trai trong suot khi khong chon: giu nguyen be rong de chu khong
       nhay sang phai mot chut luc doi muc. */
    border: none;
    border-left: 3px solid transparent;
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
    border-left: 3px solid {nhan};
    color: {nhan};
    font-weight: 600;
}}

QLineEdit {{
    background-color: {nen_noi};
    border: 1px solid {nen_noi};
    border-radius: {bo_goc}px;
    padding: 8px {le}px;
    color: {chu};
    selection-background-color: {nhan};
    selection-color: {tren_nhan};
}}

QLineEdit:focus {{
    border: 1px solid {nhan};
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
    border: none;
    color: {chu};
    padding: 7px {le}px;
    border-radius: {bo_goc}px;
}}

QPushButton:hover {{
    background-color: {nen_chon};
}}

QPushButton:disabled {{
    color: {chu_mo};
}}

QPushButton#nut_chinh {{
    background-color: {nhan};
    color: {tren_nhan};
    font-weight: 600;
    border-radius: {bo_goc_nut}px;
    padding: 8px {le_lon}px;
}}

QPushButton#nut_chinh:hover {{
    background-color: {nhan_sang};
}}

QPushButton#nut_chinh:pressed {{
    background-color: {nhan_toi};
}}

QPushButton#nut_phang, QPushButton#nut_phat, QLabel#nhan_icon {{
    font-family: {ho_icon};
}}

QPushButton#nut_phang {{
    background-color: transparent;
    color: {chu_vua};
    padding: 6px;
}}

QLabel#nhan_icon {{
    color: {chu_vua};
}}

QPushButton#nut_phang:hover {{
    background-color: {nen_noi};
    color: {chu};
}}

QPushButton#nut_phang:checked {{
    color: {nhan};
}}

QPushButton#nut_phat {{
    background-color: {nhan};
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
    width: 10px;
    margin: -4px 0;
    border-radius: 5px;
}}

QLabel#tieu_de_nhom {{
    color: {chu_mo};
    font-size: {nho}px;
    font-weight: 600;
}}

QLabel#duong_dan {{
    color: {chu_vua};
    font-size: {nho}px;
}}

QWidget#the_nhom {{
    background-color: {nen_phu};
    border: 1px solid {vien};
    border-radius: {bo_goc}px;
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
    border-radius: {bo_goc}px;
    padding: {le_nho}px;
}}

QMenu::item {{
    color: {chu};
    padding: 7px {le}px;
    border-radius: 4px;
}}

QMenu::item:selected {{
    background-color: {nen_chon};
    color: {nhan};
}}

QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 0;
}}

QScrollBar::handle:vertical {{
    background: {nen_chon};
    border-radius: 5px;
    min-height: 30px;
}}

QScrollBar::handle:vertical:hover {{
    background: {vien};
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
