# Mousike

Trình phát nhạc cá nhân cho Windows: tải nhạc từ YouTube về máy rồi nghe offline.

Nghe nhạc thì không cần mạng và không cần cài gì. Tải nhạc mới thì cần mạng và cần Chrome.

---

## Dùng bản đã đóng gói

Cách này không cần cài Python, ffmpeg hay Node.

1. Giải nén thư mục `Mousike` ra chỗ nào cũng được — ổ USB cũng chạy.
2. Bấm đúp **`Tao loi tat.bat`** một lần: nó tạo lối tắt ở Desktop và Start Menu,
   trỏ đúng thư mục bạn vừa đặt. Sau đó gõ `mousike` ở Start là mở được.
3. Hoặc chạy thẳng `Mousike.exe`.

Thư mục phải giữ nguyên hình dạng này:

```
Mousike/
  Mousike.exe
  Tao loi tat.bat   bấm đúp một lần để có lối tắt ở Desktop và Start Menu
  _internal/        ffmpeg, deno, tiện ích Chrome — đừng đụng vào
  data/             database, cấu hình, ảnh bìa, nhật ký
  music/            nhạc đã tải
```

Lối tắt trỏ tới `Mousike.exe` **cùng thư mục với file .bat**, không ghi cứng đường
dẫn — nhưng chuyển thư mục đi chỗ khác thì phải bấm lại file .bat một lần nữa.

**Đừng xoá thư mục `data`.** Không có nó, app quay về chế độ cài đặt và ghi vào
`%APPDATA%\Mousike` — lúc đó thư viện trông như biến mất, dù nhạc vẫn còn trong
`music`.

### Muốn tải được nhạc thì cần thêm hai thứ

