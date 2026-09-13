# Thiết kế 3c: Cập nhật yt-dlp và đóng gói portable

Ngày: 2026-09-13
Trạng thái: chờ duyệt
Tiếp nối: `2026-09-13-trinh-phat-nhac-offline-design.md` (thiết kế tổng, mục 12), `2026-09-13-duong-vao-tu-ngoai-design.md` (3b, đã xong)

## 1. Mục tiêu

Nén cả thư mục app, chép sang máy khác, giải nén, chạy — không cài Python, không cài ffmpeg, không cài Node. Và app tự cập nhật yt-dlp khi YouTube đổi backend, không phải build lại.

Tiêu chí thành công: chạy script build, ra một thư mục; chép thư mục đó sang chỗ khác trên máy sạch, chạy file exe, nghe được nhạc và tải được một bài mới.

## 2. Phạm vi

Kế hoạch 3 chia ba. Bản này là **3c — phân phối**, phần cuối.

**Có:**
- Điểm vào `__main__.py` nạp yt-dlp theo thứ tự ưu tiên
- Kiểm và tải bản yt-dlp mới ở luồng nền
- Cờ `--use-bundled-ytdlp` để quay về bản đóng gói
- Đóng gói PyInstaller chế độ một thư mục
- Kèm `ffmpeg.exe`, `deno.exe`, thư mục `extension/`
- Script kiểm chứng thư mục build

**Không có:**
- Trình cài đặt, tự cập nhật chính app, ký số

## 3. Ba sự thật phải nói thẳng

### 3.1 Tài liệu thiết kế hứa sai về Node.js

Thiết kế tổng viết: *"Không cần Python, không cần ffmpeg, không cần Node.js, không cần Docker."*

Lời hứa đó viết **trước khi** Kế hoạch 1 phát hiện yt-dlp đã bỏ hỗ trợ trích xuất YouTube khi không có JS runtime. Máy đích không có Node hay Deno thì **tải nhạc hỏng**, dù nghe nhạc offline vẫn chạy.

Xử lý: **kèm `deno.exe` vào gói**. Deno là một file thực thi duy nhất nên kèm được, khác Node vốn là cả một thư mục. Sau đó lời hứa "không cần Node" thành đúng trở lại.

**Chrome thì vẫn cần**, không đóng gói được. Máy đích phải có Chrome để sinh PO Token. Nghe nhạc offline thì không cần gì.

### 3.2 Ước lượng dung lượng sai xa

Thiết kế tổng ghi 120–160 MB. Thực tế trước khi nén: PySide6 640 MB, thư mục ffmpeg 196 MB, cộng Deno ~100 MB.

~~Bỏ `ffprobe.exe`~~ — **sửa lại sau khi đo**. Bản đầu của thiết kế này định bỏ
`ffprobe.exe` để tiết kiệm 102 MB, lý do đưa ra là "dự án chưa bao giờ gọi tới".
Lý do đó đúng về code của mình nhưng **sai về yt-dlp**.

Đo thật: `FFmpegMetadataPP.run()` gọi `_fixup_chapters()` vô điều kiện, và hàm đó
gọi `_get_real_video_duration(fatal=True)` → `ffprobe` bất cứ khi nào video có
chương mà chương cuối thiếu `end_time`. Trình trích xuất YouTube dựng chương bằng
`_extract_chapters_helper`, vốn **chỉ đặt `start_time` và `title`** — không bao giờ
đặt `end_time`. Nên mọi video có chương (mix, album, live set) sẽ tải hỏng với
`PostProcessingError: Unable to determine video duration: ffprobe not found`.

Quyết định: **giữ `ffprobe.exe`**. Đường tải nhạc vốn đã là mặt mong manh nhất của
app — PO token, JS runtime, yt-dlp đổi liên tục. Không chêm thêm rủi ro để bớt 102 MB
trong một gói vốn đã cỡ 1 GB.

**Số thật, đo sau khi build: 553 MB** (thư mục `dist/MusicPlayer`, chưa nén).
Thiết kế tổng đoán 120–160 MB — sai khoảng ba lần rưỡi. Phần lớn là PySide6 và Qt,
dù file `.spec` đã loại QtWebEngine, Qt3D, QtCharts, QtDataVisualization, QtQuick3D.

### 3.3 Phần này không chứng minh được bằng unit test

Ba kế hoạch trước có test tự động làm xương sống. Phần này thì không: không có cách nào viết pytest chứng minh một file exe chạy được trên máy sạch.

Cái làm được: script kiểm chứng đọc thư mục build và khẳng định các mảnh quan trọng có mặt, cộng với chạy thật file exe từ một thư mục khác.

