# Cài Mousike lên máy khác

Ba đường. Chọn theo việc bạn định làm gì trên máy đó.

| | A — file cài đặt | B — chép thư mục (portable) | C — dựng từ mã nguồn |
|---|---|---|---|
| Mang đi | `MousikeSetup.exe` (140 MB) | `dist\Mousike` (569 MB) | mã nguồn + `ffmpeg\` + `deno.exe` |
| Trên máy đích | bấm đúp, Next → Install | giải nén, bấm `Tao loi tat.bat` | cần Python 3.14 và git |
| Dữ liệu nằm ở | `%APPDATA%\Mousike` | ngay cạnh `Mousike.exe` | cạnh mã nguồn |
| Gỡ | trong *Ứng dụng & tính năng* | xoá thư mục | — |

**Chọn A.** Đây là cách bạn hỏi: một file, cài như app bình thường. Đường B chỉ hơn
ở chỗ chạy được từ USB mà không để lại gì trên máy.

---

## Đường A — file cài đặt

### Trên máy này: dựng file cài

```bash
.venv\Scripts\python.exe scripts/dong_goi_installer.py
```

Ra `dist\MousikeSetup.exe`, khoảng 140 MB. Cần `dist\Mousike` đã có sẵn — chạy
`scripts/build.py` trước nếu chưa. Trình cài đặt hiện **tiếng Việt**
(`installer/Vietnamese.isl`).

Gửi qua Zalo hay Messenger thì nén lại, vì các ứng dụng chat hay chặn file `.exe`:

```bash
Compress-Archive -Path D:\Claude\projects\mousike\dist\MousikeSetup.exe -DestinationPath D:\Claude\projects\mousike\dist\Mousike-1.0.0.zip -CompressionLevel Fastest
```

Zip **không làm file nhỏ đi** — Inno đã nén LZMA2 rồi, nén lại chỉ thừa. Nó chỉ để
lọt qua bộ lọc `.exe`.

Script **loại `data\` và `music\`** ra khỏi file cài rồi mới nén, và kiểm lại một
lần nữa trước khi gọi trình đóng gói. Bỏ sót thì khoá YouTube API và token của tiện
ích đi theo file cài ra ngoài — nên bước kiểm đó có bài test riêng
(`tests/test_dong_goi_installer.py`).

### Trên máy mới: cài

Chép mỗi `MousikeSetup.exe` sang, bấm đúp, Next → Install.

- Cài vào `%LOCALAPPDATA%\Programs\Mousike`. **Không hỏi quyền admin**, không hiện UAC.
- Tạo lối tắt Start Menu, và Desktop nếu bạn để nguyên dấu tích.
- Có mục **Mousike 1.0.0** trong *Cài đặt → Ứng dụng & tính năng* để gỡ.
- SmartScreen chặn thì bấm **Thông tin thêm → Vẫn chạy** — file không có chữ ký số,
  chuyện bình thường với app tự đóng gói.

Mở app một lần rồi đóng lại. Nó tạo `%APPDATA%\Mousike` — thư viện, cấu hình, ảnh
bìa, nhật ký và nhạc đều nằm trong đó.

### Chuyển thư viện cũ sang

App phải **đang đóng**. Chép từ thư mục `Mousike` của máy cũ (USB, cloud, đâu cũng
được) — giả sử nó ở `E:\Mousike`:

```bash
robocopy E:\Mousike\data "$env:APPDATA\Mousike" /E /NFL /NDL
```

```bash
robocopy E:\Mousike\music "$env:APPDATA\Mousike\music" /E /NFL /NDL
```

Mở lại app: thư viện đủ bài, khoá YouTube API còn nguyên (nó nằm trong
`config.json` vừa chép sang). Không chép thì app bắt đầu với thư viện trống — vẫn
dùng được, chỉ là phải nhập lại khoá API ở **Cài đặt → Tải nhạc**.

### Gỡ cài đặt không làm mất nhạc

Gỡ chỉ xoá chương trình. `%APPDATA%\Mousike` **giữ nguyên**, và trình gỡ nói rõ nó
nằm ở đâu. Muốn xoá hẳn thì tự xoá thư mục đó.

### Muốn tải được nhạc thì máy mới cần

**Chrome.** Mousike mở Chrome ở chế độ nền để lấy PO Token — thứ YouTube đòi để cho
tải. Không có Chrome thì nghe nhạc đã tải vẫn được, tải mới thì không.

**Khoá YouTube Data API v3**, nếu không chép `config.json` sang. Lấy ở
[console.cloud.google.com](https://console.cloud.google.com), dán vào
**Cài đặt → Tải nhạc**.

**Tiện ích Chrome** (nút *Thêm vào thư viện* trên trang YouTube) phải cài lại trên
Chrome của máy mới: `chrome://extensions` → bật Chế độ nhà phát triển → **Tải tiện
ích đã giải nén** → chọn `%LOCALAPPDATA%\Programs\Mousike\_internal\extension`. Rồi
**Cài đặt → Tích hợp → Sao chép token**, dán vào *Chi tiết → Tuỳ chọn tiện ích*.

