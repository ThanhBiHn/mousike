# Thiết kế 3a: Hàng đợi tải

Ngày: 2026-09-13
Trạng thái: chờ duyệt
Tiếp nối: `2026-09-13-trinh-phat-nhac-offline-design.md` (thiết kế tổng, mục 6 và 10), `2026-09-13-khay-va-phim-media-design.md` (2b-2, đã xong)

## 1. Mục tiêu

Xếp một loạt bài vào hàng đợi rồi để đó. App tự tải từng bài, thử lại khi hỏng tạm thời, bỏ qua khi hỏng vô phương, và nhớ hàng đợi qua các lần tắt mở.

Tiêu chí thành công: xếp năm bài, thoát app khi mới xong hai, mở lại thì ba bài còn lại tự tải tiếp. Bài nào hỏng thì nằm ở mục "Đang tải" kèm lý do thật và nút thử lại, không biến mất im lặng.

## 2. Phạm vi

Kế hoạch 3 của thiết kế tổng gồm **sáu hệ thống độc lập**, khác nhau cả về công nghệ lẫn cách kiểm thử. Đã chia làm ba:

- **3a (bản này)** — hàng đợi tải, thử lại, giới hạn song song, mục "Đang tải", `cleanup_orphans`, ghi log
- **3b** — `LocalServer`, extension Chrome, theo dõi clipboard. Cả ba đẩy video ID vào hàng đợi của 3a
- **3c** — cập nhật yt-dlp lúc chạy, đóng gói portable bằng PyInstaller

Thứ tự bắt buộc: 3a trước, vì 3b đẩy dữ liệu vào hàng đợi mà 3a tạo ra.

**Có trong bản này:**
- Bảng `download_queue` sống qua các lần mở app
- Tối đa 2 bài tải song song
- Thử lại theo loại lỗi; 429 thì nghỉ cả hàng đợi 5 phút
- Mục sidebar "Đang tải" với nút Thử lại
- `SearchDialog` chuyển sang xếp hàng thay vì tự tải
- `cleanup_orphans` hai chiều
- Ghi log ra `logs/app.log`

**Không có (để 3b và 3c):**
- `LocalServer`, extension Chrome, theo dõi clipboard, cập nhật yt-dlp, đóng gói

## 3. Kiến trúc

```
SearchDialog ---+
                +--> DownloadManager --> QueueStore (SQLite, luong chinh)
3b sau nay -----+          |
                           +--> 2 x TaiWorker (QThread) --> YouTubeSource
```

**Bài học 2b-1 quyết định hình dạng khối này: worker không được chạm database.** Kết nối SQLite ràng vào luồng tạo ra nó, và dự án đã dính đúng lỗi đó ở `SearchDialog` (`sqlite3.ProgrammingError`). Nên:

- `QueueStore` giữ database, sống ở luồng chính
- `DownloadManager` (luồng chính, `QObject`) đọc hàng đợi, phân việc, ghi kết quả
- `TaiWorker` chỉ nhận giá trị thuần và chỉ phát tín hiệu

### Tổ chức file

| File | Trách nhiệm |
|---|---|
| `src/musicplayer/logging_setup.py` | Cấu hình ghi log, lọc thông tin nhạy cảm |
| `src/musicplayer/queue_store.py` | Bảng `download_queue`, không biết Qt |
| `src/musicplayer/downloader.py` | `DownloadManager`, `TaiWorker` |
| `src/musicplayer/ui/download_panel.py` | `DownloadPanel` |
| `src/musicplayer/library.py` | Sửa: `cleanup_orphans` |
| `src/musicplayer/ui/main_window.py` | Sửa: mục sidebar thứ ba |
| `src/musicplayer/ui/search_dialog.py` | Sửa: xếp hàng thay vì tự tải |
| `src/musicplayer/cli.py` | Sửa: khởi tạo log và `DownloadManager` |

### 3.1 QueueStore

Python thuần, không import Qt — cùng khuôn với `Queue` của 2a.

