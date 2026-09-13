# Thiết kế 4b: Màn hình Cài đặt

Ngày: 2026-09-13
Trạng thái: đã duyệt
Tiếp nối: `2026-09-13-ngon-ngu-hinh-anh-design.md` (4a, đã xong), `2026-09-13-trinh-phat-nhac-offline-design.md` (thiết kế tổng, mục 13)

## 1. Mục tiêu

Lấp khoảng trống cuối cùng so với thiết kế tổng: ba quyết định ở mục 13 đã chốt nhưng chưa làm, và ba công tắc hiện chỉ sửa được bằng cách mở `config.json` bằng tay — khá bất tiện cho một app đã đóng gói portable.

Tiêu chí thành công: sau bản này không còn lúc nào phải mở `config.json` bằng tay nữa.

## 2. Phạm vi

**Có:**
- Đổi thư mục nhạc, kèm chuyển file thật
- Hiện số bài và tổng dung lượng thư viện
- Ô nhập khoá YouTube API
- Ba công tắc: phím media, LocalServer, theo dõi clipboard
- Nút sao chép token cho extension
- Nút Dọn thư viện — lệnh `don` hiện chỉ có ở CLI
- Mục Cài đặt ở cuối thanh bên

**Không có:**
- Chọn thư mục nhạc lúc chạy lần đầu. Thiết kế tổng có nhắc, nhưng một hộp thoại chặn ngay lần mở đầu là thứ người dùng bấm bừa cho xong. Mặc định hợp lý cộng với một chỗ đổi được thì tốt hơn.
- Chọn chất lượng tải, giới hạn dung lượng — thiết kế tổng đã chốt là không làm.
- Chủ đề sáng.

## 3. Hai sự thật đã đo, làm đổi hẳn thiết kế

### 3.1 Đổi thư mục nhạc KHÔNG cần cập nhật database

Thiết kế tổng viết: *"đổi thư mục thì di chuyển file và cập nhật database"*.

Vế sau là thừa. `file_path` trong bảng `tracks` lưu **tương đối** so với `music_dir` — xem `library.py` chỗ `file_path=str(tep.relative_to(self.paths.music_dir))`. Mọi chỗ đọc đều ghép lại bằng `self.paths.music_dir / track.file_path`.

Nên đổi thư mục chỉ là: chuyển file, rồi đổi một đường dẫn. Không câu SQL nào phải chạy. Rủi ro mất dữ liệu thu về đúng một việc: chuyển file.

### 3.2 Đổi được lúc đang chạy, không phải khởi động lại

`TaiWorker` nhận `music_dir` **mỗi lần giao việc**, đọc tươi từ `library.paths.music_dir`. Không có bản sao lâu dài nào khác trong app.

Nên `library.paths` là nguồn duy nhất: gán một `AppPaths` mới vào đó là cả app đổi theo. `AppPaths` có `frozen=True` nên không sửa tại chỗ được — phải tạo instance mới, và đó là điều tốt: không ai lỡ tay sửa một phần.

## 4. Kiến trúc

### 4.1 Cho `music_dir` đổi được

`config.json` thêm khoá `music_dir`, mặc định chuỗi rỗng nghĩa là "dùng mặc định như hiện nay".

```python
# paths.py
def ap_dung_music_dir(paths: AppPaths, duong: str) -> AppPaths
```

Chuỗi rỗng hoặc đường dẫn lạ thì trả nguyên `paths` — không đoán, và không bao giờ làm app không mở được vì một dòng config hỏng.

`cli.main` gọi nó ngay sau `load_config`, trước khi dựng `Library`. `paths.py` **không được import `config.py`**: `config.py` đã import `paths.py`, thêm chiều ngược lại là vòng import.

### 4.2 Việc chuyển file tách thành module thuần

`src/musicplayer/chuyen_thu_muc.py`, không dính Qt, nên test được kín.

```python
@dataclass
class KetQuaChuyen:
    ok: bool
    so_file: int = 0
    tong_byte: int = 0
    ly_do: str = ""

def kiem_truoc(nguon: Path, dich: Path) -> str
def chuyen(nguon: Path, dich: Path, bao_tien_trinh=None) -> KetQuaChuyen
```

`kiem_truoc` trả chuỗi lý do từ chối, hoặc chuỗi rỗng nếu đi tiếp được. Bốn luật, kiểm **trước khi** động vào file nào:

| Từ chối khi | Vì sao |
|---|---|
| Đích trùng nguồn | không có gì để làm |
| Đích nằm trong nguồn | chuyển thư mục vào chính nó, chép vô hạn |
| Đích đã có file | trộn hai thư viện vào nhau thì không gỡ ra được |
| Ổ đĩa không đủ chỗ | chép rồi mới biết thiếu thì đã dở dang |

`chuyen` chép từng file sang thư mục tạm cạnh đích, đếm số file và tổng byte, so với nguồn. **Khớp mới đổi tên thư mục tạm thành đích và xoá nguồn.** Lệch thì xoá thư mục tạm, giữ nguyên nguồn, trả lý do.

Dùng thư mục tạm chứ không chép thẳng vào đích: đứt giữa chừng mà đã chép thẳng thì đích còn lại một đống file dở, và lần sau luật "đích đã có file" sẽ chặn người dùng thử lại.

### 4.3 Hai luật chặn ở tầng giao diện

**Không cho đổi thư mục khi đang phát nhạc.** Windows khoá file đang mở; chép thì được nhưng xoá nguồn sẽ hỏng, để lại thư viện nằm rải hai nơi.

