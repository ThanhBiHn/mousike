# Thiết kế 2a: Phát nhạc và hàng đợi

Ngày: 2026-09-13
Trạng thái: chờ duyệt
Tiếp nối: `2026-09-13-trinh-phat-nhac-offline-design.md` (thiết kế tổng), `2026-09-13-loi-nhac-cli.md` (Kế hoạch 1, đã xong)

## 1. Mục tiêu

Nghe được nhạc đã tải, bằng dòng lệnh, có điều khiển bằng phím, và nhớ được đang nghe bài nào tới giây thứ mấy khi tắt đi mở lại.

Tiêu chí thành công: chạy `play`, nghe thấy tiếng, bấm phím chuyển bài và tạm dừng được, thoát ra rồi chạy lại thì app biết mình đang dở bài nào.

Kế hoạch tổng chia phần còn lại làm hai. Bản thiết kế này là **2a — lõi phát nhạc**. Giao diện Qt, khay hệ thống và phím media toàn cục để sang 2b.

## 2. Phạm vi

**Có:**
- Hàng đợi: bài sau, bài trước, nhảy tới bài bất kỳ, lặp, ngẫu nhiên
- Phát file m4a từ ổ cứng: phát, tạm dừng, tiếp tục, dừng, tua, âm lượng
- Bảng `app_state`: nhớ bài đang nghe, vị trí giây, âm lượng, chế độ lặp và ngẫu nhiên
- Lệnh `play` có điều khiển bằng phím và một dòng trạng thái

**Không có (để 2b):**
- Giao diện Qt, khay hệ thống, phím media toàn cục, khôi phục hình học cửa sổ

**Không có (để 3):**
- Hàng đợi tải, LocalServer, extension Chrome, theo dõi clipboard, đóng gói

## 3. Kiến trúc

Bốn khối, phụ thuộc một chiều. Khối dưới không biết gì về khối trên.

```
          CLI play
             |
          Playback
         /    |    \
    Queue  Player  Library
   (thuần)  (Qt)   (đã có)
```

`Queue` không import Qt. `Player` không biết hàng đợi và không đọc database. `Library` đã có từ Kế hoạch 1, chỉ thêm phần đọc ghi `app_state`.

`Playback` tồn tại vì nếu không có nó thì CLI ở 2a và giao diện ở 2b phải tự đấu dây giống hệt nhau, và 2b sẽ chép lại logic của 2a.

### 3.1 Queue

Python thuần, không phụ thuộc Qt, không chạm ổ đĩa.

```python
class RepeatMode(StrEnum):
    OFF = "off"
    ONE = "one"
    ALL = "all"


class Queue:
    def __init__(self, tracks: list[Track], rng: random.Random | None = None)

    current: Track | None          # thuộc tính đọc
    current_index: int             # chỉ số trong tracks, -1 nếu rỗng
    shuffle: bool
    repeat: RepeatMode

    def next(self) -> Track | None                 # người dùng bấm bài sau
    def previous(self) -> Track | None             # người dùng bấm bài trước
    def advance_on_finish(self) -> Track | None    # bài tự phát hết
    def jump_to(self, index: int) -> Track | None
    def set_shuffle(self, on: bool) -> None
    def set_repeat(self, mode: RepeatMode) -> None
```

**Vì sao `next()` và `advance_on_finish()` là hai hàm khác nhau.** Khi đang lặp một bài, bài hát tự hết thì phải phát lại chính nó, nhưng người dùng bấm "bài sau" thì phải sang bài khác. Một hàm duy nhất không diễn đạt được cả hai ý đó.

Bảng đầy đủ:

| Tình huống | repeat=OFF | repeat=ALL | repeat=ONE |
|---|---|---|---|
| `next()` giữa chừng | bài kế | bài kế | bài kế |
| `next()` ở bài cuối | None | bài đầu | bài đầu |
| `advance_on_finish()` giữa chừng | bài kế | bài kế | chính nó |
| `advance_on_finish()` ở bài cuối | None | bài đầu | chính nó |
| `previous()` ở bài đầu | giữ bài đầu | bài cuối | giữ bài đầu |

`next()` khi đang lặp một bài mà ở cuối danh sách thì quay về bài đầu, không trả None. Lý do: lặp-một-bài nói về chuyện tự chuyển bài, còn người dùng bấm "bài sau" là đã nói rõ họ muốn đi tiếp; dừng chết ở đó sẽ gây bất ngờ.