```python
class TrangThai(StrEnum):
    CHO = "pending"
    DANG_TAI = "downloading"
    THAT_BAI = "failed"
    XONG = "done"


@dataclass
class MucHangDoi:
    id: int
    video_id: str
    title_hint: str
    status: str
    error_code: str | None
    error_message: str | None
    attempts: int
    created_at: str


class QueueStore:
    def __init__(self, paths: AppPaths)
    def them(self, video_id: str, title_hint: str) -> int | None
    def lay_cho_xu_ly(self, so_luong: int) -> list[MucHangDoi]
    def danh_dau_dang_tai(self, muc_id: int) -> None
    def danh_dau_xong(self, muc_id: int) -> None
    def danh_dau_that_bai(self, muc_id: int, ma_loi: str, thong_bao: str) -> None
    def tra_ve_cho(self, muc_id: int, tang_attempts: bool = True) -> None
    def tat_ca(self) -> list[MucHangDoi]
    def thu_lai(self, muc_id: int) -> None
    def xoa(self, muc_id: int) -> None
    def don_dang_tai_mo_coi(self) -> int
```

`them` trả `None` nếu video ID đó đã có trong hàng đợi ở trạng thái chờ hoặc đang tải.

**`QueueStore` không kiểm tra thư viện.** Việc "bài này tải rồi" là của `Library`, và `DownloadManager` — khối cầm cả hai — mới gọi `library.exists` trước khi xếp hàng. Cho `QueueStore` biết về `Library` sẽ buộc nó phụ thuộc vào một khối mà nó không cần, chỉ để trả lời một câu hỏi không thuộc về nó.

**`QueueStore` mở kết nối SQLite riêng** trên cùng file database và tự tạo bảng của mình. Hai kết nối tới một file SQLite là hợp lệ, và ở đây an toàn vì cả hai đều nằm trên luồng chính và đều commit ngay sau mỗi lần ghi. Đổi lại, bảng `download_queue` thuộc trọn về `QueueStore` thay vì bị chẻ đôi giữa hai file.

**`don_dang_tai_mo_coi` chạy lúc khởi động.** App tắt đột ngột sẽ để lại bản ghi mắc kẹt ở `downloading` — không ai đang tải chúng cả. Đưa hết về `pending`, nếu không chúng sẽ nằm đó vĩnh viễn.

### 3.2 DownloadManager

```python
class DownloadManager(QObject):
    hang_doi_doi = Signal()              # giao dien nap lai danh sach
    tien_trinh = Signal(int, int)        # muc_id, phan tram
    tai_xong = Signal(object)            # DownloadResult
    tam_dung = Signal(int)               # con bao nhieu giay nua chay tiep

    SO_SONG_SONG = 2
    SO_LAN_THU = 3
    NGHI_KHI_429_GIAY = 300

    def __init__(self, library, queue_store, tao_source, parent=None)
    def bat_dau(self) -> None
    def dung(self) -> None
    def them(self, video_id: str, title_hint: str) -> bool
    def thu_lai(self, muc_id: int) -> None
```

`DownloadManager` sống ở luồng chính và là **nơi duy nhất** ghi vào `QueueStore` lẫn `Library`. Worker xong việc thì phát tín hiệu, manager mới ghi.

### 3.3 Chính sách thử lại

Thiết kế tổng nói bản ghi lỗi không bao giờ tự xoá và có đếm `attempts`, nhưng không nói thử lại mấy lần. Chốt như sau, tận dụng `classify_error` đã có từ Kế hoạch 1:

| Loại lỗi | Xử lý |
|---|---|
| `age_restricted`, `region_blocked`, `drm` | Thất bại ngay, không thử lại |
| `rate_limited` (429) | **Không tính là một lần thử.** Nghỉ cả hàng đợi 5 phút rồi chạy tiếp |
| Còn lại | Tối đa 3 lần, rồi đánh dấu thất bại kèm nút thử lại |

**Vì sao 429 không tính lần thử:** đó không phải lỗi của bài hát mà là cả hàng đợi đang bị chặn. Tính vào `attempts` sẽ giết oan đúng ba bài xui xẻo gặp nó đầu tiên, trong khi chúng hoàn toàn tải được sau khi hết chặn.

