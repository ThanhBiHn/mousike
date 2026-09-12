# Thiết kế: Trình phát nhạc offline tải từ YouTube

Ngày: 2026-09-13
Trạng thái: chờ duyệt

## 1. Mục tiêu

Một ứng dụng desktop Windows dùng cá nhân, cho phép tìm nhạc theo tên bài, tải về máy, và phát offline hoàn toàn không cần mạng. App chạy nền dưới khay hệ thống, nhạc tiếp tục phát khi cửa sổ bị ẩn.

Tiêu chí thành công: gõ tên một bài hát và có file nhạc trong thư viện trong vòng dưới một phút; sau đó nghe được bài đó khi rút mạng hoàn toàn.

## 2. Ràng buộc và rủi ro đã biết

**Điều khoản dịch vụ.** Việc tải nội dung từ YouTube nằm ngoài điều khoản sử dụng của nền tảng. Dự án này dùng cá nhân, không phân phối, không chia sẻ file. Không công khai mã nguồn.

**PO Token.** Mỗi yêu cầu tải cần một Proof-of-Origin Token gắn với video, hết hạn nhanh và gắn với phiên làm việc. Giải pháp đã chọn: provider `yt-dlp-getpot-wpc`, sinh token bằng trình duyệt Chrome/Chromium có sẵn trên máy. Yêu cầu yt-dlp từ 2025.09.26 trở lên.

**SABR.** Giao thức streaming mới của YouTube có thể trả về dữ liệu hỏng ở bước ghép file. Xử lý bằng cách thử lần lượt nhiều client của yt-dlp.

**Hỏng theo đợt.** yt-dlp hỏng diện rộng vài lần mỗi năm khi YouTube thay đổi backend. App phải tự kiểm tra và cập nhật yt-dlp.

**Kỳ vọng thực tế.** Khoảng 90–95% bài nhạc phổ thông tải được. Video giới hạn độ tuổi, chặn theo quốc gia, hoặc bảo vệ bằng DRM sẽ không tải được.

## 3. Công nghệ và nơi tải

### Cần cài trên máy phát triển

| Thành phần | Phiên bản | Nguồn |
|---|---|---|
| Python | 3.14.x | https://www.python.org/downloads/windows/ |
| ffmpeg | bản release mới nhất | https://www.gyan.dev/ffmpeg/builds/ |
| Chrome hoặc Chromium | bất kỳ bản hiện hành | https://www.google.com/chrome/ |
| Git (tuỳ chọn) | mới nhất | https://git-scm.com/downloads |

Về Python: bản ổn định mới nhất tính đến đầu tháng 9/2026 là 3.14.7, phát hành ngày 5/8/2026. Python 3.15 mới ở giai đoạn rc2 nên chưa dùng. Không dùng Python 3.10 vì dòng này hết vòng đời vào tháng 10/2026 và yt-dlp đã nâng phiên bản khuyến nghị tối thiểu lên 3.11 vì lý do đó.

Về ffmpeg: chọn gói `ffmpeg-release-essentials.7z` của gyan.dev, đủ dùng cho việc tách audio. Bản BtbN cũng được nhưng yêu cầu Windows 10 22H2 trở lên, trong khi bản essentials của gyan.dev chạy từ Windows 7. Không cần thêm ffmpeg vào PATH hệ thống — app trỏ thẳng vào file `ffmpeg.exe` trong thư mục của nó.

### Cài bằng pip

```
pip install PySide6 yt-dlp yt-dlp-getpot-wpc google-api-python-client pyinstaller pytest
```

| Gói | Vai trò | Trang gói |
|---|---|---|
| PySide6 | Giao diện Qt và phát nhạc | https://pypi.org/project/PySide6/ |
| yt-dlp | Tải nhạc | https://pypi.org/project/yt-dlp/ |
| yt-dlp-getpot-wpc | Sinh PO Token qua Chrome | https://pypi.org/project/yt-dlp-getpot-wpc/ |
| google-api-python-client | Gọi YouTube Data API | https://pypi.org/project/google-api-python-client/ |
| pyinstaller | Đóng gói ra exe | https://pypi.org/project/pyinstaller/ |
| pytest | Kiểm thử | https://pypi.org/project/pytest/ |

Ghim phiên bản của tất cả, trừ yt-dlp — xem mục 12 để biết lý do.