**Ngẫu nhiên là một hoán vị tính sẵn**, không phải bốc ngẫu nhiên mỗi lần. Bên trong giữ `_order: list[int]` là hoán vị các chỉ số, và `_pos` là vị trí trên hoán vị đó. `next` và `previous` đi tới lui trên `_order`, nên `previous` luôn quay đúng về bài vừa nghe.

- Bật ngẫu nhiên: xáo `_order` bằng `rng`, đưa bài đang phát về đầu, đặt `_pos = 0`. Lịch sử trước đó bỏ đi — chấp nhận được và đổi lại được sự đơn giản.
- Tắt ngẫu nhiên: `_order` về thứ tự gốc, `_pos` trỏ đúng bài đang phát.

**Tiêm `rng` là bắt buộc.** Không có nó thì không viết nổi test cho chế độ ngẫu nhiên. Mặc định `random.Random()`, test truyền vào hạt giống cố định.

Hàng đợi rỗng: mọi hàm trả `None`, không được ném ngoại lệ.

### 3.2 Player

Lớp vỏ mỏng bọc `QMediaPlayer` và `QAudioOutput`. Không biết hàng đợi, không đọc database, không chạm mạng.

```python
class Player(QObject):
    track_finished = Signal()
    position_changed = Signal(int)     # mili giây
    duration_changed = Signal(int)
    state_changed = Signal(str)        # "playing" | "paused" | "stopped"

    def play(self, file_path: Path) -> None
    def pause(self) -> None
    def resume(self) -> None
    def stop(self) -> None
    def seek(self, ms: int) -> None
    def set_volume(self, level: int) -> None   # 0-100

    position_ms: int
    duration_ms: int
    state: str
```

**Âm lượng phải đổi thang.** `QAudioOutput.setVolume` nhận 0.0 đến 1.0 tuyến tính, nhưng tai người nghe theo thang lô-ga-rít, nên gán thẳng `level/100` sẽ cho cảm giác nhảy hết cỡ ở nửa đầu thanh trượt rồi gần như không đổi ở nửa sau. Dùng `QtAudio.convertVolume` để đổi từ thang lô-ga-rít sang tuyến tính.

**Phân biệt hết bài với dừng tay.** `QMediaPlayer` báo `StoppedState` cho cả hai. Chỉ phát `track_finished` khi trạng thái media là `EndOfMedia`, không phát khi người dùng gọi `stop()`. Nhầm chỗ này sẽ thành tự nhảy bài mỗi lần bấm dừng.

Phần này phải chạy được kể cả khi mất mạng hoàn toàn và kể cả khi `YouTubeSource` hỏng.

### 3.3 Playback

Nối `Queue`, `Player` và `Library`. Đây là khối mà 2b sẽ dùng lại nguyên vẹn.

```python
class Playback:
    def __init__(self, library: Library, player: Player, queue: Queue,
                 save_interval_sec: int = 5)

    def play_index(self, index: int) -> None
    def toggle_pause(self) -> None
    def next(self) -> None
    def previous(self) -> None
    def set_volume(self, level: int) -> None
    def set_repeat(self, mode: RepeatMode) -> None
    def set_shuffle(self, on: bool) -> None
    def save_state(self) -> None
    def restore_state(self) -> None
```

Nối `player.track_finished` vào `queue.advance_on_finish()`; trả `None` thì dừng.

**Quy tắc bài trước.** Nếu đã phát quá 3 giây thì `previous()` tua về đầu bài hiện tại thay vì lùi bài. Đây là hành vi quen thuộc ở mọi trình phát nhạc, và để ở `Playback` chứ không ở `Queue` vì nó cần biết vị trí giây, tức là việc của `Player`.

**Lưu trạng thái định kỳ.** Một `QTimer` chu kỳ 5 giây ghi `app_state` khi đang phát, cộng thêm một lần lúc thoát. App treo hoặc mất điện thì cùng lắm mất 5 giây, thay vì mất cả phiên nghe.

### 3.4 Thêm vào Library

Một dataclass và hai hàm mới, không đụng gì tới phần đã có:

```python
@dataclass
class AppState:
    current_track_id: int | None = None
    position_ms: int = 0
    volume: int = 70
    repeat_mode: str = "off"
    shuffle: bool = False
    window_geometry: str | None = None


def load_state(self) -> AppState     # chưa có dòng nào thì trả về mặc định
def save_state(self, state: AppState) -> None
```