Nút "Thử lại" đặt lại `attempts` về 0 và trạng thái về `pending`.

### 3.4 Ghi log

Dự án chưa có dòng log nào. `paths.log_path` khai báo từ Kế hoạch 1 mà chưa ai dùng.

```python
def cai_dat_log(paths: AppPaths, muc: int = logging.INFO) -> None
def loc_nhay_cam(text: str) -> str
```

Dùng `RotatingFileHandler`, 1 MB mỗi file, giữ 3 file. Ghi vào `logs/app.log`.

**Khoá API không bao giờ được xuống file log.** Thiết kế tổng yêu cầu ghi "lệnh yt-dlp đầy đủ", mà `config.json` chứa khoá YouTube API. `loc_nhay_cam` thay mọi chuỗi trông giống khoá API (`AIza` theo sau là 35 ký tự) bằng `***`, và mọi giá trị của khoá `youtube_api_key`. Có test riêng canh việc này — nếu rò rỉ thì rò rỉ vào một file nằm mãi trên đĩa.

### 3.5 SearchDialog chuyển sang xếp hàng

Hiện `SearchDialog` tự tải lấy qua `YouTubeWorker` riêng. Có hàng đợi rồi thì nó chỉ nên **xếp hàng rồi báo đã xếp**.

Lý do: nếu không, dự án có hai đường tải song song, và mọi lỗi phải sửa hai chỗ. Tiến trình hiển thị ở mục "Đang tải".

`SearchDialog` giữ lại `YouTubeWorker` cho phần **tìm kiếm** — tìm vẫn cần luồng riêng vì gọi mạng. Chỉ bỏ phần tải.

## 4. Mô hình dữ liệu

Thêm vào `SCHEMA` bằng `CREATE TABLE IF NOT EXISTS`, giống cách `app_state` đã thêm ở 2a.

```sql
CREATE TABLE IF NOT EXISTS download_queue (
    id INTEGER PRIMARY KEY,
    video_id TEXT NOT NULL,
    title_hint TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    error_code TEXT,
    error_message TEXT,
    attempts INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_queue_status ON download_queue(status);
```

**Không đặt `UNIQUE` cho `video_id`.** Bản ghi thất bại không bao giờ tự xoá, nên một bài từng hỏng rồi sau tải lại sẽ cần hai dòng. Việc chống trùng làm ở `QueueStore.them` — chỉ chặn khi đang chờ hoặc đang tải.

**Bản ghi `failed` không bao giờ bị xoá tự động**, đúng như thiết kế tổng. Người dùng xoá tay được bằng nút.

## 5. cleanup_orphans

Thiết kế tổng nói "dọn file không có trong database và bản ghi không có file". Hai vế này **không cân nhau về mức nguy hiểm**:

- Bản ghi trỏ tới file đã mất: xoá vô hại, file đi rồi
- File nhạc không có trong database: **xoá là mất vĩnh viễn**, mà biết đâu người dùng tự chép vào

Nên vế thứ hai **không xoá mà nhập lại vào thư viện**:

Cả `KetQuaDon` lẫn `cleanup_orphans` đặt trong `library.py`, cạnh `Track` và `AppState` — chúng nói về thư viện nhạc chứ không về hàng đợi:

```python
@dataclass
class KetQuaDon:
    ban_ghi_da_xoa: list[int]
    file_mo_coi: list[Path]


def cleanup_orphans(self) -> KetQuaDon
```

Kế hoạch 1 đã bắt tên file có dạng `<Tên bài> [<video_id>].m4a` đúng để dựng lại database được. Quyết định đó tới giờ chưa ai dùng; đây là lúc dùng nó. App hiển thị `file_mo_coi` kèm nút "Nhập lại".

**Không có đường nào trong app tự xoá file nhạc.**

## 6. Mục "Đang tải"

Mục sidebar thứ ba. Bản ghi hàng đợi **không phải** `Track` — nó có `title_hint`, `status`, `error_code`, `attempts`, và chưa chắc có file. Nên cần view riêng, không dùng lại `TrackListView`; ép hàng đợi vào khuôn `Track` sẽ phải bịa ra thời lượng và đường dẫn không tồn tại.