---

## Đường B — chép thư mục, không cài

Chạy được từ USB, không để lại gì trên máy, dữ liệu nằm ngay cạnh exe.

```bash
robocopy D:\Claude\projects\mousike\dist\Mousike E:\Mousike /MIR /NFL /NDL
```

Trên máy mới: đặt thư mục ở chỗ cố định, bấm đúp **`Tao loi tat.bat`** một lần để có
lối tắt. Thư mục phải giữ nguyên hình dạng — đặc biệt là `data\`, vì app lấy sự tồn
tại của nó làm dấu hiệu chạy ở chế độ portable.

**Đừng để trong thư mục OneDrive/Drive đang đồng bộ:** `data\db.sqlite3` bị ghi liên
tục lúc nghe nhạc, đồng bộ sẽ đánh nhau với nó.

Cách này chép cả `data\config.json` — tức là chép cả **khoá API và token**. Tiện khi
sang máy của chính bạn, nhưng đừng đưa thư mục đó cho người khác. (File cài ở đường A
thì không chứa hai thứ đó.)

---

## Đường C — dựng lại từ mã nguồn

### Trên máy này: gói mã nguồn kèm lịch sử

```bash
git -C D:\Claude\projects\mousike bundle create D:\mousike.bundle --all
```

Một file duy nhất, giữ nguyên toàn bộ lịch sử commit. Chép nó cùng với `ffmpeg\`,
`deno.exe`, `data\`, `music\` sang máy mới.

### Trên máy mới

Cần cài trước: [Python 3.14](https://www.python.org/downloads/) (nhớ tích *Add
python.exe to PATH*), [Git](https://git-scm.com/download/win), và Chrome.

```bash
git clone D:\mousike.bundle C:\mousike
```

```bash
cd C:\mousike; py -3.14 -m venv .venv; .venv\Scripts\python.exe -m pip install -r requirements.txt; .venv\Scripts\python.exe scripts/fix_nodriver_encoding.py
```

Bước vá `nodriver` **bắt buộc** và phải chạy lại sau mỗi lần `pip install`: gói đó có
một file mã hoá cp1252 mà không khai báo, Python 3.14 không import nổi. Thiếu bước
này thì mất PO Token và không tải được nhạc — mà lỗi chỉ lộ lúc tải.

Chép `ffmpeg\` (có `ffmpeg.exe` *và* `ffprobe.exe`), `deno.exe`, `data\`, `music\`
vào thư mục gốc dự án. Rồi kiểm và đóng gói:

```bash
.venv\Scripts\python.exe -m pytest tests/ -q
```

```bash
.venv\Scripts\python.exe scripts/build.py; .venv\Scripts\python.exe scripts/check_build.py
```

`pytest` phải xanh hết (647 test), `check_build.py` phải in **`DU MANH`** — nó kiểm cả
những mảnh hỏng im lặng như plugin PO Token và bản vá nodriver.

---

## Nếu muốn Claude trên máy mới làm giúp

Claude không mang được trí nhớ sang máy khác: bộ nhớ và lịch sử hội thoại nằm trong
`C:\Users\<tên bạn>\.claude` của **từng máy**. Cái đi theo được là file.

Mở Claude Code ngay trong thư mục dự án là nó tự đọc `CLAUDE.md` — file đó ghi môi
trường, quy ước code và cách làm việc của dự án. Thêm câu này là đủ để bắt đầu:

> Đọc `CLAUDE.md` và `CAI-DAT-MAY-MOI.md` trong thư mục này, rồi cài Mousike lên máy
> theo đường C.

Muốn mang cả lịch sử hội thoại cũ sang thì chép thêm thư mục
`C:\Users\<tên bạn>\.claude\projects\D--Claude-projects-mousike\` — nhưng thường
không cần: `docs/superpowers/specs/` và `docs/superpowers/plans/` đã giữ lại các
quyết định thiết kế, còn mục *"Thực tế khác kế hoạch ở đâu"* cuối mỗi kế hoạch giữ
lại chỗ thiết kế đã sai.