`load_state` trên database trống phải trả về `AppState()` mặc định chứ không trả `None`, để chỗ gọi không phải kiểm tra null.

## 4. Mô hình dữ liệu

Thêm vào `SCHEMA` sẵn có bằng `CREATE TABLE IF NOT EXISTS`. Database hiện tại đã có dữ liệu nên phải cộng thêm, không được dựng lại.

```sql
CREATE TABLE IF NOT EXISTS app_state (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    current_track_id INTEGER,
    position_ms INTEGER NOT NULL DEFAULT 0,
    volume INTEGER NOT NULL DEFAULT 70,
    repeat_mode TEXT NOT NULL DEFAULT 'off',
    shuffle INTEGER NOT NULL DEFAULT 0,
    window_geometry TEXT
);
```

| Cột | Ghi chú |
|---|---|
| id | luôn bằng 1, ràng buộc CHECK giữ bảng chỉ có một dòng |
| current_track_id | null nếu chưa nghe gì |
| position_ms | vị trí trong bài đang nghe |
| volume | 0 đến 100 |
| repeat_mode | off / one / all |
| shuffle | 0 hoặc 1 |
| window_geometry | 2a chưa dùng, tạo sẵn cho 2b |

`window_geometry` tạo luôn từ bây giờ dù 2a không đụng tới, vì thêm cột vào SQLite sau này phiền hơn là để sẵn một cột null.

**Không đặt khoá ngoại** cho `current_track_id`. SQLite phải bật `PRAGMA foreign_keys` mới thi hành, và cái giá của việc quên bật là một ràng buộc tưởng có mà không có. Thay vào đó, lúc khôi phục nếu không tìm thấy bài thì bỏ qua và bắt đầu từ đầu thư viện.

**Khôi phục ở trạng thái tạm dừng**, không tự phát. Mở app lên mà nhạc nổ ngay là hành vi khó chịu.

## 5. Lệnh play

```
musicplayer play               # phát cả thư viện
musicplayer play <từ khoá>     # phát các bài khớp, dùng Library.search
```

| Phím | Việc |
|---|---|
| cách | tạm dừng / tiếp tục |
| n | bài sau |
| p | bài trước |
| s | bật tắt ngẫu nhiên |
| r | đổi vòng chế độ lặp |
| dấu cộng / dấu trừ | âm lượng 10 một nấc |
| q | thoát, có lưu trạng thái |

Một dòng trạng thái ghi đè tại chỗ bằng ký tự về đầu dòng, hiện tên bài, vị trí trên tổng thời lượng, trạng thái, âm lượng, chế độ lặp và ngẫu nhiên.

**Đọc phím không được chặn vòng lặp sự kiện Qt.** Dùng `msvcrt.kbhit` và `msvcrt.getwch` của thư viện chuẩn, gọi từ một `QTimer` chu kỳ 50 mili giây chạy ngay trong vòng lặp sự kiện Qt. Không dùng luồng riêng, không thêm phụ thuộc. `input()` hay cách đọc phím chặn sẽ làm `QMediaPlayer` đứng hình vì nó cần vòng lặp sự kiện để chạy.

Đây là mã chỉ chạy trên Windows, đúng phạm vi dự án. Gói trong một hàm đọc phím riêng để 2b không phải mang theo, và để sau này cần đa nền tảng thì chỉ sửa một chỗ.

## 6. Kiểm thử

| Khối | Cách test | Cần gì |
|---|---|---|
| `Queue` | pytest thuần, hạt giống `rng` cố định | không |
| `Playback` | `Player` giả cùng giao diện | không cần Qt |
| `Player` | pytest-qt, phát file m4a thật | thiết bị âm thanh |
| `app_state` | ghi rồi đọc lại, cả trường hợp bài đã bị xoá | không |

`Queue` phải phủ hết bảng ngữ nghĩa ở mục 3.1, cộng thêm hàng đợi rỗng và hàng đợi một bài.

Test phát nhạc thật đánh dấu `@pytest.mark.audio` để máy không có thiết bị âm thanh vẫn chạy được phần còn lại. Thêm `pytest-qt` vào `requirements.txt`, ghim phiên bản.

Test `Player` khẳng định: `duration_changed` báo thời lượng đúng, `position_changed` tăng dần, và `track_finished` phát ra đúng một lần khi hết bài.

