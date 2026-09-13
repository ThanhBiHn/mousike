# Thiết kế 2b-2: Khay hệ thống và phím media

Ngày: 2026-09-13
Trạng thái: chờ duyệt
Tiếp nối: `2026-09-13-trinh-phat-nhac-offline-design.md` (thiết kế tổng, mục 8), `2026-09-13-giao-dien-qt-design.md` (2b-1, đã xong)

## 1. Mục tiêu

App chạy nền dưới khay hệ thống: bấm X thì cửa sổ ẩn đi chứ nhạc vẫn phát, và điều khiển được bằng phím media trên bàn phím kể cả khi cửa sổ đang ẩn.

Tiêu chí thành công: đang nghe nhạc, bấm X — nhạc vẫn chạy, icon vẫn nằm dưới khay, tooltip hiện tên bài đang phát. Bấm nút play/pause trên bàn phím thì nhạc dừng. Bấm vào icon khay thì cửa sổ hiện lại đúng chỗ cũ, đúng kích thước cũ.

## 2. Phạm vi

**Có:**
- Icon khay hệ thống, vẽ bằng code, có menu và tooltip
- Bấm X thì ẩn cửa sổ, không thoát app
- Nhớ vị trí và kích thước cửa sổ qua các lần đóng mở
- Thông báo một lần "app vẫn chạy dưới khay"
- Phím media toàn cục: play/pause, bài sau, bài trước
- Khoá `global_media_keys` trong config để tắt phím media

**Không có (để Kế hoạch 3):**
- Hàng đợi tải với thử lại, `LocalServer`, extension Chrome, theo dõi clipboard, tự cập nhật yt-dlp, đóng gói portable

**Không có (ngoài phạm vi bản đầu):**
- Playlist tự tạo, lời bài hát, equalizer, giao diện lưới album, sửa metadata thủ công

## 3. Kiến trúc

```
lenh gui
 ├ MainWindow (2b-1)     closeEvent gio an thay vi thoat
 ├ TrayIcon              icon, menu, tooltip
 └ MediaHotkeys          RegisterHotKey + nativeEventFilter
          |
          v
      Playback (2a)
```

Quy tắc cứng giữ nguyên từ 2b-1: **không khối nào tự đấu dây lại `Queue` với `Player`**, tất cả gọi xuống `Playback`.

### Tổ chức file

| File | Trách nhiệm |
|---|---|
| `src/musicplayer/ui/tray.py` | `TrayIcon`, hàm vẽ icon |
| `src/musicplayer/ui/hotkeys.py` | `MediaHotkeys`, ánh xạ mã phím |
| `src/musicplayer/ui/geometry.py` | Lưu và khôi phục hình học cửa sổ |
| `src/musicplayer/config.py` | Sửa: thêm `save_config`, khoá `global_media_keys` |
| `src/musicplayer/ui/main_window.py` | Sửa: `closeEvent`, khôi phục hình học |
| `src/musicplayer/cli.py` | Sửa: nối khay và phím media vào lệnh `gui` |

### 3.1 Đóng cửa sổ chỉ gọi `hide()`

Thiết kế tổng nói bấm X phải "gỡ khỏi thanh tác vụ", và lo rằng đổi cờ cửa sổ sẽ khiến Qt huỷ rồi tạo lại handle, làm mất vị trí và kích thước.

**Đã kiểm chứng thực tế và không cần làm gì phức tạp như vậy:**

- `hide()` một mình đã đủ — cửa sổ ẩn thì biến khỏi thanh tác vụ, và hình học còn nguyên sau `hide()` rồi `show()`.
- Riêng chuyện đổi cờ cửa sổ: trên Qt 6.11 nó **không** tạo lại handle (`winId` không đổi) và cũng không mất hình học. Nỗi lo trong thiết kế tổng dựa trên hành vi Qt cũ.

Nên `closeEvent` chỉ làm ba việc: lưu hình học, gọi `hide()`, và `event.ignore()`.

### 3.2 TrayIcon

```python
class TrayIcon(QSystemTrayIcon):
    yeu_cau_phat_dung = Signal()
    yeu_cau_bai_sau = Signal()
    yeu_cau_bai_truoc = Signal()
    yeu_cau_hien_cua_so = Signal()
    yeu_cau_thoat = Signal()

    def __init__(self, parent=None)
    def cap_nhat_bai(self, track) -> None      # doi tooltip
    def cap_nhat_trang_thai(self, trang_thai: str) -> None
```

