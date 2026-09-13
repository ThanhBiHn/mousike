# Thiết kế 3b: Đường vào từ ngoài

Ngày: 2026-09-13
Trạng thái: chờ duyệt
Tiếp nối: `2026-09-13-trinh-phat-nhac-offline-design.md` (thiết kế tổng, mục 5.4, 5.5, 9), `2026-09-13-hang-doi-tai-design.md` (3a, đã xong)

## 1. Mục tiêu

Thêm nhạc vào thư viện mà không phải mở app: bấm một nút ngay trên trang YouTube, hoặc copy link rồi bấm vào thông báo hiện ở khay.

Tiêu chí thành công: đang xem một video trên YouTube, bấm nút "Thêm vào thư viện" cạnh nút Like, bài đó xuất hiện ở mục "Đang tải" của app và tải xong vào thư viện. Copy một link YouTube thì khay hiện thông báo hỏi, bấm vào là xếp hàng.

## 2. Phạm vi

Kế hoạch 3 chia ba. Bản này là **3b — đường vào từ ngoài**.

**Có:**
- `LocalServer` cổng 47823, chỉ bind `127.0.0.1`
- Token ngẫu nhiên sinh lần đầu, lấy qua mục khay "Sao chép token"
- Extension Chrome (Manifest v3), nạp thủ công
- Theo dõi clipboard, hỏi trước khi tải
- Khoá config bật tắt từng thứ

**Không có (để 3c):**
- Cập nhật yt-dlp lúc chạy, đóng gói portable bằng PyInstaller

## 3. Kiến trúc

```
Extension Chrome
  content script --tin nhan--> service worker --HTTP--> LocalServer --+
                                                                      |
ClipboardWatcher ------------------------------------------------------+
                                                                      v
                                                        DownloadManager.them
```

Cả ba chỉ làm một việc: đẩy video ID vào hàng đợi của 3a. Không khối nào tự tải, không khối nào chạm database.

### Tổ chức file

| File | Trách nhiệm |
|---|---|
| `src/musicplayer/url_parse.py` | `video_id_tu_url`. Python thuần. |
| `src/musicplayer/local_server.py` | `LocalServer`, `CauNoi` |
| `src/musicplayer/ui/clipboard_watcher.py` | `ClipboardWatcher` |
| `extension/manifest.json` | Manifest v3 |
| `extension/background.js` | Service worker gọi HTTP |
| `extension/content.js` | Chèn nút vào trang YouTube |
| `extension/options.html`, `extension/options.js` | Trang dán token |
| `src/musicplayer/config.py` | Sửa: ba khoá mới |
| `src/musicplayer/ui/tray.py` | Sửa: mục "Sao chép token" |
| `src/musicplayer/cli.py` | Sửa: khởi tạo server và clipboard |

### 3.1 Bóc video ID ở một chỗ duy nhất

```python
def video_id_tu_url(text: str) -> str | None
```

Nhận dạng `youtube.com/watch?v=`, `youtu.be/`, `music.youtube.com/watch?v=`, kèm tham số thừa như `&list=` hay `&t=`. Trả `None` nếu không phải link YouTube.

**Extension gửi nguyên URL của trang chứ không tự bóc video ID.** Lý do là về kiểm thử: dự án chỉ có pytest, JavaScript nằm ngoài tầm với. Dồn việc bóc URL về Python nghĩa là một chỗ duy nhất, test một lần, và cả clipboard lẫn server cùng dùng. Phần JavaScript còn lại mỏng tới mức gần như không có logic nào đáng test.

### 3.2 LocalServer

`http.server.ThreadingHTTPServer` chạy trong một `QThread` vì `serve_forever` chặn luồng.

```python
class CauNoi(QObject):
    """Bac tin hieu tu luong server ve luong chinh."""
    yeu_cau_them = Signal(str)   # url


class LocalServer:
    def __init__(self, token: str, cau_noi: CauNoi, cong: int = 47823)
    def bat_dau(self) -> bool     # False neu cong da bi chiem
    def dung(self) -> None
```

**Bộ xử lý HTTP nằm ở luồng server nên không được gọi thẳng `DownloadManager`** — đúng bài học SQLite của 2b-1. Nó phát tín hiệu `yeu_cau_them`; Qt tự dùng kết nối kiểu hàng đợi đưa về luồng chính, và ở đó mới xếp hàng.

Server trả `202` ngay, không chờ kết quả tải. Extension không cần biết bài có trùng hay không — mục "Đang tải" mới là chỗ hiển thị việc đó.

**Cột `source` giữ nguyên giá trị `queue` cho mọi bài qua hàng đợi**, không tách thành `extension` và `clipboard` như bảng ở mục 6 thiết kế tổng gợi ý. Tách ra sẽ cần thêm một cột vào `download_queue` và luồn giá trị đó qua ba tầng, trong khi không chỗ nào trong app đọc `source` cả. Khi nào có thứ thật sự dùng tới nó thì thêm.