Lưu ý phiên bản: bản yt-dlp ổn định mới nhất phát hành ngày 19/8/2026, chính là bản vá cho đợt lỗi 403 diện rộng hồi tháng 8. Provider `yt-dlp-getpot-wpc` yêu cầu yt-dlp từ 2025.09.26 trở lên và bắt buộc có Chrome hoặc Chromium trên máy; khi cài đúng, nó tự động được gọi mỗi khi yt-dlp cần token, và sẽ mở một trình duyệt trong lúc chạy để sinh token.

### Khoá YouTube Data API

Tạo tại https://console.cloud.google.com — tạo project mới, bật YouTube Data API v3, tạo API key. Miễn phí, hạn mức 10.000 đơn vị mỗi ngày, mỗi lượt tìm kiếm tốn 100 đơn vị, tức khoảng 100 lượt tìm mỗi ngày.

Khoá lưu trong `config.json`, không hardcode trong mã nguồn.

### Máy chỉ chạy app thì cần gì

Không cần Python, không cần ffmpeg, không cần Node.js, không cần Docker. Tất cả đã nằm trong thư mục app. Chỉ cần Chrome cho tính năng tải; nếu chỉ nghe nhạc offline thì không cần gì cả.

## 4. Phạm vi bản đầu tiên

**Có:**
- Tìm bài theo tên qua YouTube Data API, hiện danh sách kết quả để chọn
- Tải về kèm ảnh bìa và metadata đã chuẩn hoá
- Extension Chrome: nút "Thêm vào thư viện" trên trang YouTube
- Theo dõi clipboard: phát hiện link YouTube được copy
- Thư viện với tìm kiếm tiếng Việt không dấu
- Phát nhạc: hàng đợi, phát/dừng, bài trước, bài sau, tua, âm lượng, lặp, ngẫu nhiên
- Thu về khay hệ thống, ẩn khỏi Alt+Tab, phím media toàn cục
- Nhớ bài đang nghe và vị trí giây khi tắt app

**Không có (để sau):**
- Playlist tự tạo
- Đồng bộ playlist từ YouTube
- Lời bài hát
- Equalizer
- Giao diện lưới album
- Sửa metadata thủ công

## 5. Kiến trúc

Bốn khối, phụ thuộc một chiều. Giao diện gọi xuống ba khối lõi; ba khối lõi không biết gì về giao diện và không gọi lẫn nhau.

```
                    Giao diện Qt
                         |
         +---------------+---------------+
         |               |               |
   YouTubeSource      Library         Player
```

Hai đường vào bổ sung nằm cạnh giao diện, cả hai đều chỉ đẩy video ID vào cùng một hàng đợi tải:

```
   Extension Chrome ---> LocalServer ---+
                                        +---> hàng đợi tải ---> YouTubeSource
   ClipboardWatcher --------------------+
```

### 5.1 YouTubeSource

Khối duy nhất được phép chạm vào yt-dlp và YouTube Data API. Giao diện không biết yt-dlp tồn tại.

Giao diện công khai:

- `search(query: str) -> list[SearchResult]` — gọi Data API, trả về tối đa 8 kết quả kèm video ID, tiêu đề, tên kênh, thời lượng, lượt xem, URL ảnh thumbnail
- `download(video_id: str, dest_dir: Path) -> DownloadResult` — tải audio chất lượng cao nhất, trả về đường dẫn file, metadata thô, đường dẫn ảnh bìa
- `health_check() -> HealthStatus` — thử lấy metadata một video công khai cố định, trả về trạng thái sống/chết kèm lý do

Chiến lược tải: thử lần lượt danh sách client của yt-dlp theo thứ tự cấu hình được. Bài hỏng ở client này thì thử client tiếp theo trước khi báo thất bại. Danh sách client để trong file cấu hình, không hardcode, để khi YouTube đổi thì sửa được mà không cần build lại.

Lọc kết quả tìm kiếm: loại bỏ video dài trên 15 phút và video có tiêu đề chứa các từ khoá lặp ("1 hour", "loop", "nightcore", "sped up") trừ khi người dùng tắt bộ lọc.

### 5.2 Library

Quản lý SQLite và thư mục nhạc. Không tải, không phát.

- `add(download_result) -> Track` — chuẩn hoá metadata, lưu file vào đúng vị trí, ghi database
- `exists(video_id) -> bool` — chống tải trùng
- `search(query: str) -> list[Track]` — tìm không dấu
- `all_tracks() -> list[Track]`
- `remove(track_id, delete_file: bool)`
- `cleanup_orphans()` — dọn file không có trong database và bản ghi không có file