**`TrayIcon` chỉ phát tín hiệu, không nhận `Playback`.** Đây là đúng khuôn `PlayerBar` đã dùng ở 2b-1: widget phát ý định, tầng nối mới quyết định ý định đó gọi xuống đâu. Cho `TrayIcon` cầm thẳng `Playback` sẽ thành hai kiểu nối dây khác nhau trong cùng một dự án, và khó test hơn vì phải dựng `Playback` thật mới thử được cái menu.

Menu chuột phải: Phát/Dừng, Bài trước, Bài sau, Hiện cửa sổ, Thoát. Bấm chuột trái vào icon thì hiện cửa sổ.

Tooltip hiện `"<nghệ sĩ> — <tên bài>"`, hoặc `"MusicPlayer"` khi chưa phát gì.

**Icon vẽ bằng code từ `theme.py`**, không kèm file ảnh. Ba lý do: đúng bảng màu sẵn có, không phải lo đường dẫn file lúc đóng gói portable ở Kế hoạch 3, và không thêm tài sản nào vào repo. Hình do tôi tự vẽ: một hình tròn màu nhấn với tam giác phát ở giữa.

### 3.3 MediaHotkeys

**Phải tách làm hai tầng.** `nativeEventFilter` nhận con trỏ tới cấu trúc `MSG` của Windows — thứ gần như không dựng giả được trong test. Nên:

```python
# Tang thuan: test day du duoc, khong can Windows
MA_PHIM = {
    "phat_dung": 0xB3,   # VK_MEDIA_PLAY_PAUSE
    "bai_sau": 0xB0,     # VK_MEDIA_NEXT_TRACK
    "bai_truoc": 0xB1,   # VK_MEDIA_PREV_TRACK
}

def hanh_dong_cho_id(hotkey_id: int) -> str | None
```

```python
# Tang vo: mong het muc, kiem bang tay.
# THU TU KE THUA QUAN TRONG: QObject phai dung TRUOC. Viet nguoc lai thanh
# class MediaHotkeys(QAbstractNativeEventFilter, QObject) se nem
# "RuntimeError: Signal source has been deleted" ngay khi phat tin hieu dau
# tien. Da kiem chung ca hai thu tu.
class MediaHotkeys(QObject, QAbstractNativeEventFilter):
    phat_dung = Signal()
    bai_sau = Signal()
    bai_truoc = Signal()

    def __init__(self, dang_ky=None, go_dang_ky=None, parent=None)
    def bat_dau(self) -> list[str]    # tra ve cac phim dang ky duoc
    def dung(self) -> None
    def nativeEventFilter(self, loai, tin_nhan) -> tuple[bool, int]
```

Tiêm `dang_ky` và `go_dang_ky` để test được nhánh thất bại mà không phải gọi thật vào Windows.

**Đăng ký có thể thất bại** nếu app khác đã chiếm phím trước. Không được để nó làm sập app: ghi lại phím nào đăng ký được, bỏ qua phím nào không, phần còn lại chạy bình thường.

**`RegisterHotKey` chiếm phím độc quyền toàn máy.** Khi app này chạy, bấm play/pause sẽ không tới được Spotify hay trình duyệt nữa. Đây là hành vi của Windows, không sửa được. Vì vậy có khoá `global_media_keys` trong config, mặc định `true`; đặt `false` rồi mở lại app là trả phím về cho các app khác.

### 3.4 Hình học cửa sổ

Cột `window_geometry` đã có sẵn trong bảng `app_state` từ Kế hoạch 2a, chưa ai dùng.

Lưu bằng `QMainWindow.saveGeometry()` rồi mã hoá base64 thành chuỗi. Không tự ghi `"x,y,w,h"` vì `saveGeometry` còn giữ trạng thái phóng to và xử lý đúng trường hợp nhiều màn hình.

```python
def luu_hinh_hoc(cua_so) -> str
def khoi_phuc_hinh_hoc(cua_so, chuoi: str | None) -> bool
```

`khoi_phuc_hinh_hoc` trả `False` khi chuỗi rỗng hoặc hỏng, và khi đó cửa sổ giữ kích thước mặc định. **Chuỗi hỏng không được làm sập app** — người dùng có thể sửa tay file database, hoặc chuỗi được lưu từ một cấu hình màn hình khác.

### 3.5 Thông báo một lần

Lần đầu bấm X, hiện bong bóng "App vẫn đang chạy dưới khay hệ thống". Cần chỗ nhớ đã hiện chưa.