Cái **không** làm được: chứng minh nó chạy trên máy khác. Đó là việc người dùng phải thử.

### 3.4 Ba lỗi chỉ lộ ra khi chạy bản đóng gói

Không có unit test nào bắt được ba lỗi dưới đây; cả ba chỉ lộ khi build ra rồi
chạy thật từ một thư mục khác.

1. **Định vị theo thư mục hiện hành.** `resolve_paths(Path("."))` và
   `Path("ffmpeg")` chạy đúng khi làm việc từ mã nguồn vì thư mục hiện hành
   gần như luôn là gốc dự án. Bấm đúp file exe thì không. Đã thay bằng
   `thu_muc_app()` / `thu_muc_kem()`; `thu_muc_kem()` phải tách riêng vì
   PyInstaller 6 đổ tài nguyên vào `_internal/` chứ không đặt cạnh exe.
2. **Bấm đúp file exe thì chết im lặng.** `argparse` đặt `required=True`, không
   có lệnh con thì nó in usage ra stderr rồi thoát mã 2 — mà bản `console=False`
   không có stderr. Đã cho không đối số nghĩa là `gui`, và thay `sys.stdout`
   / `sys.stderr` bằng chỗ trống khi chúng là `None`.
3. **Gói không có sẵn `data/` thì không portable.** `resolve_paths` lấy sự tồn
   tại của `data/` làm dấu hiệu; gói mới build không có nó nên lần chạy đầu âm
   thầm rơi về `%APPDATA%`, và thư mục `music/` người dùng chép theo thành vô
   hình. Đã đo thật và thấy đúng như vậy. Script build nay tạo sẵn `data/` và
   `music/` cạnh exe.

## 4. Kiến trúc

### 4.1 Điểm vào phải nạp yt-dlp trước mọi thứ

`youtube_source.py` viết `import yt_dlp` ở cấp module, và `cli.py` import `youtube_source` cũng ở cấp module. Tới lúc `main()` chạy thì yt-dlp **đã nạp xong** — chen `data/ytdlp` vào `sys.path` ở đó là quá muộn.

Nên cần một điểm vào mỏng chạy trước mọi import khác:

```python
# src/musicplayer/__main__.py
def bootstrap(argv: list[str]) -> None:
    """Chen data/ytdlp vao sys.path TRUOC khi bat ky ai import yt_dlp."""
```

Thứ tự ưu tiên nạp yt-dlp:

1. Thư mục `data/ytdlp` nếu tồn tại **và** phiên bản ở đó mới hơn bản đóng gói
2. Bản đóng gói kèm exe, dùng làm dự phòng

Cờ `--use-bundled-ytdlp` bỏ qua bước 1 hoàn toàn. Đây là lối thoát khi một bản cập nhật làm hỏng app — không có nó thì người dùng phải tự xoá thư mục bằng tay mà chẳng biết tại sao.

### 4.2 Cập nhật ở luồng nền

```python
# src/musicplayer/ytdlp_update.py
def ban_dang_chay() -> str
def ban_moi_nhat_tren_pypi(timeout: int = 10) -> str | None
def can_cap_nhat(dang_chay: str, moi_nhat: str | None) -> bool
def tai_ban_moi(paths: AppPaths, phien_ban: str) -> bool
```

**Tải bằng tay, không dùng pip.** App đóng băng không có pip, nên `tai_ban_moi`
đọc PyPI JSON API lấy đường dẫn file wheel, tải về, và giải nén — wheel vốn chỉ
là một file zip. Giải nén thẳng vào `data/ytdlp` là có ngay một cây `yt_dlp/`
dùng được. Cách này chạy giống nhau dù app đang chạy từ mã nguồn hay đã đóng băng.

**Đọc phiên bản trong `data/ytdlp` mà không import nó**: đọc chuỗi `__version__`
trong `data/ytdlp/yt_dlp/version.py` bằng cách quét chữ. Import vào để hỏi phiên
bản là tự khoá mình vào bản đó, đúng thứ đang muốn tránh.

Kiểm lúc khởi động, **ở luồng nền, không chặn giao diện**. Có bản mới thì tải vào `data/ytdlp` và dùng **từ lần mở app sau** — không hoán đổi giữa chừng, vì yt-dlp đã nạp vào bộ nhớ rồi và đổi nửa chừng là cách chắc chắn nhất để hỏng khó hiểu.

So sánh phiên bản bằng chuỗi ngày `YYYY.MM.DD` của yt-dlp, tách thành tuple số để so. Chuỗi lạ thì coi như không cần cập nhật — không đoán.

