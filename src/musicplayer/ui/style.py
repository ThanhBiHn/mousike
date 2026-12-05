from musicplayer.ui.icons import ho_font_qss
from musicplayer.ui.theme import CO_CHU, MAU, SO_DO, kinh_hien_tai

_MAU_QSS = """
QWidget {{
    background-color: transparent;
    color: {chu};
    font-family: "Segoe UI", sans-serif;
    font-size: {thuong}px;
}}

QWidget#khung_trung_tam {{
    background-color: transparent;
}}

QWidget#thanh_tren {{
    background-color: {kinh_thanh_tren};
    border-bottom: 1px solid {vien_kinh};
}}

QWidget#thanh_tren[dang_phat="true"] {{
    background-color: transparent;
    border-bottom: none;
}}

QWidget#sidebar {{
    background-color: {kinh_sidebar};
    border: none;
    border-right: 1px solid {vien_kinh};
}}

QScrollArea, QScrollArea#khung_cuon_sidebar, QWidget#noi_dung_sidebar, QWidget#khung_cuon_ben_trong {{
    background-color: transparent;
    border: none;
}}

QFrame#duong_ke_ngang {{
    background-color: {vien};
    border: none;
    min-height: 1px;
    max-height: 1px;
}}

QLabel {{
    background-color: transparent;
}}

QWidget#hop_trong, QStackedWidget#hop_trong {{
    background-color: transparent;
    border: none;
}}

QLabel#ten_app {{
    font-size: {lon}px;
    font-weight: 700;
    color: {chu};
}}

QLabel#tieu_de_trang {{
    font-size: 22px;
    font-weight: 700;
    color: {chu};
}}

QLabel#thong_ke_trang {{
    font-size: {nho}px;
    color: {chu_mo};
}}

QLabel#tieu_de_nhom_sidebar {{
    font-size: {nho}px;
    font-weight: 600;
    color: {chu_vua};
}}

QLabel#tieu_de_nhom_cai_dat {{
    font-size: {vua}px;
    font-weight: 700;
    color: {chu};
}}

QPushButton#nut_tab_chinh {{
    background-color: transparent;
    border: 1px solid transparent;
    color: {chu_vua};
    font-size: {thuong}px;
    font-weight: 500;
    padding: 5px 12px;
    border-radius: 14px;
    outline: none;
}}

QPushButton#nut_tab_chinh:hover {{
    background-color: {kinh_the_hover};
    color: {chu};
}}

QPushButton#nut_tab_chinh:checked {{
    background-color: {kinh_the_chon};
    border: 1px solid {vien_kinh};
    color: {chu};
    font-weight: 600;
}}

QPushButton#nut_tab_chinh[dang_phat="true"] {{
    color: rgba(255, 255, 255, 200);
}}

QPushButton#nut_tab_chinh[dang_phat="true"]:hover {{
    background-color: rgba(255, 255, 255, 28);
    color: rgba(255, 255, 255, 255);
}}

QPushButton#nut_tab_chinh[dang_phat="true"]:checked {{
    background-color: rgba(255, 255, 255, 44);
    border: 1px solid rgba(255, 255, 255, 50);
    color: rgba(255, 255, 255, 255);
}}

QPushButton#nut_tab_chinh:focus {{
    border: 2px solid {nhan};
}}

QPushButton#nut_tab_np {{
    background-color: rgba(255, 255, 255, 20);
    border: 1px solid rgba(255, 255, 255, 32);
    color: rgba(255, 255, 255, 195);
    font-size: {nho}px;
    font-weight: 500;
    padding: 4px 12px;
    border-radius: 13px;
    outline: none;
}}

QPushButton#nut_tab_np:hover {{
    background-color: rgba(255, 255, 255, 36);
    color: rgba(255, 255, 255, 255);
}}

QPushButton#nut_tab_np:checked {{
    background-color: rgba(255, 255, 255, 52);
    border: 1px solid rgba(255, 255, 255, 76);
    color: rgba(255, 255, 255, 255);
    font-weight: 600;
}}

QPushButton#nut_tab_np:focus {{
    border: 2px solid {nhan};
}}

QPushButton#muc_sidebar, QPushButton#muc_playlist {{
    background-color: transparent;
    border: 2px solid transparent;
    color: {chu_vua};
    text-align: left;
    border-radius: {bo_goc}px;
    outline: none;
}}

QPushButton#muc_sidebar:hover, QPushButton#muc_playlist:hover {{
    background-color: {kinh_the_hover};
    color: {chu};
}}

QPushButton#muc_sidebar:checked, QPushButton#muc_playlist:checked {{
    background-color: {kinh_the_chon};
    color: {chu};
    font-weight: 600;
}}

QPushButton#muc_sidebar:focus, QPushButton#muc_playlist:focus {{
    border: 2px solid {nhan};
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
    border: 2px solid {nhan};
    background-color: {nen_phu};
}}

QLineEdit#o_tim_pill {{
    background-color: {kinh_o_tim};
    border: 1px solid {vien_kinh};
    border-radius: {bo_goc_nut}px;
    padding: 5px 14px;
    color: {chu};
}}

QLineEdit#o_tim_pill:hover {{
    border: 1px solid {chu_mo};
}}

QLineEdit#o_tim_pill:focus {{
    border: 2px solid {nhan};
    background-color: {nen};
}}

QWidget#khung_trung_tam {{
    background-color: transparent;
}}

QListView {{
    background-color: transparent;
    border: none;
    outline: none;
}}

QWidget#khung_phu {{
    background-color: {kinh_sidebar};
    border-left: 1px solid {vien_kinh};
}}

QListWidget#danh_sach_phu {{
    background-color: transparent;
    border: none;
    outline: none;
}}

QListWidget#danh_sach_phu::item {{
    padding: 6px 8px;
    border-radius: {bo_goc}px;
}}

QListWidget#danh_sach_phu::item:hover {{
    background-color: {nen_noi};
}}

QListWidget#danh_sach_phu::item:selected {{
    background-color: {nen_chon};
    color: {nhan_sang};
}}

QPushButton#nut_pill_loc {{
    background-color: {kinh_the};
    border: 1px solid {vien_kinh};
    color: {chu_vua};
    font-size: {nho}px;
    min-height: 18px;
    padding: 5px 14px;
    border-radius: 15px;
    outline: none;
}}

QPushButton#nut_pill_loc:hover {{
    background-color: {kinh_the_hover};
    color: {chu};
    border: 1px solid {chu_mo};
}}

QPushButton#nut_pill_loc:checked {{
    background-color: {chu};
    border: 1px solid {chu};
    color: {nen};
    font-weight: 600;
}}

QPushButton#nut_pill_loc:focus {{
    border: 2px solid {nhan};
}}

QWidget#thanh_duoi {{
    background-color: {kinh_thanh_duoi};
    border-top: 1px solid {vien_kinh};
}}

QWidget#thanh_duoi[dang_phat="true"] {{
    background-color: {kinh_thanh_duoi_dang_phat};
    border-top: 1px solid rgba(255, 255, 255, 26);
}}

QWidget#thanh_duoi[dang_phat="true"] QLabel {{
    color: rgba(248, 247, 252, 245);
}}

QWidget#thanh_duoi[dang_phat="true"] QLabel#chu_vua,
QWidget#thanh_duoi[dang_phat="true"] QLabel#chu_mo {{
    color: rgba(255, 255, 255, 178);
}}

QWidget#thanh_duoi[dang_phat="true"] QPushButton#nut_loc_nho {{
    background-color: rgba(255, 255, 255, 20);
    border: 1px solid rgba(255, 255, 255, 32);
    color: rgba(248, 247, 252, 235);
}}

QWidget#thanh_duoi[dang_phat="true"] QPushButton#nut_loc_nho:hover {{
    background-color: rgba(255, 255, 255, 36);
}}

QWidget#thanh_tren[dang_phat="true"] QPushButton#nut_cua_so:hover {{
    background-color: rgba(255, 255, 255, 32);
}}

QPushButton {{
    background-color: {nen_noi};
    border: 1px solid {vien};
    color: {chu};
    padding: 7px {le}px;
    border-radius: {bo_goc}px;
    outline: none;
}}

QPushButton:hover {{
    background-color: {nen_chon};
    border: 1px solid {chu_mo};
}}

QPushButton:focus {{
    border: 2px solid {nhan};
}}

QPushButton:disabled {{
    color: {chu_mo};
    border: 1px solid {nen_noi};
}}

QPushButton#nut_chinh {{
    background-color: {nhan};
    border: 2px solid transparent;
    color: {tren_nhan};
    font-weight: 600;
    min-height: 20px;
    border-radius: {bo_goc_nut}px;
    padding: 6px {le_lon}px;
}}

QPushButton#nut_chinh:hover {{
    background-color: {nhan_sang};
}}

QPushButton#nut_chinh:pressed {{
    background-color: {nhan_toi};
}}

QPushButton#nut_chinh:focus {{
    border: 2px solid {chu};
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
    border: 2px solid transparent;
    color: {chu_vua};
    padding: 0;
    border-radius: 15px;
    outline: none;
}}

QLabel#nhan_icon {{
    color: {chu_vua};
}}

QPushButton#nut_phang:hover {{
    background-color: {kinh_the_hover};
    color: {chu};
}}

QPushButton#nut_phang:checked {{
    background-color: {kinh_the_chon};
    color: {nhan};
}}

QPushButton#nut_phang:focus {{
    border: 2px solid {nhan};
}}

QPushButton#nut_phat {{
    background-color: {chu};
    border: 2px solid transparent;
    color: {nen};
    padding: 0;
    border-radius: 19px;
    outline: none;
}}

QPushButton#nut_phat:hover {{
    background-color: {nhan};
    color: {tren_nhan};
}}

QPushButton#nut_phat:pressed {{
    background-color: {nhan_toi};
    color: {tren_nhan};
}}

QPushButton#nut_phat:focus {{
    border: 2px solid {nhan};
}}

QPushButton#nut_cua_so, QPushButton#nut_dong_cua_so {{
    background-color: transparent;
    border: 1px solid transparent;
    color: {chu_vua};
    border-radius: 6px;
    padding: 0;
    outline: none;
}}

QPushButton#nut_cua_so:hover {{
    background-color: {kinh_the_hover};
    color: {chu};
}}

QPushButton#nut_dong_cua_so:hover {{
    background-color: {loi};
    color: {nen};
}}

QPushButton#nut_cua_so:focus, QPushButton#nut_dong_cua_so:focus {{
    border: 2px solid {nhan};
}}

QWidget#the_nghe_nhanh, QPushButton#the_nghe_nhanh {{
    background-color: {kinh_the};
    border: 1px solid {vien_kinh};
    border-radius: 10px;
    padding: 0;
    text-align: left;
}}

QWidget#the_nghe_nhanh:hover, QPushButton#the_nghe_nhanh:hover {{
    background-color: {kinh_the_hover};
    border: 1px solid {vien_kinh};
}}

QPushButton#the_nghe_nhanh:focus {{
    border: 2px solid {nhan};
}}

QWidget#toast_card {{
    background-color: {nen_noi};
    border: 1px solid {vien};
    border-radius: {bo_goc}px;
}}

QLabel#tieu_de_nhom {{
    color: {chu};
    font-size: {vua}px;
    font-weight: 700;
}}

QLabel#duong_dan {{
    color: {chu_vua};
    font-size: {nho}px;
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
    background-color: {kinh_the};
    border: 1px solid {vien_kinh};
    color: {chu_vua};
    font-size: {nho}px;
    padding: 4px 10px;
    border-radius: {bo_goc}px;
    outline: none;
}}

QPushButton#nut_loc_nho:hover {{
    background-color: {kinh_the_hover};
    color: {chu};
    border: 1px solid {chu_mo};
}}

QPushButton#nut_loc_nho:checked {{
    background-color: {nen_chon};
    border: 1px solid {nhan};
    color: {chu};
    font-weight: 600;
}}

QPushButton#nut_loc_nho:focus {{
    border: 2px solid {nhan};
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

QComboBox:focus {{
    border: 2px solid {nhan};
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

QDialog {{
    background-color: {nen};
    color: {chu};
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

    Moi ma mau trong QSS deu den tu MAU va KINH, nen doi mau o theme.py la doi
    ca widget lan delegate.
    """
    return _MAU_QSS.format(
        **MAU, **kinh_hien_tai(), **SO_DO, **CO_CHU, ho_icon=ho_font_qss()
    )