Mỗi dòng hiện `title_hint`, trạng thái đọc được (`đang chờ` / `đang tải 45%` / `thất bại: bot_check`), và số lần đã thử nếu lớn hơn 0.

Nút "Thử lại" và "Xoá khỏi danh sách" đặt **ở dưới danh sách, tác động lên dòng đang chọn** — không phải mỗi dòng một nút. Nút nhúng trong từng dòng của `QListView` rất phiền khi vẽ lại, và cách chọn-rồi-bấm đã dùng ở `SearchDialog` nên người dùng quen rồi.

## 7. Kiểm thử

| Khối | Kiểm cái gì | Cần gì |
|---|---|---|
| `QueueStore` | thêm, đổi trạng thái, đếm attempts, chống trùng, dọn mồ côi | không cần Qt |
| `DownloadManager` | đúng 2 bài song song; thử 3 lần; 429 nghỉ rồi chạy tiếp; lỗi vô phương bỏ ngay | worker giả |
| `TaiWorker` | không chạm database, không chạm widget | đọc cú pháp |
| Ghi log | **khoá API không xuất hiện trong log** | thư mục tạm |
| `cleanup_orphans` | cả hai chiều, không xoá file nào | thư mục tạm |
| `DownloadPanel` | hiện đúng số dòng; bấm Thử lại gọi đúng hàm | offscreen |

**Guard test phải đọc cú pháp, không quét chữ.** Dự án đã ba lần dính báo động giả vì grep khớp chữ nằm trong docstring giải thích chính quy tắc đó. Dùng `ast` như `test_search_dialog.py` đang làm.

Mở rộng `tests/test_offline.py`: mở mục "Đang tải" không được chạm mạng.

## 8. Rủi ro

**Rủi ro 1: hai worker cùng nhận một mục.** `lay_cho_xu_ly` phải đánh dấu `downloading` ngay khi trả về, nếu không vòng lặp điều phối gọi hai lần sẽ giao cùng một bài cho cả hai worker. Vì mọi thao tác database đều ở luồng chính nên không cần khoá, nhưng thứ tự đọc-rồi-ghi phải đúng.

**Rủi ro 2: bản ghi mắc kẹt ở `downloading`.** Tắt app đột ngột để lại bản ghi không ai xử lý. `don_dang_tai_mo_coi` lúc khởi động giải quyết.

**Rủi ro 3: rò rỉ khoá API vào log.** Đã nói ở mục 3.4, có test canh.

Không có rủi ro nào cần task kiểm chứng môi trường riêng — toàn bộ 3a dùng lại công nghệ đã chứng minh ở ba kế hoạch trước.

## 9. Thứ tự công việc

| Task | Nội dung | Vì sao ở vị trí này |
|---|---|---|
| 1 | Ghi log và `QueueStore` | thuần tuý, độc lập, mọi thứ sau đều cần |
| 2 | `DownloadManager` và `TaiWorker` | lõi, cần `QueueStore` |
| 3 | Mục "Đang tải" và sidebar | cần tín hiệu của Task 2 |
| 4 | `SearchDialog` chuyển sang xếp hàng | **sau Task 3 có chủ đích** |
| 5 | `cleanup_orphans` | độc lập, làm cuối cho gọn |
| 6 | Chạy thử đầu cuối | chứng minh toàn bộ |

Task 4 đặt sau Task 3 có chủ đích: khi bỏ đường tải cũ đi thì phải đã có chỗ mới hiển thị tiến trình, không thì có một quãng app tải nhạc mà không cho người dùng thấy gì.

## 10. Sau bản này

**3b** — `LocalServer` cổng 47823 với xác thực token, extension Chrome (Manifest v3, JavaScript), theo dõi clipboard. Cả ba gọi `DownloadManager.them` của bản này.

**3c** — cập nhật yt-dlp lúc chạy với cờ `--use-bundled-ytdlp` để quay về bản cũ, và đóng gói portable bằng PyInstaller ở chế độ một thư mục.
