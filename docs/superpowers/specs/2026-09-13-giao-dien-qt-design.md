# Thiết kế 2b-1: Cửa sổ giao diện Qt

Ngày: 2026-09-13
Trạng thái: chờ duyệt
Tiếp nối: `2026-09-13-trinh-phat-nhac-offline-design.md` (thiết kế tổng, mục 8), `2026-09-13-player-va-hang-doi-design.md` (2a, đã xong)

## 1. Mục tiêu

Một cửa sổ dùng được: thấy thư viện, bấm để nghe, điều khiển bằng chuột, và thêm nhạc mới mà không phải quay ra dòng lệnh.

Tiêu chí thành công: mở app, thấy danh sách bài kèm ảnh bìa, bấm đúp một bài thì nghe được, thanh dưới cùng hiện đúng bài đang phát và tua được; bấm "Thêm nhạc", gõ tên bài, chọn từ kết quả, và bài đó xuất hiện trong thư viện mà cửa sổ không đơ một giây nào.

Kế hoạch 2 chia làm hai. Bản này là **2b-1 — cửa sổ**. Khay hệ thống, đóng về khay, nhớ vị trí cửa sổ và phím media toàn cục để sang 2b-2.

## 2. Phạm vi

**Có:**
- Cửa sổ chính: sidebar, danh sách bài, thanh điều khiển dưới cùng
- Sidebar hai mục: Tất cả bài hát, Nghe gần đây
- Danh sách bài: `QListView` với delegate tự vẽ, mỗi dòng 44px kèm ảnh bìa 34px
- Ô lọc thư viện (tìm không dấu, dùng `Library.search` đã có)
- Thanh điều khiển: ảnh bìa, tên bài, phát/dừng, bài trước, bài sau, thanh tua, âm lượng, lặp, ngẫu nhiên
- Hộp thoại tìm và tải nhạc từ YouTube, chạy ở luồng riêng, có phần trăm
- Bảng màu tối, toàn bộ màu ở một nguồn duy nhất
- Cột `last_played_at` để làm mục Nghe gần đây

**Không có (để 2b-2):**
- Khay hệ thống, đóng về khay, nhớ hình học cửa sổ, phím media toàn cục

**Không có (để Kế hoạch 3):**
- Hàng đợi tải đầy đủ với thử lại và giới hạn song song, mục sidebar "Đang tải", LocalServer, extension Chrome, theo dõi clipboard

**Không có (ngoài phạm vi bản đầu):**
- Playlist tự tạo, lời bài hát, equalizer, giao diện lưới album, sửa metadata thủ công

## 3. Kiến trúc

```
MainWindow
 ├ Sidebar          2 muc: Tat ca bai hat, Nghe gan day
 ├ TrackListView    QListView + TrackDelegate tu ve dong 44px
 ├ PlayerBar        anh bia, ten bai, nut, thanh tua, am luong
 └ SearchDialog     tim YouTube, chon, tai nen
          |
          v
      Playback (2a)
       /    |    \
   Queue  Player  Library
```

**Quy tắc cứng: giao diện không được tự đấu dây lại `Queue` với `Player`.** Nó chỉ gọi `Playback`. Nếu giao diện tự nối, ta sẽ có hai bản logic phát nhạc lệch nhau, và mọi sửa lỗi phải làm hai lần.

### Tổ chức file

| File | Trách nhiệm |
|---|---|
| `src/musicplayer/ui/theme.py` | Bảng màu và số đo. Nguồn duy nhất. |
| `src/musicplayer/ui/style.py` | Sinh chuỗi QSS từ `theme.py` |
| `src/musicplayer/ui/track_list.py` | `TrackListModel`, `TrackDelegate`, `TrackListView` |
| `src/musicplayer/ui/player_bar.py` | `PlayerBar` |
| `src/musicplayer/ui/search_dialog.py` | `SearchDialog` và `YouTubeWorker` |
| `src/musicplayer/ui/main_window.py` | `MainWindow`, sidebar |
| `src/musicplayer/playback.py` | Sửa: thành `QObject`, thêm tín hiệu |
| `src/musicplayer/library.py` | Sửa: thêm `last_played_at`, `recent_tracks`, di trú |
| `src/musicplayer/cli.py` | Sửa: thêm lệnh `gui` |