### 5.3 Player

Bọc `QMediaPlayer`. Chỉ phát file từ ổ cứng. Không truy cập mạng, không đọc database.

- `play(file_path)`, `pause()`, `resume()`, `stop()`
- `seek(ms)`, `set_volume(0-100)`
- `set_queue(list[Track])`, `next()`, `previous()`
- Tín hiệu: `track_finished`, `position_changed`, `state_changed`

Phần này phải chạy được kể cả khi `YouTubeSource` hỏng hoàn toàn.

### 5.4 LocalServer

HTTP server nhỏ, chỉ bind vào `127.0.0.1`, cổng cố định 47823.

- `POST /add` với body `{"videoId": "..."}` — đẩy vào hàng đợi tải, trả về 202
- `GET /ping` — để extension biết app có đang chạy không

Bảo mật: chỉ chấp nhận yêu cầu có header `Origin` là `https://www.youtube.com` hoặc `https://music.youtube.com`. Kèm thêm một token ngẫu nhiên sinh lần đầu, lưu trong file cấu hình, extension đọc từ trang tuỳ chọn của nó và gửi kèm mỗi yêu cầu. Không có token thì trả 403. Lý do: mọi trang web trong trình duyệt đều gọi được `localhost`, nên chỉ kiểm tra Origin là chưa đủ.

### 5.5 ClipboardWatcher

Lắng nghe tín hiệu `dataChanged` của `QClipboard`. Khi nội dung khớp mẫu link YouTube, hiện một thông báo ở khay hệ thống hỏi có tải không. Bấm vào thông báo thì đẩy vào hàng đợi. Bỏ qua sau 8 giây nếu không ai bấm.

Có tuỳ chọn tắt trong phần cài đặt, mặc định bật. Không tự động tải mà không hỏi — người dùng copy link vì nhiều lý do khác nhau.

## 6. Mô hình dữ liệu

### tracks

| Cột | Kiểu | Ghi chú |
|---|---|---|
| id | INTEGER PK | |
| video_id | TEXT UNIQUE | chống trùng |
| title | TEXT | đã chuẩn hoá |
| artist | TEXT | đã chuẩn hoá |
| title_norm | TEXT | không dấu, chữ thường, để tìm kiếm |
| artist_norm | TEXT | không dấu, chữ thường |
| duration_sec | INTEGER | |
| file_path | TEXT | tương đối so với thư mục nhạc |
| cover_path | TEXT | có thể null |
| source | TEXT | search / extension / clipboard |
| added_at | TEXT | ISO 8601 |

### download_queue

| Cột | Kiểu | Ghi chú |
|---|---|---|
| id | INTEGER PK | |
| video_id | TEXT | |
| title_hint | TEXT | để hiển thị trước khi có metadata |
| status | TEXT | pending / downloading / failed / done |
| error_code | TEXT | mã lỗi thật từ yt-dlp, null nếu chưa lỗi |
| error_message | TEXT | |
| attempts | INTEGER | |
| created_at | TEXT | |

Bản ghi failed không bao giờ bị xoá tự động.

### app_state

Bảng một dòng: `current_track_id`, `position_ms`, `volume`, `repeat_mode`, `shuffle`, `window_geometry`.

## 7. Tổ chức file và chế độ portable

App hỗ trợ hai chế độ. Chế độ portable là mặc định khi đóng gói, để có thể nén cả thư mục và chuyển sang máy khác.

### Chế độ portable

```
MusicPlayer/
  MusicPlayer.exe
  ffmpeg.exe
  data/
    db.sqlite3
    config.json
    covers/<video_id>.jpg
    logs/app.log
    ytdlp/          (bản yt-dlp cập nhật, xem mục 12)
  music/
    <Nghệ sĩ>/<Tên bài> [<video_id>].m4a
```

### Chế độ cài đặt

```
%APPDATA%/MusicPlayer/
  db.sqlite3
  config.json
  covers/
  logs/
  ytdlp/

<thư mục nhạc do người dùng chọn>/
  <Nghệ sĩ>/<Tên bài> [<video_id>].m4a
```

### Cách xác định chế độ

Lúc khởi động, app kiểm tra có thư mục `data` nằm cạnh file exe hay không. Có thì chạy portable và dùng luôn thư mục đó; không có thì dùng `%APPDATA%`. Không có cờ dòng lệnh, không có thiết lập — chỉ dựa vào sự tồn tại của thư mục, để việc nén và chuyển máy không cần thao tác gì thêm.

