# Mousike — ghi chú cho Claude

Trình phát nhạc cá nhân trên Windows: tải từ YouTube về rồi nghe offline.
Dùng một mình, không phải sản phẩm cho người lạ.

**File này tự nạp vào mọi phiên Claude mở trong thư mục dự án — kể cả trên máy
khác.** Bộ nhớ của Claude nằm ở `~/.claude` của từng máy và không đi theo dự án;
những gì cần sống sót qua máy mới thì viết vào đây hoặc vào `docs/`.

## Môi trường

- Windows. **`python` KHÔNG có trên PATH** — luôn gọi `.venv\Scripts\python.exe`.
- Shell mặc định là PowerShell: nối lệnh bằng `;` chứ không phải `&&`, đặt biến
  bằng `$env:TEN = "x"`, chạy file trong thư mục hiện hành phải có tiền tố `.\`.
- Chạy từ mã nguồn cần `$env:PYTHONPATH = "src"`.
- `ffmpeg/`, `deno.exe`, `data/`, `music/` không nằm trong git vì dung lượng.

## Lệnh hay dùng

```powershell
.venv\Scripts\python.exe -m pytest tests/ -q          # ~640 test, phải xanh hết
.venv\Scripts\python.exe scripts/build.py             # ra dist/Mousike
.venv\Scripts\python.exe scripts/check_build.py       # phải in "DU MANH"
.venv\Scripts\python.exe scripts/dong_goi_installer.py   # ra dist/MousikeSetup.exe
$env:PYTHONPATH = "src"; .venv\Scripts\python.exe -m musicplayer gui
```

## Quy ước code

- **Bình luận và docstring viết tiếng Việt không dấu.** Chúng giải thích *tại sao*
  và cảnh báo cái bẫy đã thật sự cắn, không mô tả lại code.
- Tên hàm, biến, tín hiệu Qt đặt tiếng Việt không dấu (`ve_dong`, `yeu_cau_xoa`).
  Tên lớp và API công khai của thư viện thì giữ tiếng Anh (`Library`, `Track`).
- `paths.py` **không bao giờ** được import `config.py` — sẽ vòng tròn.
- Màu và kích thước nằm ở `ui/theme.py`; delegate không đọc được QSS nên lấy
  thẳng từ đó.
- QSS có luật `QWidget { font-family }` thì **đè lên** `setFont()`. Muốn đổi font
  icon phải đi qua QSS (`ui/icons.py::ho_font_qss`).

## Cách làm việc

Chu trình: **spec → kế hoạch → code**, có cửa duyệt trước khi code.
Spec ở `docs/superpowers/specs/`, kế hoạch ở `docs/superpowers/plans/`.
Mỗi kế hoạch kết bằng mục *"Thực tế khác kế hoạch ở đâu"* — đọc mục đó trước khi
sửa phần liên quan, nó ghi lại chỗ thiết kế đã sai.

`docs/superpowers/notes/moi-truong.md` giữ các **phép đo thật**: dung lượng bản
đóng gói, lỗi chỉ lộ khi chạy bản đóng băng, lý do yt-dlp vẫn cần `ffprobe`.

Đo trước khi sửa. Trong dự án này việc đo đã bác bỏ nhiều giả thuyết nghe rất hợp
lý (trường metadata của yt-dlp, chuyện cổng 47823 làm treo test).

## Cài lên máy mới

Xem `CAI-DAT-MAY-MOI.md`.