Mỗi thứ một file vì file giao diện phình rất nhanh, và vì sửa trên file gọn thì chính xác hơn.

### 3.1 `Playback` cần có tín hiệu

Đây là thay đổi vào code 2a. Hiện `Playback` là class Python thường, không phát tín hiệu gì, nên giao diện không có cách nào biết bài vừa đổi.

Chuyển thành `QObject`:

```python
class Playback(QObject):
    track_changed = Signal(object)        # Track hoac None
    state_changed = Signal(str)           # playing | paused | stopped
    position_changed = Signal("qlonglong")
    duration_changed = Signal("qlonglong")
```

Ba lý do đây là chỗ đúng chứ không phải chắp vá:

- `Playback` **vốn đã** phụ thuộc PySide6 qua `Player`, nên không thêm phụ thuộc mới. Tầng thuần tuý là `Queue`, và `Queue` vẫn không được đụng Qt.
- Giao diện **không** nối thẳng vào `Player` được: việc đổi bài xảy ra bên trong `Playback` khi nó gọi `queue.next()`, `Player` hoàn toàn không biết chuyện đó.
- Đã kiểm chứng: `QObject` khởi tạo và phát tín hiệu được **không cần `QApplication`**, nên 9 test của 2a vẫn chạy nguyên.

Lưu ý kiểu tín hiệu: dùng `Signal("qlonglong")` chứ không phải `Signal(int)`. Bài học 2a — PySide6 so khớp chữ ký theo đúng tên kiểu, `Signal(int)` và cả `Signal("qint64")` đều bị từ chối.

`PlayerGia` trong `tests/fakes.py` phải thêm ba tín hiệu giả tương ứng để test cũ không gãy.

### 3.2 Danh sách bài

`QListView` với `QAbstractListModel` và `QStyledItemDelegate` tự vẽ.

- `TrackListModel` giữ `list[Track]`, trả dữ liệu qua `data()`
- `TrackDelegate.paint` vẽ: ảnh bìa 34px bo góc 4px, tên bài, tên nghệ sĩ mờ hơn ở dưới, thời lượng canh phải
- Dòng đang phát vẽ bằng màu nhấn
- Ảnh bìa nạp qua một bộ nhớ đệm `dict[str, QPixmap]`, không đọc lại đĩa mỗi lần vẽ. **Vẽ lại xảy ra hàng chục lần mỗi giây khi cuộn**, đọc đĩa trong `paint` sẽ giật thấy rõ.
- Không có ảnh bìa thì vẽ một ô đặc màu nhấn mờ kèm chữ cái đầu của tên bài

Bấm đúp một dòng gọi `playback.play_index(i)`.

### 3.3 Thanh điều khiển

`PlayerBar` nghe bốn tín hiệu của `Playback` và cập nhật.

Thanh tua là chỗ dễ sai nhất: nếu nối thẳng `position_changed` vào `slider.setValue`, thì lúc người dùng đang kéo, tín hiệu vị trí sẽ giật con trượt về. Xử lý bằng một cờ: trong lúc `sliderPressed` tới `sliderReleased` thì bỏ qua cập nhật từ `Playback`, thả ra mới tua.

`Playback` của 2a **chưa có hàm tua** — nó có `next`, `previous`, `toggle_pause`, `set_volume`, `set_repeat`, `set_shuffle` nhưng không có `seek`. Phải thêm:

```python
def seek(self, ms: int) -> None
```

Không có nó thì thanh tua buộc phải gọi `playback.player.seek(...)`, tức là thò tay xuyên qua `Playback` để chạm thẳng vào `Player` — đúng thứ mà quy tắc cứng ở mục 3 cấm.

### 3.4 Hộp thoại tìm và tải

**yt-dlp chặn luồng.** Tải một bài mất vài giây tới vài phút, gọi API tìm kiếm mất khoảng một giây. Gọi thẳng trên luồng giao diện thì cửa sổ đơ và Windows báo "Not Responding".

Nên cả tìm lẫn tải chạy trong `YouTubeWorker` đặt ở một `QThread` riêng:

```python
class YouTubeWorker(QObject):
    ket_qua_tim = Signal(list)        # list[SearchResult]
    tien_trinh = Signal(int)          # phan tram 0-100
    tai_xong = Signal(object)         # DownloadResult
    that_bai = Signal(str, str)       # ma loi, thong bao

    def tim(self, query: str) -> None
    def tai(self, video_id: str) -> None
```

**Quy tắc cứng: luồng worker không được chạm vào bất kỳ widget nào.** Chỉ phát tín hiệu. Vi phạm thì Qt sập hoặc hỏng ngầm tuỳ hôm, và loại lỗi đó rất khó lần ra.

Phần trăm lấy qua `progress_hooks` của yt-dlp. `build_ydl_opts` cần thêm một tham số `progress_hooks: list | None = None`. Đáng làm vì tải có thể khựng, mà một vòng xoay vô hạn thì không phân biệt được đang khựng với vẫn chạy.

Tải xong thì gọi `Library.add` và báo cho `MainWindow` nạp lại danh sách.

### 3.5 Bảng màu

Tài liệu thiết kế tổng nói "toàn bộ màu sắc đặt trong một file QSS duy nhất". **Làm đúng nguyên văn sẽ hỏng:** `QStyledItemDelegate` tự vẽ bằng `QPainter` không đọc được màu từ QSS, nên chỉnh màu trong QSS mà danh sách bài không đổi màu.

Cách xử lý: `theme.py` giữ bảng màu dạng Python là nguồn duy nhất, `style.py` sinh chuỗi QSS ra từ nó. Delegate đọc thẳng `theme.py`, các widget khác ăn QSS. Cả hai cùng một nguồn, vẫn giữ được ý "đổi màu ở một chỗ" mà không vấp vào giới hạn của Qt.

Bảng màu tối:

| Tên | Giá trị | Dùng ở đâu |
|---|---|---|
| `nen` | `#121212` | nền cửa sổ |
| `nen_phu` | `#181818` | sidebar, thanh dưới |
| `nen_chon` | `#282828` | dòng đang trỏ và đang chọn |
| `chu` | `#e8e8e8` | chữ chính |
| `chu_mo` | `#9a9a9a` | tên nghệ sĩ, thời lượng |
| `nhan` | `#1db954` | nút phát, thanh tua, dòng đang phát |
| `vien` | `#2a2a2a` | đường kẻ phân vùng |

## 4. Mô hình dữ liệu

Thêm một cột vào bảng `tracks`:

```sql
ALTER TABLE tracks ADD COLUMN last_played_at TEXT;
```

**`CREATE TABLE IF NOT EXISTS` không thêm cột vào bảng đã tồn tại**, mà database hiện tại đã có dữ liệu. Nên cần di trú có điều kiện: đọc `PRAGMA table_info(tracks)`, thiếu cột thì mới `ALTER TABLE`. Đã kiểm chứng cách này giữ nguyên dữ liệu cũ.

Hàm mới trong `Library`:

```python
def mark_played(self, track_id: int) -> None
def recent_tracks(self, limit: int = 50) -> list[Track]
```

**Ghi lúc nào là một quyết định thật.** Ghi ngay khi bấm phát thì lướt qua 20 bài sẽ khiến cả 20 vào "nghe gần đây", làm mục đó vô dụng. Quy tắc: **ghi sau khi bài đã phát được 10 giây**, kiểm trong bộ đếm 5 giây sẵn có của `Playback`. Mỗi bài chỉ ghi một lần cho tới khi đổi bài.

## 5. Điểm vào

Thêm lệnh con `gui` vào CLI đã có:

```
musicplayer gui
```

Giữ nguyên `add`, `list`, `find`, `play` — chúng vẫn chạy được và vẫn là cách chẩn đoán nhanh khi giao diện có vấn đề.

## 6. Kiểm thử

Chạy widget với `QT_QPA_PLATFORM=offscreen` nên test không cần màn hình thật và không nháy cửa sổ lên.