**Khoá YouTube Data API v3.** Lấy ở [console.cloud.google.com](https://console.cloud.google.com):
tạo project, bật *YouTube Data API v3*, tạo API key. Dán vào **Cài đặt → Tải nhạc**.

**Chrome.** Bản đóng gói tự mở Chrome ở chế độ nền để lấy PO Token — thứ YouTube
đòi để cho tải. Máy không có Chrome thì nghe nhạc vẫn được, tải thì không.

### Mang sang máy khác

Xem [`CAI-DAT-MAY-MOI.md`](CAI-DAT-MAY-MOI.md): dựng `MousikeSetup.exe` rồi cài như
app bình thường, chép thẳng thư mục này sang để chạy portable, hoặc dựng lại từ mã
nguồn nếu định sửa code trên máy đó.

---

## Tiện ích Chrome: thêm bài từ trang YouTube

Tiện ích thêm một nút **"Thêm vào thư viện"** ngay cạnh nút Like trên YouTube.

1. Mở `chrome://extensions`, bật **Chế độ dành cho nhà phát triển**.
2. **Tải tiện ích đã giải nén** → chọn thư mục `Mousike\_internal\extension`.
3. Trong Mousike: **Cài đặt → Tích hợp → Sao chép token cho tiện ích**.
4. Ở trang tiện ích bấm **Chi tiết → Tuỳ chọn tiện ích**, dán token vào, Lưu.
5. Mở một video YouTube — nút sẽ hiện cạnh nút Like.

Tiện ích nói chuyện với Mousike qua `127.0.0.1:47823`, chỉ trong máy bạn. Token là
cửa thật: mọi trang web đều gọi được localhost, nên kiểm Origin một mình không đủ.

Mousike phải **đang chạy** thì nút mới gửi được. Không chạy thì nút báo "App chưa chạy".

---

## Màn hình Cài đặt

| Nhóm | Làm gì |
|---|---|
| Thư viện | Đổi thư mục nhạc (chuyển cả file), xem số bài và dung lượng, Dọn thư viện |
| Tải nhạc | Khoá YouTube Data API |
| Tích hợp | Bật/tắt tiện ích Chrome, sao chép token, bật/tắt theo dõi clipboard |
| Bàn phím | Bật/tắt phím media toàn máy |

Đổi là lưu ngay, không có nút Lưu.

**Đổi thư mục nhạc** chép sang chỗ mới, đếm đủ số file và số byte, khớp rồi mới xoá
chỗ cũ. Không đổi được khi đang phát nhạc hoặc đang tải dở — app sẽ nói rõ lý do.

**Dọn thư viện** xoá bản ghi trỏ tới file đã mất, và nhập lại file nhạc bạn tự chép
vào. Nó **không bao giờ xoá file nhạc**.

---

## Hai nút trên thanh tiêu đề

| Nút | Làm gì |
|---|---|
| `−` thu nhỏ | **Thu về khay hệ thống.** App vẫn chạy, nhạc vẫn phát. Bấm icon khay để hiện lại. |
| `×` đóng | **Thoát hẳn.** Nhạc dừng, app đóng. Vị trí đang nghe vẫn được lưu. |

Đây là kiểu Spotify và Telegram dùng. Đổi lại: `−` không thu nhỏ xuống thanh tác vụ
theo kiểu thường được nữa, và bấm nhầm `×` là app đóng thật chứ không chỉ ẩn đi.

---

## Xoá bài không thích

Chuột phải lên bài trong danh sách → **Xoá khỏi thư viện**. Hoặc chọn rồi bấm **Delete**.

Chọn nhiều bài bằng **Ctrl+click** và **Shift+click** như File Explorer, rồi xoá một lần.

Xoá là xoá cả bản ghi lẫn **file nhạc trên ổ đĩa**, không khôi phục được — có hộp xác
nhận, và nút mặc định là *Huỷ*. Thư mục nghệ sĩ rỗng sau khi xoá cũng được dọn luôn.

Đang phát chính bài bị xoá thì app tự dừng nhạc trước: Windows khoá file đang mở, xoá
lúc đó sẽ thất bại im lặng và bài quay lại ngay lần bấm Dọn sau.

**Phím media toàn máy** khi bật thì phím Play/Pause trên bàn phím thuộc về Mousike,
Spotify hay trình duyệt không nhận được nữa. Tắt rồi mở lại app là trả về.

---

## Chạy từ mã nguồn

Cần Python 3.14 và Windows.

```bash
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe scripts/fix_nodriver_encoding.py
```

Bước vá `nodriver` phải chạy lại **sau mỗi lần `pip install`**: gói đó có một file
mã hoá cp1252 mà không khai báo, Python 3.14 không import nổi. Thiếu bước này thì
mất PO Token và không tải được nhạc.

Còn cần `ffmpeg.exe` và `ffprobe.exe` trong thư mục `ffmpeg/`, cùng `deno.exe` ở
thư mục gốc. Cả ba không nằm trong repo vì dung lượng.

PowerShell:

```powershell
$env:PYTHONPATH = "src"
.venv\Scripts\python.exe -m musicplayer gui
```

Các lệnh khác: `list`, `find <chữ>`, `play [chữ]`, `add <tên bài>`, `don`.
Không đưa lệnh nào thì mở giao diện.

### Test

```bash
.venv\Scripts\python.exe -m pytest tests/ -q
```

### Đóng gói

```bash
.venv\Scripts\python.exe scripts/build.py
.venv\Scripts\python.exe scripts/check_build.py
```

Ra `dist/Mousike`, khoảng 569 MB. `check_build.py` phải in `DU MANH` — nó kiểm cả
những mảnh hỏng im lặng như plugin PO Token và bản vá nodriver.

Muốn một file cài đặt để mang sang máy khác (cần [Inno Setup](https://jrsoftware.org/isdl.php)):

```bash
.venv\Scripts\python.exe scripts/dong_goi_installer.py
```

Ra `dist/MousikeSetup.exe`, khoảng 140 MB. Nó **không chứa `data/` và `music/`** —
app cài vào máy mới sẽ chạy ở chế độ cài đặt và ghi vào `%APPDATA%\Mousike`. Bước
loại bỏ đó là chỗ dễ làm rò khoá API nhất nên có test riêng.

---

## Vài chuyện đáng biết

**yt-dlp tự cập nhật.** YouTube đổi backend liên tục. Lúc khởi động, app hỏi PyPI ở
luồng nền; có bản mới thì tải vào `data/ytdlp` và dùng **từ lần mở sau**. Chạy với
cờ `--use-bundled-ytdlp` để quay về bản đóng gói khi một bản cập nhật làm hỏng app.

**Tên bài lấy từ tiêu đề YouTube** nên không phải lúc nào cũng chuẩn. Đã có bài đặt
ngược kiểu "Tên bài - Nghệ sĩ"; app so với tên kênh để đoán. Sai thì chạy
`scripts/sua_metadata.py` — nó hỏi lại YouTube và sửa (chạy không có cờ để xem trước,
thêm `--that` để sửa thật).

**Âm thanh.** Vào **Cài đặt → Âm thanh** để chỉnh Equalizer 10 băng tần
(±12 dB), bật Gapless hoặc đặt Crossfade từ 0 đến 10 giây. Gapless được bật
mặc định và nối PCM từ bài kế tiếp khi tệp đã nạp sẵn. Crossfade mặc định là
3 giây cho cấu hình mới. App cũng trộn khi bấm **Bài sau** nếu bài đó đã nạp sẵn.
Thời gian trộn được rút ngắn nếu một trong hai bài có ít âm thanh sẵn để trộn.
**Crossfade thích ứng** tự điều chỉnh đường cong trộn theo độ tương quan giữa
hai tín hiệu để giảm hụt âm lượng và giữ mức đỉnh trong đoạn chồng tiếng.
Chế độ này chạy ngay trên máy và mặc định có hiệu lực khi thời lượng Crossfade
lớn hơn 0. Tắt công tắc để dùng đường cong tuyến tính.

Bật **Căn nhịp khi chuyển bài** để tự động căn phách giữa cuối bài trước và đầu
bài sau, đồng thời chuyển dải bass giữa hai bài trong đoạn chồng tiếng. App phân
tích PCM trên máy. Khi tín hiệu nhịp thiếu rõ ràng hoặc tempo lệch nhiều, app
dùng chế độ Crossfade đã chọn. Nút **Bài sau** vẫn dùng chuyển âm thông thường.

ReplayGain mặc định tắt. Khi bật, app đọc gain theo từng bài hoặc đo trong
nền nếu tệp chưa có thẻ, kể cả nhạc tải từ YouTube. Kết quả đo được lưu trong
phiên chạy và có thể được áp dụng sau khi bài đã bắt đầu. App phát qua một
luồng PCM stereo 48 kHz, dùng FFmpeg và ffprobe đi kèm bản đóng gói. Khi chạy
từ mã nguồn, đặt hai công cụ trong thư mục `ffmpeg/` hoặc trên `PATH`.

---

## Tài liệu thiết kế

`docs/superpowers/specs/` là thiết kế, `docs/superpowers/plans/` là kế hoạch thực thi.
Mỗi bản ghi lại cả những chỗ **thực tế khác kế hoạch** — phần đó thường đáng đọc nhất.

`docs/superpowers/notes/moi-truong.md` giữ các phép đo thật: dung lượng bản đóng gói,
những lỗi chỉ lộ khi chạy bản đã đóng băng, và lý do yt-dlp vẫn cần `ffprobe`.
