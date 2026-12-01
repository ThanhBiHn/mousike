# PyInstaller spec, che do MOT THU MUC.
#
# Khong dung che do mot file: data/ va music/ phai nam canh exe de che do
# portable cua paths.py nhan ra.

from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

GOC = Path(SPECPATH)

# yt_dlp_plugins la NAMESPACE PACKAGE - PyInstaller bo sot theo mac dinh, va
# hong im lang: app van chay, van tim duoc nhac, chi co tai la hong. Khai bao
# ca hai duong (hiddenimports va datas) roi van phai kiem file co mat sau build.
plugin_modules = collect_submodules("yt_dlp_plugins")
plugin_data = collect_data_files("yt_dlp_plugins", include_py_files=True)
ejs_modules = collect_submodules("yt_dlp_ejs")
ejs_data = collect_data_files("yt_dlp_ejs")

du_lieu = [
    (str(GOC / "ffmpeg" / "ffmpeg.exe"), "ffmpeg"),
    # ffprobe: yt-dlp goi no qua FFmpegMetadataPP._fixup_chapters voi moi video
    # co chuong. Bo di la tai hong han voi mix, album, live set. Xem muc 3.2
    # cua spec 2026-09-13-phan-phoi-design.md.
    (str(GOC / "ffmpeg" / "ffprobe.exe"), "ffmpeg"),
    (str(GOC / "deno.exe"), "."),
    (str(GOC / "extension"), "extension"),
    # File tao loi tat. PyInstaller do datas vao _internal, nen build.py chep
    # no ra canh exe sau khi build - de canh exe thi nguoi dung moi thay.
    (str(GOC / "Tao loi tat.bat"), "."),
] + plugin_data + ejs_data

an_import = plugin_modules + ejs_modules + [
    "yt_dlp_plugins.extractor.getpot_wpc",
    "yt_dlp_ejs.yt.solver",
    "nodriver",
]

a = Analysis(
    [str(GOC / "src" / "musicplayer" / "__main__.py")],
    pathex=[str(GOC / "src")],
    binaries=[],
    datas=du_lieu,
    hiddenimports=an_import,
    hookspath=[],
    excludes=[
        # Bot khoang mot nua kich thuoc: du an khong dung cac module Qt nay.
        "PySide6.QtWebEngineCore",
        "PySide6.QtWebEngineWidgets",
        "PySide6.Qt3DCore",
        "PySide6.QtCharts",
        "PySide6.QtDataVisualization",
        "PySide6.QtQuick3D",
        "tkinter",
    ],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Mousike",
    console=False,
    icon=str(GOC / "build" / "mousike.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="Mousike",
)