| Khối | Kiểm cái gì |
|---|---|
| `theme`/`style` | QSS sinh ra chứa đúng mã màu của `theme.py` |
| `TrackListModel` | đúng số dòng, `data()` trả đúng bài |
| `TrackDelegate` | vẽ không ném ngoại lệ, kể cả khi thiếu ảnh bìa |
| `TrackListView` | bấm đúp dòng thứ i thì gọi `play_index(i)` |
| `PlayerBar` | `track_changed` thì đổi tên bài; đang kéo thanh tua thì không bị giật về |
| `SearchDialog` | với `YouTubeSource` giả: hiện đúng kết quả, gọi tải đúng video ID |
| `Playback` | bốn tín hiệu phát đúng lúc |
| `Library` | di trú thêm cột không mất dữ liệu; `recent_tracks` sắp đúng thứ tự |

**Test hành vi, không test hình thức.** Không kiểm màu sắc hay vị trí pixel — loại test đó gãy mỗi lần chỉnh giao diện mà không bắt được lỗi thật nào. Ngoại lệ duy nhất là test QSS chứa đúng mã màu, vì đó là kiểm sợi dây nối `theme.py` với QSS chứ không phải kiểm thẩm mỹ.

Giữ nguyên `tests/test_offline.py` và mở rộng: mở cửa sổ không được chạm mạng.

## 7. Rủi ro

**Rủi ro 1: Qt có đọc được ảnh bìa `.webp` không.** Kế hoạch 1 lưu ảnh bìa dạng webp. Qt đọc được hay không phụ thuộc plugin ảnh có đi kèm bản cài không. Không đọc được thì danh sách bài trắng trơn chỗ ảnh bìa. Phải thử thật ở Task 1.

Lối thoát nếu không đọc được: chuyển ảnh bìa sang jpg bằng ffmpeg sẵn có lúc tải, và chuyển nốt các ảnh đã có.

**Rủi ro 2: widget có chạy được với `offscreen` không.** 2a mới chỉ dùng pytest-qt cho `Player`, vốn không có widget nào. Phải thử ở Task 1, vì nếu không chạy thì toàn bộ chiến lược kiểm thử phải đổi.

**Rủi ro 3: delegate lấy màu từ đâu.** Đã nêu ở mục 3.5 và đã có lời giải, nhưng vẫn phải thử thật ở Task 1 rằng delegate vẽ ra đúng màu mong muốn.

Ba rủi ro này gộp vào Task 1. Bài học của hai kế hoạch trước còn nguyên giá trị: cả sáu vấn đề môi trường tìm ra cho tới giờ đều không nằm trong dự đoán ban đầu.

## 8. Thứ tự công việc

| Task | Nội dung | Vì sao ở vị trí này |
|---|---|---|
| 1 | Kiểm chứng offscreen, webp, màu delegate | ba rủi ro, phải biết trước khi viết code |
| 2 | `theme.py` và sinh QSS | mọi widget đều cần |
| 3 | `Playback` thành `QObject`, cột `last_played_at` | giao diện không làm gì được nếu thiếu tín hiệu |
| 4 | `TrackListModel`, `TrackDelegate`, `TrackListView` | phần lớn nhất, độc lập với thanh điều khiển |
| 5 | `PlayerBar` | cần tín hiệu của Task 3 |
| 6 | `MainWindow` và sidebar | ghép Task 4 và 5 lại |
| 7 | `SearchDialog` và `YouTubeWorker` | cần cửa sổ để gắn vào |
| 8 | Chạy thử đầu cuối, nhìn bằng mắt | chứng minh toàn bộ |

## 9. Sau bản này

2b-2 bổ sung khay hệ thống, đóng về khay, nhớ hình học cửa sổ và phím media toàn cục. Đã dò trước: khay hệ thống có sẵn và hỗ trợ thông báo, `RegisterHotKey` đăng ký được cả ba phím media, và Qt bơm được sự kiện native vào `nativeEventFilter` — nên không cần luồng riêng để bắt phím.

Kế hoạch 3 bổ sung hàng đợi tải đầy đủ, `LocalServer`, extension Chrome, theo dõi clipboard, tự cập nhật yt-dlp, và đóng gói portable bằng PyInstaller. Mục sidebar "Đang tải" thuộc về lúc đó.