**File mẫu do test tự sinh, không lấy từ thư viện nhạc.** Một `conftest.py` gọi `ffmpeg` sẵn có trong dự án để tạo file m4a hai giây im lặng vào `tests/fixtures`, sinh một lần rồi dùng lại. Ba lý do: test không phụ thuộc vào việc người dùng đã tải bài nào, chạy nhanh vì chỉ hai giây, và không đưa nhạc có bản quyền vào repo.

Giữ nguyên `tests/test_offline.py` từ Kế hoạch 1 và mở rộng sang `Playback`: phát nhạc không được chạm mạng.

## 7. Rủi ro

**Rủi ro số một: `QMediaPlayer` có giải mã được AAC trong m4a trên máy này không.** Nó dựa vào Media Foundation của Windows, về lý thuyết đọc được, nhưng phải thử thật trước khi viết bất cứ dòng code nào. Bài học Kế hoạch 1 còn nguyên giá trị: cả ba vấn đề môi trường phát hiện ra đều không nằm trong dự đoán của kế hoạch. Nên Task 1 của 2a là cài PySide6 rồi phát thử đúng file đang có trong thư viện, nghe bằng tai.

Nếu Media Foundation không đọc được, lối thoát là chuyển sang lớp vỏ `Player` khác — và đó chính là lý do `Player` được tách thành vỏ mỏng.

**PySide6 trên Python 3.14.** Đã kiểm: bản 6.11.2 phát hành wheel `cp310-abi3`, tức là dùng ABI ổn định nên chạy trên 3.10 trở lên, có 3.14. Không phải hạ phiên bản Python.

**Âm lượng cảm giác sai thang** nếu quên đổi sang lô-ga-rít. Đã nói ở mục 3.2.

**Nhầm hết bài với dừng tay** sẽ thành tự nhảy bài mỗi lần bấm dừng. Đã nói ở mục 3.2.

## 8. Khả năng mở rộng

Phần này không phải danh sách mong muốn. Câu hỏi là: quyết định hôm nay có chặn đường nào không.

**Gần như miễn phí, thiết kế hiện tại đã đỡ sẵn.** `Queue` nhận vào một `list[Track]` bất kỳ, nên playlist tự tạo chỉ là thêm bảng và một màn hình, không đụng lõi. Nghe gần đây và đếm số lần nghe chỉ là cột cộng thêm, ghi vào đúng lúc `track_finished` phát ra. Dựng lại database từ thư mục nhạc thì thiết kế tổng đã lo sẵn khi bắt nhét video ID vào tên file.

**Equalizer sẽ không làm được với `QMediaPlayer`.** Nó không có API equalizer và cũng không có chỗ gắn bộ lọc DSP. Muốn EQ thật thì phải đổi hẳn tầng âm thanh. Lớp vỏ `Player` mỏng chính là chỗ để đổi: viết một `Player` khác cùng giao diện, `Queue` và `Playback` không sửa một dòng. Crossfade vướng đúng chỗ đó, vì chồng hai bài cần hai player chạy song song.

Đây là lý do mục 3.2 tách `Player` thành vỏ mỏng, chứ không phải vì sạch sẽ hình thức.

**Phụ thuộc bên ngoài, cân nhắc kỹ.** Đồng bộ playlist từ YouTube làm được và khớp với `YouTubeSource`, nhưng để ý hạn mức 10.000 đơn vị mỗi ngày; đọc playlist rẻ hơn tìm kiếm nhiều nên vẫn khả thi.

Lời bài hát vướng về bản quyền chứ không phải kỹ thuật: lời bài hát là tác phẩm có bản quyền, và các API lời nhạc miễn phí phần lớn hoạt động ở vùng xám. Đường sạch là đọc file `.lrc` đặt cạnh file nhạc nếu người dùng tự có — app chỉ hiển thị thứ đã nằm sẵn trên máy, không đi lấy về.

## 9. Thứ tự công việc

| Task | Nội dung | Vì sao ở vị trí này |
|---|---|---|
| 1 | Kiểm chứng `QMediaPlayer` phát được m4a | rủi ro lớn nhất, phải biết trước khi viết code |
| 2 | `Queue` | thuần tuý, không phụ thuộc gì, test đầy đủ được ngay |
| 3 | `app_state` trong `Library` | độc lập với Queue, làm song song được |
| 4 | `Player` | cần kết quả Task 1 |
| 5 | `Playback` | cần Task 2, 3, 4 |
| 6 | Lệnh `play` và đọc phím | cần Task 5 |
| 7 | Chạy thử đầu cuối, nghe bằng tai | chứng minh toàn bộ |