Đường dẫn nhạc trong database luôn lưu tương đối so với thư mục nhạc, nên đổi ổ đĩa hay đổi tên thư mục gốc đều không sao.

### Nén chuyển sang máy khác

Nén cả thư mục `MusicPlayer` thành một file zip, chép sang máy mới, giải nén, chạy. Nguyên vẹn cả nhạc, database, lịch sử nghe và cấu hình. Kích thước: khoảng 150 MB cho app cộng với thư viện nhạc, mỗi bài khoảng 4–8 MB.

Trước khi nén, app nên đóng hẳn (thoát từ menu khay hệ thống) để SQLite ghi xong và không để lại file `-wal` đang dở.

Video ID nằm trong tên file để có thể dựng lại database từ thư mục nhạc nếu database hỏng.

### Chuẩn hoá metadata

Tiêu đề YouTube thường ở dạng `[MV] Tên bài - Ca sĩ | Official Music Video 4K`. Quy tắc xử lý, áp dụng theo thứ tự:

1. Bỏ mọi cụm trong ngoặc vuông và ngoặc tròn chứa từ khoá: MV, Official, Audio, Lyrics, Video, HD, 4K, Visualizer
2. Cắt phần sau dấu `|` đầu tiên
3. Nếu còn dấu `-`, tách thành nghệ sĩ và tên bài; xác định vế nào là nghệ sĩ bằng cách so với tên kênh
4. Nếu không tách được, lấy tên kênh làm nghệ sĩ
5. Chuẩn hoá khoảng trắng, giữ nguyên dấu tiếng Việt

Cột `_norm` sinh bằng cách bỏ dấu Unicode (NFD rồi lọc ký tự kết hợp) và chuyển chữ thường.

## 8. Giao diện

Ba vùng cố định:

- Sidebar trái 170px: Tất cả bài hát, Nghe gần đây, Đang tải, danh sách playlist (rỗng ở bản đầu)
- Vùng giữa: ô tìm kiếm ở trên, danh sách bài hát bên dưới, mỗi dòng cao 44px gồm ảnh bìa 34px, tên bài, nghệ sĩ, thời lượng
- Thanh dưới cùng: ảnh bìa 44px, tên bài đang phát, nút điều khiển, thanh tua, âm lượng

Danh sách bài dùng `QListView` với `QStyledItemDelegate` tự vẽ. Toàn bộ màu sắc, khoảng cách, bo góc đặt trong một file QSS duy nhất để chỉnh giao diện không phải động vào code.

### Hành vi chạy nền

- `QApplication.setQuitOnLastWindowClosed(False)` — bắt buộc, nếu thiếu thì app chết khi bấm X
- Bấm X: lưu hình học cửa sổ vào `app_state`, ẩn cửa sổ, gỡ khỏi thanh tác vụ
- Khi hiện lại: khôi phục hình học đã lưu. Lý do: trên Windows, đổi cờ cửa sổ khiến Qt huỷ và tạo lại handle, làm mất vị trí và kích thước
- Icon khay: click trái mở lại cửa sổ; click phải ra menu gồm phát/dừng, bài trước, bài sau, thoát
- Tooltip icon khay hiện tên bài đang phát
- Lần đầu bấm X hiện thông báo "App vẫn đang chạy dưới khay hệ thống", chỉ hiện một lần
- Phím media toàn cục (play/pause, next, prev) đăng ký qua `RegisterHotKey` của Windows, hoạt động cả khi app đang ẩn

## 9. Extension Chrome

Manifest v3, khoảng 50 dòng, không đăng lên Chrome Web Store — nạp thủ công qua chế độ nhà phát triển.

- Quyền: chỉ `https://www.youtube.com/*` và `https://music.youtube.com/*`
- Content script chèn nút "Thêm vào thư viện" cạnh nút Like
- Bấm nút: lấy video ID từ URL, gửi `POST http://127.0.0.1:47823/add` kèm token
- Phản hồi: đổi nhãn nút thành "Đã thêm" trong 3 giây
- Nếu không kết nối được: hiện "App chưa chạy"
- Trang tuỳ chọn để dán token

Extension không tải gì cả — nó chỉ là cái nút bấm gửi ID sang app. Đây cũng là lý do nó không cần quyền tải file hay truy cập mạng ngoài.