| Đường | Việc |
|---|---|
| `GET /ping` | trả `200` kèm `{"ok": true}` để extension biết app đang chạy |
| `POST /add` | body `{"url": "..."}`, trả `202` |
| `OPTIONS /*` | preflight, trả đủ header CORS và PNA |

**Cổng bị chiếm thì `bat_dau` trả `False`.** App vẫn chạy bình thường, chỉ ghi log và extension sẽ báo "App chưa chạy". Không được làm sập app vì một cổng bận.

### 3.3 Bảo mật, và chỗ tài liệu thiết kế tự mâu thuẫn

Thiết kế tổng nói: *"chỉ chấp nhận yêu cầu có header `Origin` là `https://www.youtube.com` hoặc `https://music.youtube.com`"*.

Nhưng để service worker của extension gọi — cách duy nhất tránh được Private Network Access, xem mục 3.4 — thì `Origin` sẽ là `chrome-extension://<id>`, **không phải** youtube.com. Luật đó sẽ chặn đúng cái extension mà nó được viết ra để phục vụ.

Đảo lại thứ tự ai là cửa chính:

- **Token là cửa thật.** Bắt buộc ở mọi yêu cầu `POST`, gửi qua header `X-MusicPlayer-Token`. So sánh bằng `hmac.compare_digest` để không rò rỉ qua thời gian phản hồi. Thiếu hoặc sai thì `403`.
- **`Origin` là lớp phụ.** Nếu header có mặt thì phải khớp `https://www.youtube.com`, `https://music.youtube.com`, hoặc bắt đầu bằng `chrome-extension://`. Trình duyệt tự đặt header này và trang web không giả được, nên nó vẫn đáng giữ.

Lập luận gốc của tài liệu vẫn đúng nguyên: mọi trang web trong trình duyệt đều gọi được `localhost`, nên Origin một mình là không đủ.

Token sinh bằng `secrets.token_urlsafe(32)` lần đầu chạy, lưu vào `config.json` khoá `server_token`.

### 3.4 Private Network Access

Chrome hiện đại coi `fetch` từ trang công cộng vào `127.0.0.1` là yêu cầu **từ mạng công cộng vào mạng riêng**, và bắt phải có preflight kèm `Access-Control-Request-Private-Network`. Làm thiếu thì yêu cầu hỏng mà gần như không có thông báo gì để lần ra.

Hai lớp phòng:

1. **Gọi từ service worker, không từ content script.** Yêu cầu xuất phát từ origin của extension với `host_permissions` thì không vướng CORS của trang. Đây là khuôn chuẩn của Manifest v3.
2. **Server vẫn trả đủ header PNA** (`Access-Control-Allow-Private-Network: true`) để phòng trường hợp Chrome siết thêm.

### 3.5 ClipboardWatcher

```python
class ClipboardWatcher(QObject):
    HET_HAN_GIAY = 8

    yeu_cau_hoi = Signal(str, str)   # video_id, url
    def __init__(self, clipboard, parent=None)
    def bat_dau(self) -> None
    def dung(self) -> None
    def xac_nhan(self) -> str | None   # tra video_id dang cho, hoac None
```

Nghe `QClipboard.dataChanged`. Khớp link YouTube thì phát `yeu_cau_hoi`; tầng nối hiện bong bóng ở khay. Bấm vào bong bóng thì gọi `xac_nhan()` và xếp hàng.

**Không bao giờ tự tải mà không hỏi**, đúng thiết kế tổng: người ta copy link vì nhiều lý do khác nhau.

Hai chi tiết dễ vấp:

- **Clipboard bắn tín hiệu rất nhiều.** Copy một link rồi copy lại chính nó sẽ hỏi hai lần. Nhớ link vừa hỏi và bỏ qua nếu trùng.
- **`messageClicked` của khay không cho biết bấm vào thông báo nào.** Nên `ClipboardWatcher` tự giữ video ID đang chờ, và một `QTimer` 8 giây xoá nó đi. Không có cái đó thì bấm vào một thông báo cũ sẽ tải nhầm bài.

### 3.6 Extension Chrome

Manifest v3, không đăng lên Chrome Web Store, nạp thủ công qua chế độ nhà phát triển.

| File | Việc |
|---|---|
| `manifest.json` | quyền chỉ `https://www.youtube.com/*` và `https://music.youtube.com/*`, cộng `host_permissions` cho `http://127.0.0.1:47823/*` |
| `content.js` | chèn nút "Thêm vào thư viện" cạnh nút Like; bấm thì gửi `location.href` cho service worker |
| `background.js` | nhận tin nhắn, đọc token từ `chrome.storage`, gọi `POST /add` |
| `options.html` + `options.js` | ô dán token, lưu vào `chrome.storage.local` |