Không có mạng, PyPI lỗi, hay tải hỏng: ghi log rồi thôi. **Không bao giờ được làm app không mở được** vì một lần kiểm cập nhật thất bại.

Vì `data/ytdlp` nằm trong thư mục portable, bản cập nhật đi theo khi nén chuyển máy.

### 4.3 Đóng gói

PyInstaller chế độ **một thư mục**, không phải một file: `data/` và `music/` phải nằm cạnh exe để chế độ portable của `paths.py` nhận ra.

| Kèm theo | Vì sao |
|---|---|
| `ffmpeg/ffmpeg.exe` | tách audio, bắt buộc |
| `ffmpeg/ffprobe.exe` | yt-dlp cần khi video có chương, xem mục 3.2 |
| `deno.exe` | JS runtime cho yt-dlp, xem mục 3.1 |
| `extension/` | để người dùng nạp vào Chrome |
| `yt_dlp_plugins/` | PO Token, xem mục 5 |


## 5. Hai rủi ro hỏng im lặng

### 5.1 `yt_dlp_plugins` là namespace package

Đây đúng kiểu package PyInstaller bỏ sót theo mặc định. Rơi mất nó thì app vẫn chạy, vẫn tìm được nhạc, chỉ có **tải là hỏng** — và thông báo lỗi sẽ chẳng nhắc gì tới plugin.

Hai lớp phòng:

1. Khai báo thu gom rõ ràng trong file `.spec`, đưa `yt_dlp_plugins` vào cả `hiddenimports` lẫn `datas`
2. **Script kiểm chứng sau build** khẳng định `yt_dlp_plugins/extractor/getpot_wpc.py` thật sự có mặt trong thư mục ra

Lớp thứ hai mới là lớp đáng tin. Khai báo đúng mà vẫn rơi là chuyện xảy ra được; kiểm file có mặt thì không cãi được.

### 5.2 Bản vá nodriver

Kế hoạch 1 phải sửa một byte trong `site-packages` để `nodriver` import được, nếu không thì mất PO Token. PyInstaller đóng băng từ `site-packages` nên bản vá đi theo — **nhưng chỉ khi nó đã được áp trước lúc build**.

Script build phải tự chạy `scripts/fix_nodriver_encoding.py` trước, không trông chờ trí nhớ. Và script kiểm chứng phải khẳng định file trong thư mục ra là UTF-8 hợp lệ.

## 6. Kiểm thử

| Khối | Kiểm cái gì | Cần gì |
|---|---|---|
| `can_cap_nhat` | so phiên bản đúng, chuỗi lạ thì bỏ qua | không |
| `ban_dang_chay` | đọc được phiên bản yt-dlp | không |
| `bootstrap` | chen đúng đường, cờ `--use-bundled-ytdlp` bỏ qua | thư mục tạm |
| `tai_ban_moi` | mạng hỏng thì trả False, không ném | mạng giả |
| Kiểm chứng build | các mảnh quan trọng có mặt | thư mục build |

Phần so phiên bản và bootstrap test đầy đủ được vì chúng là logic thuần. Phần build thì chỉ kiểm được kết quả, không kiểm được quá trình.

## 7. Thứ tự công việc

| Task | Nội dung | Vì sao ở vị trí này |
|---|---|---|
| 1 | So phiên bản và tải bản mới | thuần tuý, test đầy đủ được |
| 2 | Điểm vào `__main__.py` và cờ dòng lệnh | cần Task 1 |
| 3 | Lấy Deno, bỏ ffprobe | **cần bạn cho phép tải Deno** |
| 4 | File `.spec` và script build | cần tất cả |
| 5 | Script kiểm chứng build | kiểm cái Task 4 tạo ra |
| 6 | Build thật, chạy từ thư mục sạch | chứng minh toàn bộ |

**Tải Deno cần bạn đồng ý.** Nó là một file thực thi tải từ mạng, giống lúc tải
ffmpeg ở Kế hoạch 1. Tôi sẽ hỏi trước khi tải chứ không tự làm.

## 8. Sau bản này

Đây là phần cuối của thiết kế tổng. Những thứ đã cố tình để ngoài phạm vi bản đầu — playlist tự tạo, đồng bộ playlist từ YouTube, lời bài hát, equalizer, giao diện lưới album, sửa metadata thủ công — vẫn nằm ngoài.

Nhắc lại giới hạn đã ghi ở thiết kế 2a: **equalizer sẽ không làm được với `QMediaPlayer`**. Muốn có thì phải thay tầng âm thanh, và lớp vỏ `Player` mỏng chính là chỗ để thay.