## 10. Xử lý lỗi

Nguyên tắc: lỗi tải không bao giờ được ảnh hưởng tới phần nghe nhạc.

- Mỗi bài tải thất bại ghi vào `download_queue` với mã lỗi thật và số lần đã thử; hiện trong mục "Đang tải" kèm nút thử lại
- File tải dở dọn ngay, không để lại rác trong thư mục nhạc
- Lỗi định dạng hoặc token: tự thử client khác trước khi báo thất bại
- Lỗi giới hạn tốc độ (429): tạm dừng hàng đợi 5 phút rồi tự chạy lại
- Tối đa 2 bài tải song song
- Khởi động: kiểm tra yt-dlp có bản mới không, có thì cập nhật; kiểm tra Chrome có tồn tại không, không có thì hiện cảnh báo rằng tính năng tải sẽ không hoạt động kèm hướng dẫn cài — phần nghe nhạc vẫn chạy bình thường
- Mọi lỗi ghi vào `logs/app.log` kèm lệnh yt-dlp đầy đủ, để chẩn đoán được khi cần

## 11. Kiểm thử

- `Library`: test đơn vị với database tạm và vài file nhạc mẫu trong `tests/fixtures`. Bao gồm chuẩn hoá metadata, tìm kiếm không dấu, chống trùng, dọn file mồ côi. Không cần mạng
- `Player`: test đơn vị với file mẫu. Kiểm tra chuyển bài, tua, tín hiệu phát ra đúng
- `YouTubeSource`: test đánh dấu `@pytest.mark.network`, chạy thật với một video công khai. Đây là công cụ chẩn đoán chính — chạy một lệnh là biết yt-dlp còn sống hay đã hỏng
- `LocalServer`: test đơn vị, gồm cả trường hợp thiếu token và sai Origin phải trả 403

## 12. Đóng gói và cập nhật yt-dlp

PyInstaller ở chế độ một thư mục (không phải một file), để ffmpeg và thư mục `data` nằm cạnh exe. Kích thước dự kiến 120–160 MB.

### Mâu thuẫn cần xử lý

PyInstaller đóng băng mọi thư viện vào bản build, nhưng yt-dlp lại là thứ bắt buộc phải cập nhật được lúc chạy — hỏng theo đợt vài lần mỗi năm là chuyện bình thường, và phiên bản cũ là nguyên nhân số một của mọi lỗi tải.

### Cách giải quyết

App nạp yt-dlp theo thứ tự ưu tiên:

1. Thư mục `data/ytdlp` nếu tồn tại và có phiên bản mới hơn
2. Bản đóng gói kèm exe, dùng làm dự phòng

Lúc khởi động, app kiểm tra phiên bản mới nhất trên PyPI (không chặn giao diện, chạy nền). Có bản mới thì tải về `data/ytdlp` và dùng từ lần khởi động sau. Người dùng cũng bấm cập nhật thủ công được trong phần cài đặt.

Vì `data/ytdlp` nằm trong thư mục portable, bản cập nhật đi theo khi bạn nén chuyển sang máy khác — không phải cập nhật lại từ đầu.

Provider PO Token cài kèm bản build, không cần cập nhật riêng.

Trường hợp app nạp yt-dlp mới mà bị lỗi khởi động, có cờ dòng lệnh `--use-bundled-ytdlp` để quay về bản đóng gói. Đây là lối thoát khi một bản cập nhật hỏng.

## 13. Các quyết định nhỏ đã chốt

**Thư mục nhạc.** Hỏi người dùng lúc chạy lần đầu, gợi ý sẵn `%USERPROFILE%\Music\MusicPlayer`. Đổi được sau trong cài đặt; đổi thư mục thì di chuyển file và cập nhật database, không để lại bản sao.

**Chất lượng tải.** Luôn lấy luồng audio tốt nhất hiện có. Nếu luồng gốc đã là m4a thì giữ nguyên, không mã hoá lại; nếu là định dạng khác thì chuyển sang m4a bằng ffmpeg. Không cho chọn chất lượng ở bản đầu — một bài nhạc 4 phút chỉ khoảng 4–8 MB, tiết kiệm dung lượng không đáng để thêm một lựa chọn.

**Dung lượng thư viện.** Không giới hạn. Phần cài đặt hiện tổng dung lượng đang chiếm và số bài, để người dùng tự quyết khi nào cần dọn.
