# Cài Mousike lên máy khác

Hai đường. Chọn đường theo việc bạn định làm gì trên máy đó.

| | Đường A — chỉ nghe nhạc | Đường B — nghe nhạc *và* sửa code tiếp |
|---|---|---|
| Chép sang | `dist\Mousike` (569 MB) | mã nguồn (1,2 MB) + `ffmpeg\` (196 MB) + `deno.exe` (93 MB) + `data\` + `music\` |
| Máy đích cần | không cần gì | Python 3.14, git |
| Mất bao lâu | chép xong là chạy | ~20 phút, có tải gói từ mạng |

**Không chắc thì chọn A.** Đường A đã bao gồm sẵn Python, ffmpeg, deno và tiện ích
Chrome bên trong `_internal` — bản đóng gói là một khối chạy được, không cài gì.

---

## Đường A — chép bản đã đóng gói

### Trên máy này: đóng gói lại để mang đi

Ra USB hoặc ổ ngoài (nhanh nhất, không nén):

```powershell
robocopy D:\Claude\projects\mousike\dist\Mousike E:\Mousike /MIR /NFL /NDL
```

Qua cloud hoặc mạng thì nén trước — 569 MB còn khoảng 200 MB:

```powershell
Compress-Archive -Path D:\Claude\projects\mousike\dist\Mousike -DestinationPath D:\Mousike.zip -CompressionLevel Optimal
```

### Trên máy mới

1. Giải nén / chép thư mục `Mousike` ra chỗ cố định — ví dụ `C:\Mousike` hoặc
   `D:\Mousike`. **Đừng để trong thư mục OneDrive/Google Drive đang đồng bộ:**
   `data\db.sqlite3` bị ghi liên tục lúc nghe nhạc, đồng bộ sẽ đánh nhau với nó.
2. Bấm đúp **`Tao loi tat.bat`** một lần → có lối tắt ở Desktop và Start Menu.
3. Mở app. Windows SmartScreen chặn thì bấm **Thông tin thêm → Vẫn chạy** — file
   exe không có chữ ký số, đây là chuyện bình thường với app tự đóng gói.

### Kiểm lại cho chắc

- Thư viện hiện đủ số bài như máy cũ (thư mục `data` đi theo nên nó phải đủ).
- **Cài đặt → Tải nhạc**: khoá YouTube API vẫn còn — nó nằm trong `data\config.json`.
- Thử tải một bài mới. Máy mới **phải có Chrome** thì mới tải được: Mousike mở
  Chrome ở chế độ nền để lấy PO Token. Không có Chrome thì nghe nhạc vẫn được.
- Phím media: bấm Play/Pause trên bàn phím khi app không phải cửa sổ đang chọn.
  Không ăn thì đọc `data\logs\app.log`, tìm dòng `Phim media dang ky duoc:` —
  nó ghi rõ phím nào bị app khác chiếm mất.

### Tiện ích Chrome trên máy mới

Token đi theo `data\config.json` nên **vẫn là token cũ**, không phải tạo lại:

1. `chrome://extensions` → bật **Chế độ dành cho nhà phát triển**.
2. **Tải tiện ích đã giải nén** → chọn `<thư mục Mousike>\_internal\extension`.
3. Trong Mousike: **Cài đặt → Tích hợp → Sao chép token cho tiện ích**.
4. Trang tiện ích → **Chi tiết → Tuỳ chọn tiện ích** → dán token → Lưu.

---

## Đường B — dựng lại từ mã nguồn

### Trên máy này: gói mã nguồn kèm lịch sử

```powershell
git -C D:\Claude\projects\mousike bundle create D:\mousike.bundle --all
```

Một file duy nhất, giữ nguyên toàn bộ lịch sử commit. Chép nó cùng với
`ffmpeg\`, `deno.exe`, `data\`, `music\` sang máy mới.

### Trên máy mới

Cần cài trước: [Python 3.14](https://www.python.org/downloads/) (nhớ tích *Add
python.exe to PATH* để có lệnh `py`), [Git](https://git-scm.com/download/win),
và Chrome.

```powershell
git clone D:\mousike.bundle C:\mousike
cd C:\mousike
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe scripts/fix_nodriver_encoding.py
```

Bước vá `nodriver` **bắt buộc** và phải chạy lại sau mỗi lần `pip install`: gói đó
có một file mã hoá cp1252 mà không khai báo, Python 3.14 không import nổi. Thiếu
bước này thì mất PO Token và không tải được nhạc — mà lỗi chỉ lộ lúc tải.

Chép `ffmpeg\` (có `ffmpeg.exe` *và* `ffprobe.exe`), `deno.exe`, `data\`, `music\`
vào đúng thư mục gốc dự án. Rồi kiểm và đóng gói:

```powershell
.venv\Scripts\python.exe -m pytest tests/ -q
.venv\Scripts\python.exe scripts/build.py
.venv\Scripts\python.exe scripts/check_build.py
```

`pytest` phải xanh hết (~640 test), `check_build.py` phải in **`DU MANH`** — nó
kiểm cả những mảnh hỏng im lặng như plugin PO Token và bản vá nodriver.

---

## Nếu muốn Claude trên máy mới làm giúp

Claude không mang được trí nhớ sang máy khác: bộ nhớ và lịch sử hội thoại nằm
trong `C:\Users\<tên bạn>\.claude` của **từng máy**. Cái đi theo được là file.

Mở Claude Code ngay trong thư mục dự án là nó tự đọc `CLAUDE.md` — file đó ghi
môi trường, quy ước code và cách làm việc của dự án. Thêm câu này là đủ để bắt đầu:

> Đọc `CLAUDE.md` và `CAI-DAT-MAY-MOI.md` trong thư mục này, rồi cài Mousike lên
> máy theo đường B.

Muốn mang cả lịch sử hội thoại cũ sang thì chép thêm thư mục
`C:\Users\<tên bạn>\.claude\projects\D--Claude-projects-mousike\` — nhưng thường
không cần: `docs/superpowers/specs/` và `docs/superpowers/plans/` đã giữ lại các
quyết định thiết kế, còn mục *"Thực tế khác kế hoạch ở đâu"* cuối mỗi kế hoạch giữ
lại chỗ thiết kế đã sai.

---

## Đừng đưa gói này cho người khác

`data\config.json` chứa **khoá YouTube API** và **token của tiện ích**. Chép sang
máy của chính bạn thì tiện; đưa cho người khác là đưa luôn hai thứ đó. Cần chia sẻ
app thì xoá `data\` trước — app sẽ tự tạo lại thư mục rỗng lúc mở.