Để trong `config.json` với khoá `da_bao_thu_gon_khay`, không thêm cột vào database. Lý do: tránh thêm một lần di trú nữa, và đây là thứ dùng một lần chứ không phải trạng thái phát nhạc.

`config.py` hiện chỉ ghi file khi nó chưa tồn tại, nên cần thêm:

```python
def save_config(paths: AppPaths, config: dict) -> None
```

## 4. Cấu hình

Thêm hai khoá vào `DEFAULTS` của `config.py`:

| Khoá | Mặc định | Ý nghĩa |
|---|---|---|
| `global_media_keys` | `true` | Bật phím media toàn cục |
| `da_bao_thu_gon_khay` | `false` | Đã hiện thông báo thu về khay chưa |

`load_config` đã gộp `DEFAULTS` với file sẵn có, nên config cũ của người dùng tự nhận hai khoá mới mà không phải làm gì.

## 5. Vòng đời app

Lệnh `gui` phải gọi `QApplication.setQuitOnLastWindowClosed(False)`. **Thiếu dòng này thì app chết ngay khi bấm X** và toàn bộ 2b-2 thành vô nghĩa.

Hệ quả: app chỉ thoát khi chọn Thoát trong menu khay. Lúc đó mới `save_state`, gỡ đăng ký phím, và gọi `app.quit()`.

## 6. Kiểm thử

| Khối | Kiểm cái gì | Cần gì |
|---|---|---|
| `hanh_dong_cho_id` | mã phím đã đăng ký trả đúng hành động | không cần Qt |
| `save_config` | ghi rồi đọc lại, không mất khoá khác | không |
| Hình học | lưu rồi khôi phục ra đúng kích thước; chuỗi hỏng không sập | offscreen |
| `TrayIcon` | tooltip đổi theo bài; bấm menu gọi đúng hàm `Playback` | offscreen |
| `closeEvent` | ẩn chứ không thoát, và có lưu hình học | offscreen |
| `MediaHotkeys` | đăng ký thất bại thì app vẫn chạy | hàm đăng ký giả |

**Một thứ không test tự động được:** việc `WM_HOTKEY` có thật sự tới nơi khi bấm nút play trên bàn phím hay không. Đã chứng minh được `RegisterHotKey` đăng ký thành công và Qt có bơm sự kiện native vào bộ lọc, nhưng mắt xích cuối cần một ngón tay thật bấm phím thật. Không có cách nào giả lập trung thực chuyện đó, nên nó nằm ở task chạy thử cuối.

Mở rộng `tests/test_offline.py`: bật khay hệ thống không được chạm mạng.

## 7. Rủi ro

Kế hoạch này **không có task kiểm chứng môi trường** như ba kế hoạch trước. Ba rủi ro của nó đã dò xong trước khi viết bản này:

| Rủi ro | Kết quả dò |
|---|---|
| Khay hệ thống có dùng được không | Có, kèm hỗ trợ thông báo bong bóng |
| `RegisterHotKey` có đăng ký được phím media không | Được cả ba phím |
| Qt có bơm sự kiện native vào bộ lọc không | Có |
| `hide()` có đủ để gỡ khỏi thanh tác vụ không | Đủ, và giữ nguyên hình học |

Rủi ro còn lại là loại không dò trước được: một app khác đã chiếm phím media từ trước. Xử lý bằng cách bỏ qua phím đó và chạy tiếp, không sập.

## 8. Thứ tự công việc

| Task | Nội dung | Vì sao ở vị trí này |
|---|---|---|
| 1 | `save_config` và hình học cửa sổ | thuần tuý, độc lập, không phụ thuộc gì |
| 2 | `TrayIcon` | phần cần nhất, tự đứng được |
| 3 | `MediaHotkeys` | tách hàm ánh xạ thuần khỏi vỏ native |
| 4 | Nối vào `MainWindow` và lệnh `gui` | cần cả ba task trên |
| 5 | Chạy thử đầu cuối, bấm phím thật | chỉ người dùng làm được |

## 9. Sau bản này

Kế hoạch 3 là phần cuối: hàng đợi tải với thử lại và giới hạn hai bài song song, `LocalServer` cổng 47823, extension Chrome, theo dõi clipboard, tự cập nhật yt-dlp lúc chạy, và đóng gói portable bằng PyInstaller. Mục sidebar "Đang tải" thuộc về lúc đó.
