import shutil
import subprocess
import sys
from pathlib import Path

FFMPEG = Path(__file__).parent.parent / "ffmpeg" / "ffmpeg.exe"

# Video dau tien cua YouTube, 19 giay, cong khai va on dinh.
# Khong dung BaW_jenozKc (video test cu cua yt-dlp) vi no da bi go.
TEST_VIDEO = "https://www.youtube.com/watch?v=jNQXAC9IVRw"

BROWSERS = {
    "chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "brave": r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
    "edge": r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
}

JS_RUNTIMES = ("deno", "node", "bun")


def run_ytdlp(*args: str) -> subprocess.CompletedProcess:
    runtime = find_js_runtime()
    extra = ["--js-runtimes", runtime] if runtime else []
    return subprocess.run(
        [sys.executable, "-m", "yt_dlp", *extra, *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def find_js_runtime() -> str | None:
    for name in JS_RUNTIMES:
        if shutil.which(name):
            return name
    return None


def check_python():
    major, minor = sys.version_info[:2]
    ok = (major, minor) >= (3, 11)
    print(f"Python {major}.{minor}: {'OK' if ok else 'QUA CU'}")
    return ok


def check_ffmpeg():
    ok = FFMPEG.exists()
    print(f"ffmpeg tai {FFMPEG}: {'OK' if ok else 'KHONG TIM THAY'}")
    return ok


def check_browsers():
    found = {name: path for name, path in BROWSERS.items() if Path(path).exists()}
    for name in BROWSERS:
        print(f"{name}: {'co' if name in found else 'khong co'}")
    if not found:
        print("  Canh bao: khong co trinh duyet nao, provider PO Token se hong")
    return found


def check_js_runtime():
    runtime = find_js_runtime()
    print(f"JS runtime: {runtime if runtime else 'KHONG CO'}")
    if not runtime:
        print("  yt-dlp da bo ho tro trich xuat YouTube khong co JS runtime.")
        print("  Cai deno (https://deno.com) hoac Node.js (https://nodejs.org).")
    return runtime is not None


def check_pot_provider():
    result = run_ytdlp("-v", "--simulate", TEST_VIDEO)
    log = result.stdout + result.stderr

    # Phai tim dung dong debug liet ke provider. Khong duoc chi grep chu "wpc"
    # vi chuoi do cung xuat hien trong thong bao loi import, gay bao OK gia.
    provider_lines = [ln for ln in log.splitlines() if "PO Token Providers:" in ln]
    has_provider = any("wpc" in ln for ln in provider_lines)
    import_broken = "Error while importing module 'yt_dlp_plugins" in log

    ok = has_provider and not import_broken
    print(f"Provider wpc duoc nap: {'OK' if ok else 'KHONG'}")
    for line in provider_lines:
        print(f"  {line.strip()}")
    if import_broken:
        print("  Loi import plugin. Chay: python scripts/fix_nodriver_encoding.py")
    return ok, log


def check_download():
    out = Path("tmp_check")
    out.mkdir(exist_ok=True)
    result = run_ytdlp(
        "-f", "bestaudio[ext=m4a]/bestaudio",
        "--extract-audio", "--audio-format", "m4a",
        "--ffmpeg-location", str(FFMPEG.parent),
        "-o", str(out / "%(id)s.%(ext)s"),
        TEST_VIDEO,
    )
    files = list(out.glob("*.m4a"))
    ok = result.returncode == 0 and files
    print(f"Tai thu mot bai: {'OK' if ok else 'THAT BAI'}")
    if not ok:
        print(result.stderr[-2000:])
    else:
        print(f"  File: {files[0]} ({files[0].stat().st_size} bytes)")
    shutil.rmtree(out, ignore_errors=True)
    return bool(ok)


if __name__ == "__main__":
    print("=== Kiem chung moi truong ===")
    results = [check_python(), check_ffmpeg()]
    check_browsers()
    results.append(check_js_runtime())
    provider_ok, log = check_pot_provider()
    results.append(provider_ok)
    results.append(check_download())
    print("\n=== Ket qua ===")
    print("SAN SANG" if all(results) else "CON VAN DE, xem cac dong ben tren")