Phản hồi trên nút: `202` thì đổi nhãn thành "Đã thêm" trong 3 giây; không kết nối được thì "App chưa chạy"; `403` thì "Token sai".

**Extension không tải gì cả** — nó chỉ là cái nút bấm gửi URL sang app. Đây cũng là lý do nó không cần quyền tải file hay truy cập mạng ngoài.

## 4. Cấu hình

Thêm ba khoá vào `DEFAULTS` của `config.py`:

| Khoá | Mặc định | Ý nghĩa |
|---|---|---|
| `server_token` | `""` | Sinh lần đầu chạy nếu còn rỗng |
| `local_server_enabled` | `true` | Bật `LocalServer` |
| `clipboard_watch_enabled` | `true` | Bật theo dõi clipboard |

Thêm mục "Sao chép token" vào menu khay: bấm thì token vào clipboard, dán thẳng vào trang tuỳ chọn của extension. Không phải mở file, không phải gõ lại chuỗi dài.

`TrayIcon` chỉ thêm một tín hiệu `yeu_cau_sao_chep_token()` và một `QAction`, đúng khuôn đã dùng từ 2b-2: widget phát ý định, tầng nối trong `command_gui` mới quyết định ý định đó làm gì. `TrayIcon` không được tự đọc config.

## 5. Kiểm thử

| Khối | Kiểm cái gì | Cần gì |
|---|---|---|
| `video_id_tu_url` | mọi dạng link, tham số thừa, chuỗi không phải link | không |
| `LocalServer` | gọi HTTP thật vào `127.0.0.1` | không cần Qt widget |
| `ClipboardWatcher` | khớp link, bỏ qua trùng, hết hạn 8 giây | clipboard giả |
| Mục khay | bấm "Sao chép token" thì token vào clipboard | offscreen |

Test `LocalServer` phải phủ: thiếu token `403`, sai token `403`, Origin lạ `403`, JSON hỏng `400`, URL không phải YouTube `400`, `/ping` trả `200`, preflight trả đủ header PNA, và cổng bị chiếm thì `bat_dau` trả `False` chứ không ném.

**Phần JavaScript không có test tự động, và tôi nói trước điều đó.** Dự án chỉ có pytest; thêm cả một bộ công cụ test JS cho ~50 dòng là mất cân đối. Bù lại, thiết kế ở mục 3.1 đã dồn toàn bộ logic bóc URL về Python, nên phần JavaScript còn lại chỉ là lấy `location.href`, gửi tin nhắn, đổi nhãn nút. Nó phải thử bằng tay.

Mở rộng `tests/test_offline.py`: bật `LocalServer` không được chạm mạng ngoài.

## 6. Rủi ro

**Rủi ro 1: Private Network Access chặn extension.** Đã nói ở mục 3.4, có hai lớp phòng. Chỉ kiểm chứng được bằng cách thử thật trong Chrome.

**Rủi ro 2: cổng 47823 bị chiếm.** `bat_dau` trả `False`, app vẫn chạy, ghi log.

**Rủi ro 3: nút trên trang YouTube biến mất.** YouTube đổi bố cục thường xuyên; bộ chọn CSS tìm nút Like sẽ hỏng theo. Xử lý bằng `MutationObserver` chèn lại khi trang đổi, và nếu không tìm thấy chỗ thì thôi, không ném lỗi ra console. Đây là loại hỏng phải chấp nhận — cùng loại với việc yt-dlp hỏng theo đợt.

## 7. Thứ tự công việc

| Task | Nội dung | Vì sao ở vị trí này |
|---|---|---|
| 1 | Token trong config, mục khay "Sao chép token" | cả server lẫn extension đều cần |
| 2 | `video_id_tu_url` và `ClipboardWatcher` | dùng cùng hàm bóc URL mà chưa cần HTTP |
| 3 | `LocalServer` | cần token của Task 1 và hàm bóc của Task 2 |
| 4 | Extension Chrome | cần server để gọi |
| 5 | Nối vào lệnh `gui`, chạy thử bằng tay | cần tất cả |

Task 2 đặt trước Task 3 có chủ đích: nó chứng minh hàm bóc URL đúng trước khi thêm một tầng mạng lên trên. Hỏng ở tầng nào sẽ rõ ngay.

## 8. Sau bản này

**3c** — cập nhật yt-dlp lúc chạy với cờ `--use-bundled-ytdlp` để quay về bản cũ, và đóng gói portable bằng PyInstaller ở chế độ một thư mục. Đây là phần rủi ro nhất cả dự án: đóng băng PySide6 cùng cơ chế nạp plugin của yt-dlp rất dễ vỡ.
