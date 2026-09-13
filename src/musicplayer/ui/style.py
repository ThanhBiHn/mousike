from musicplayer.ui.theme import MAU, SO_DO

_MAU_QSS = """
QWidget {{
    background-color: {nen};
    color: {chu};
    font-family: "Segoe UI", sans-serif;
    font-size: 13px;
}}

QListWidget#sidebar {{
    background-color: {nen_phu};
    border: none;
    border-right: 1px solid {vien};
    outline: none;
}}

QListWidget#sidebar::item {{
    padding: 8px {le}px;
    border-radius: {bo_goc}px;
}}

QListWidget#sidebar::item:selected {{
    background-color: {nen_chon};
    color: {nhan};
}}

QLineEdit {{
    background-color: {nen_phu};
    border: 1px solid {vien};
    border-radius: {bo_goc}px;
    padding: 6px {le}px;
    color: {chu};
}}

QLineEdit:focus {{
    border: 1px solid {nhan};
}}

QListView#danh_sach_bai {{
    background-color: {nen};
    border: none;
    outline: none;
}}

QWidget#thanh_duoi {{
    background-color: {nen_phu};
    border-top: 1px solid {vien};
}}

QPushButton {{
    background-color: transparent;
    border: none;
    color: {chu};
    padding: 6px;
    border-radius: {bo_goc}px;
}}

QPushButton:hover {{
    background-color: {nen_chon};
}}

QPushButton#nut_phat {{
    background-color: {nhan};
    color: {nen};
    font-weight: bold;
    border-radius: 16px;
    min-width: 32px;
    min-height: 32px;
}}

QPushButton:checked {{
    color: {nhan};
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

QLabel#chu_mo {{
    color: {chu_mo};
}}

QDialog {{
    background-color: {nen};
}}

QProgressBar {{
    background-color: {nen_chon};
    border: none;
    border-radius: 2px;
    height: 4px;
    text-align: center;
}}

QProgressBar::chunk {{
    background-color: {nhan};
    border-radius: 2px;
}}
"""


def sinh_qss() -> str:
    """Sinh chuoi QSS tu theme.py.

    Moi ma mau trong QSS deu den tu MAU, nen doi mau o theme.py la doi ca
    widget lan delegate.
    """
    return _MAU_QSS.format(**MAU, **SO_DO)