**Không cho đổi thư mục khi hàng đợi còn bài đang tải.** Worker đã nhận `music_dir` cũ, nên bài tải xong sẽ rơi vào thư mục cũ sau khi đã chuyển.

Cả hai hiện thông báo nói rõ phải làm gì, không phải nút xám không giải thích.

### 4.4 Trang Cài đặt

`src/musicplayer/ui/settings_page.py`, một trang trong `QStackedWidget` sẵn có — cùng lối với trang Tìm nhạc ở 4a.

Bốn nhóm, mỗi nhóm có tiêu đề:

| Nhóm | Nội dung |
|---|---|
| Thư viện | đường dẫn thư mục nhạc + nút Đổi, dòng "N bài · X MB", nút Dọn |
| Tải nhạc | ô khoá YouTube API, che ký tự, có nút hiện |
| Tích hợp | công tắc LocalServer + nút Sao chép token, công tắc theo dõi clipboard |
| Bàn phím | công tắc phím media toàn cục |

**Đổi là lưu ngay, không có nút Lưu.** Một nút Lưu tạo ra trạng thái "đã đổi nhưng chưa lưu" mà người dùng phải nhớ. Ngoại lệ: khoá API lưu khi rời ô, vì lưu từng ký tự là vô nghĩa.

Ghi config phải **đọc lại từ đĩa rồi mới ghi**, đúng bài học ở `main_window.closeEvent`: ghi đè bằng dict đang giữ trong bộ nhớ đã từng xoá sạch `server_token`.

**Công tắc phím media cần mở lại app mới có tác dụng** — `RegisterHotKey` chiếm phím lúc khởi động. Ghi chú ngay dưới công tắc, không để người dùng tự đoán.

### 4.5 Dung lượng thư viện

Cộng kích thước mọi file trong `music_dir`, không cộng theo bản ghi database: file mồ côi cũng chiếm chỗ thật, và đó chính là lúc người dùng cần biết để bấm Dọn.

Tính ở luồng nền nếu thư viện lớn? Không. Một `rglob` trên vài nghìn file mất vài chục mili giây. Thêm một luồng cho việc đó là phức tạp hoá không đổi lấy gì.

## 5. Hai chỗ dễ hỏng im lặng

### 5.1 Ghi config đè mất khoá của người khác

Đã xảy ra thật một lần ở `main_window.closeEvent` và xoá sạch `server_token`. Trang Cài đặt ghi config nhiều hơn mọi chỗ khác trong app, nên phải có **một hàm ghi duy nhất** làm đọc-sửa-ghi, và test khẳng định ghi một khoá không đụng tới khoá khác.

### 5.2 Đổi thư mục xong mà `library.paths` không đổi theo

Chuyển file thành công nhưng quên gán `AppPaths` mới thì app vẫn trỏ vào thư mục cũ đã bị xoá — và thư viện trông như mất sạch. Test phải khẳng định sau khi đổi, `library.paths.music_dir` là đường mới.

## 6. Kiểm thử

| Khối | Kiểm cái gì | Cần gì |
|---|---|---|
| `ap_dung_music_dir` | chuỗi rỗng và đường lạ đều trả nguyên paths | không |
| `kiem_truoc` | bốn luật từ chối, mỗi luật một test | thư mục tạm |
| `chuyen` | chép đủ, xoá nguồn, số file và byte khớp | thư mục tạm |
| `chuyen` | hỏng giữa chừng thì nguồn còn nguyên, đích sạch | thư mục tạm + lỗi giả |
| `chuyen` | không đủ dung lượng thì từ chối trước khi chép | giả `disk_usage` |
| ghi config | ghi một khoá không đụng khoá khác | thư mục tạm |
| trang Cài đặt | mỗi công tắc ghi đúng khoá | pytest-qt |
| trang Cài đặt | đang phát hoặc đang tải thì chặn đổi thư mục | pytest-qt |
| trang Cài đặt | đổi xong thì `library.paths.music_dir` là đường mới | pytest-qt |
| dung lượng | cộng cả file mồ côi | thư mục tạm |

## 7. Thứ tự công việc

| Task | Nội dung | Vì sao ở vị trí này |
|---|---|---|
| 1 | `music_dir` trong config + `ap_dung_music_dir` | nền, không có nó thì không có gì để đổi |
| 2 | `chuyen_thu_muc.py` | thuần tuý, test kín được, phần rủi ro nhất |
| 3 | Hàm ghi config đọc-sửa-ghi | cần trước khi trang Cài đặt ghi bất cứ gì |
| 4 | Trang Cài đặt: bốn nhóm, chưa nối đổi thư mục | khối lớn nhất |
| 5 | Nối đổi thư mục vào trang, có luồng nền và hai luật chặn | cần Task 2 và 4 |
| 6 | Mục Cài đặt ở thanh bên | cuối, khi trang đã dùng được |
| 7 | Build lại, chạy thật, chụp màn hình | chứng minh toàn bộ |

## 8. Sau bản này

Thiết kế tổng hết chỗ trống. Những thứ đã cố tình để ngoài phạm vi bản đầu vẫn nằm ngoài: playlist tự tạo, đồng bộ playlist từ YouTube, lời bài hát, giao diện lưới album, sửa metadata thủ công.

Nhắc lại giới hạn đã ghi từ thiết kế 2a: **equalizer sẽ không làm được với `QMediaPlayer`**. Muốn có thì phải thay tầng âm thanh, và lớp vỏ `Player` mỏng chính là chỗ để thay.
