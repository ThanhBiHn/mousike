# Thiết kế 4a: Ngôn ngữ hình ảnh và đổi tên thành Mousike

Ngày: 2026-09-13
Trạng thái: đã duyệt
Tiếp nối: `2026-09-13-trinh-phat-nhac-offline-design.md` (thiết kế tổng, mục 8), `2026-09-13-phan-phoi-design.md` (3c, đã xong)
Tiếp theo: 4b — màn hình Cài đặt, viết trong ngôn ngữ này

## 1. Mục tiêu

Kéo ba màn hình đang có về một ngôn ngữ hình ảnh duy nhất, và dựng bản sắc riêng cho app dưới tên **Mousike**.

Tiêu chí thành công: chụp ba màn hình đặt cạnh nhau, chúng trông như một sản phẩm. Mở app ở thư viện trống thì thấy một lời mời, không thấy một ô đen.

## 2. Phạm vi

Kế hoạch 4 chia đôi. Bản này là **4a — ngôn ngữ hình ảnh**. Màn hình Cài đặt là 4b, viết sau, trong ngôn ngữ mà bản này dựng ra.

**Có:**
- Hệ thống thiết kế mở rộng: ba tầng nền, ba mức chữ, thang chữ, sắc nhấn
- Biểu tượng thật thay ký tự ASCII, có đường lui khi thiếu font
- Ba màn hình dùng chung một cách vẽ dòng
- Trạng thái rỗng ở năm chỗ đang là ô đen
- Đổi tên sản phẩm thành Mousike, logo mới, icon exe
- Hai lỗi chức năng lộ ra khi phân tích

**Không có:**
- Bảng "Đang phát" bên phải, chế độ lưới album, thanh tiêu đề tự vẽ — bố cục ba khối giữ nguyên
- Chủ đề sáng
- Màn hình Cài đặt (4b)

## 3. Hiện trạng, đo bằng ảnh chụp thật

Ba màn hình được chụp từ bản đóng gói đang chạy, không phải đọc code mà đoán.

### 3.1 Ba màn hình, ba ngôn ngữ

| | Danh sách bài | Đang tải | Tìm nhạc |
|---|---|---|---|
| Cách vẽ | delegate tự vẽ | `QListWidget` thô | `QListWidget` thô |
| Viền | không | có hộp viền | có hộp viền |
| Nội dung dòng | bìa + 2 dòng + thời lượng | 1 dòng chữ | 1 dòng chữ dài |
| Chrome | — | — | thanh tiêu đề Windows riêng |

### 3.2 Không có phân cấp hành động

`+ Thêm nhạc`, `Tìm`, `Xếp vào hàng đợi tải`, `Thử lại`, `Xoá khỏi danh sách` — tất cả là chữ trần cùng trọng lượng thị giác. Không có nút chính nào trong toàn app.

### 3.3 Không có trạng thái rỗng ở bất kỳ đâu

Mở "Thêm nhạc" ra là một ô đen rỗng có viền. Trông như hỏng, không như đang chờ gõ.

### 3.4 Thanh phát dùng ASCII giả làm biểu tượng

`|<`, `>|`, `~` — riêng `~` là ngẫu nhiên thì không ai đoán được. `lặp: tắt` là nhãn chữ nên trông như thông tin chứ không như thứ bấm được. Ảnh bìa dán sát mép trái, không lề. Thanh âm lượng không có biểu tượng loa nên nhìn lướt dễ nhầm với thanh tua.

### 3.5 Chỉ có một cỡ chữ

Toàn app dùng `font-size: 13px`, phân biệt duy nhất là màu mờ. Đó là lý do gốc khiến mọi thứ trông phẳng như nhau.

### 3.6 Hai lỗi chức năng, không phải thẩm mỹ

**Hàng đợi hiện mã video thô.** `cli.py` gọi `tai_ve.them(video_id, video_id)` — truyền mã làm cả tên. Mọi bài thêm từ extension đều hiện `jNQXAC9IVRw` thay vì tên bài.

**Ô lọc hiện ở nơi nó không làm gì.** "Lọc trong thư viện" vẫn hiện khi đang ở trang Đang tải.

## 4. Bốn quyết định đã chốt

| Quyết định | Chọn | Vì sao |
|---|---|---|
| Độ sâu | Thống nhất + đánh bóng | Giữ bố cục ba khối. Rủi ro thấp, ăn điểm nhiều nhất. |
| Biểu tượng | Font `Segoe MDL2 Assets` | Đo được: có sẵn trên máy, bề rộng đều 21px. Mười bốn glyph dùng trong mockup đã đo trực tiếp và đủ cả; số còn lại do test kiểm. Không tăng dung lượng gói. `Segoe Fluent Icons` bị loại vì chỉ có trên Windows 11. |
| Bảng màu | Hổ phách | Đổi tên và làm logo mới là dựng bản sắc riêng; bản sắc đó xứng đáng có màu riêng. Xanh lá hiện tại đọc ra là Spotify. |
| Logo | Sóng âm | Phương án duy nhất vừa đứng vững ở 16px vừa không phải nốt nhạc chung chung. Ba cột của nó trùng đúng mô-típ chỉ báo "bài đang phát" trong danh sách — logo và giao diện nói cùng một thứ tiếng. |

Đàn lyre và Vành sóng bị loại sau khi vẽ thử ở 16px: các nét dính vào nhau thành khối nhoè. 16px là cỡ icon khay hệ thống, nên đó mới là phép thử thật.

## 5. Hệ thống thiết kế

`theme.py` vẫn là nguồn duy nhất, chỉ giàu hơn. `style.py` sinh QSS từ nó, delegate đọc thẳng — cấu trúc này đang đúng, không đổi.

### 5.1 Bảng màu

```python
MAU = {
    "nen": "#0f0d0a",          # nền sâu nhất
    "nen_phu": "#171410",      # thanh bên, thanh dưới
    "nen_noi": "#211d17",      # ô nhập, hàng đang di chuột
    "nen_chon": "#2b261e",     # hàng đang chọn
    "vien": "#2b2620",
    "chu": "#f6f3ee",          # tên bài, tiêu đề
    "chu_vua": "#b4a999",      # nghệ sĩ, nhãn phụ
    "chu_mo": "#7a7167",       # thời lượng, gợi ý, chữ giữ chỗ
    "nhan": "#f5a524",
    "nhan_sang": "#ffbe4d",    # di chuột
    "nhan_toi": "#d98c10",     # nhấn xuống
    "tren_nhan": "#2a1a00",    # chữ trên nền nhấn
    "loi": "#f0616d",
}
```

Tương phản WCAG đã đo, cả mười cặp đạt:

| Cặp | Tỉ số | Cần | |
|---|---|---|---|
| chữ chính trên nền | 17.53:1 | 4.5 | đạt |
| chữ chính trên dòng đang chọn | 13.56:1 | 4.5 | đạt |
| nghệ sĩ trên nền | 8.39:1 | 4.5 | đạt |
| nghệ sĩ trên dòng chọn | 6.49:1 | 4.5 | đạt |
| chữ mờ trên nền | 4.05:1 | 3.0 | đạt |
| chữ mờ trên thanh bên | 3.83:1 | 3.0 | đạt |
| tên bài đang phát trên nền | 9.51:1 | 4.5 | đạt |
| tên bài đang phát trên dòng chọn | 7.36:1 | 4.5 | đạt |
| chữ trên nút chính | 8.26:1 | 4.5 | đạt |
| chữ báo lỗi | 6.13:1 | 4.5 | đạt |

Phép đo này phải thành **test tự động**, không phải một bảng chết trong tài liệu. Đổi màu mà tụt chuẩn thì test đỏ.

### 5.2 Thang chữ

```python
CO_CHU = {
    "lon": 15,       # tên app trên thanh bên
    "vua": 13,       # tên bài, mục thanh bên
    "thuong": 12,    # nút, ô nhập
    "nho": 11,       # nghệ sĩ, thời lượng
    "rat_nho": 9,    # nhãn thời gian hai đầu thanh tua
}
```

Tên bài và mục thanh bên đang chọn dùng `DemiBold`; còn lại `Normal`.

### 5.3 Số đo

```python
SO_DO = {
    "sidebar_rong": 200,
    "dong_cao": 58,
    "bia_nho": 44,
    "bia_lon": 56,
    "thanh_duoi_cao": 84,
    "bo_goc": 8,
    "bo_goc_bia": 6,
    "bo_goc_nut": 19,
    "le_nho": 8,
    "le": 12,
    "le_lon": 20,
}
```

## 6. Biểu tượng

Module mới `src/musicplayer/ui/icons.py`.

```python
FONT_ICON = "Segoe MDL2 Assets"

MA = {
    "play": 0xE768, "pause": 0xE769, "truoc": 0xE892, "sau": 0xE893,
    "ngau_nhien": 0xE8B1, "lap": 0xE8EE, "lap_mot": 0xE8ED,
    "loa": 0xE767, "loa_tat": 0xE74F,
    "tim_kiem": 0xE721, "cai_dat": 0xE713, "tai": 0xE896,
    "nhac": 0xE8D6, "gan_day": 0xE81C, "them": 0xE710,
    "xoa": 0xE74D, "thu_lai": 0xE72C,
}

# Moi ten trong MA phai co dung mot ky tu lui o day. Test canh dieu do:
# thieu mot cai la nhanh duong lui de lai o trong, va no chi lo ra tren
# may khong co font - tuc la khong bao gio lo ra o day.
CHU_LUI = {"play": "▶", "pause": "❚❚", "truoc": "|◀", "sau": "▶|", ...}

def co_font_icon() -> bool
def nhan(ten: str) -> str
def font_icon(co: int) -> QFont
```

`nhan()` trả glyph khi font có, trả ký tự thường khi không. Bản Windows N hay Server thiếu font này thì app xấu đi chứ không vỡ.

Nhánh đường lui **phải có test**. Một đường lui chưa bao giờ chạy thử là một đường lui không tồn tại.

## 7. Ba màn hình về một ngôn ngữ

### 7.1 Cách vẽ dòng dùng chung

Tách phần vẽ một dòng ra khỏi `track_list.py` thành hàm dùng được cho cả ba nơi: nền theo trạng thái (thường / di chuột / đang chọn), bìa bo góc bên trái, hai dòng chữ, vùng bên phải tuỳ màn hình.

Danh sách bài: bên phải là thời lượng, cộng chỉ báo ba cột khi đang phát.
Hàng đợi tải: bên phải là trạng thái, cộng thanh tiến trình dưới tên.
Kết quả tìm: bên phải là thời lượng và lượt xem.

### 7.2 Tìm nhạc thành một trang, không còn là hộp thoại

`SearchDialog` đang là `QDialog` nên Windows cấp cho nó một thanh tiêu đề riêng — hai lớp chrome lồng nhau. Chuyển thành `SearchPage`, một trang trong `QStackedWidget` sẵn có, cạnh danh sách bài và hàng đợi tải.

Nút "+ Thêm nhạc" chuyển trang thay vì mở hộp thoại. Toàn bộ logic `QThread` và `YouTubeWorker` giữ nguyên — chỉ đổi vỏ.

Đổi lại: `tests/test_search_dialog.py` phải viết lại thành `test_search_page.py`. Chấp nhận.

### 7.3 Thanh phát

Bìa 56px có lề, tên bài và nghệ sĩ bên trái. Cụm điều khiển ở giữa: trước / nút phát tròn nền nhấn / sau. Thanh tua dưới cụm đó, hai đầu là nhãn thời gian. Bên phải: ngẫu nhiên, lặp, loa, thanh âm lượng — tất cả là biểu tượng, sáng lên màu nhấn khi bật.

`lặp: tắt` biến mất. Trạng thái lặp thể hiện bằng biểu tượng: tắt là mờ, lặp tất cả là sáng màu nhấn, lặp một bài là glyph `lap_mot`.

## 8. Trạng thái rỗng

Năm chỗ, mỗi chỗ một dòng tiêu đề và một dòng phụ; nơi nào có hành động rõ ràng thì kèm nút.

| Chỗ | Nội dung |
|---|---|
| Thư viện trống | dấu Mousike mờ, "Chưa có bài nào", nút "Thêm nhạc" |
| Lọc không khớp | "Không có bài nào khớp \<chữ đã gõ\>" |
| Hàng đợi trống | "Hàng đợi trống", "Bài bạn thêm sẽ hiện ở đây" |
| Tìm nhạc chưa gõ | "Gõ tên bài hát rồi Enter" |
| Tìm không ra kết quả | "Không tìm thấy kết quả nào" |

## 9. Đổi tên thành Mousike

Module mới `src/musicplayer/ui/logo.py`: `ve_logo(painter, x, y, canh)` vẽ dấu Sóng âm; `icon_app()` trả `QIcon` nhiều cỡ; `luu_ico(duong)` sinh file `.ico` cho PyInstaller — hiện `musicplayer.spec` đặt `icon=None` nên exe đang mang icon mặc định của PyInstaller.

`tray.py` bỏ hàm `ve_icon` riêng, dùng chung `logo.py`.

**Đổi:** tiêu đề cửa sổ, tooltip khay, tiêu đề thông báo, tên và mô tả extension, `Mousike.exe`, thư mục `dist/Mousike`, và `%APPDATA%\MusicPlayer` → `%APPDATA%\Mousike`.

Đổi đường `%APPDATA%` **phải kèm di trú**: nếu thư mục mới chưa có mà thư mục cũ có thì đổi tên nó. Không có bước này thì ai đang chạy chế độ cài đặt sẽ mở app lên thấy thư viện trống.

**Không đổi, cố ý:**

- Header `X-MusicPlayer-Token`. Đổi là extension đang chạy hỏng cho tới khi nạp lại và dán token lại, đổi lấy con số không vì không ai nhìn thấy chuỗi này.
- Package Python `musicplayer`. Đổi thì churn mọi import và mọi test, cũng không ai nhìn thấy. Tên sản phẩm khác tên gói là chuyện bình thường.
- Tên logger `musicplayer.*`, vì cùng lý do.

## 10. Hai lỗi chức năng sửa kèm

**Mã video thay vì tên bài.** Lúc xếp hàng từ URL thì chưa biết tên — chỉ có mã. Hàng đợi hiện "Đang lấy tên…" cho những mục như vậy, và cập nhật thành tên thật khi metadata về. Không gọi thêm API chỉ để lấy tên trước: thêm một lần gọi mạng có thể hỏng, để đổi lấy vài giây hiện nhãn đẹp hơn.

**Ô lọc hiện sai chỗ.** Ẩn ô lọc khi trang hiện tại không phải danh sách bài.

## 11. Kiểm thử

| Khối | Kiểm cái gì | Cần gì |
|---|---|---|
| `theme` | mọi khoá dùng trong QSS đều có trong `MAU`/`SO_DO` | không |
| `theme` | mười cặp màu đạt ngưỡng WCAG | không |
| `style` | `sinh_qss()` không ném `KeyError` | không |
| `icons` | mọi mã trong `MA` đều có trong font | không |
| `icons` | mọi tên trong `MA` đều có chữ lui | không |
| `icons` | có font thì trả glyph | không |
| `icons` | thiếu font thì trả chữ lui, không ném | giả lập font vắng |
| `logo` | vẽ ra pixmap khác rỗng ở 16px và 96px | `QApplication` |
| `logo` | `luu_ico` sinh file đọc lại được | thư mục tạm |
| dòng dùng chung | ba màn hình gọi cùng một hàm vẽ | không |
| trạng thái rỗng | hiện đúng khi danh sách rỗng, ẩn khi có dữ liệu | pytest-qt |
| trang Tìm | thay thế test hộp thoại cũ | pytest-qt |
| hàng đợi | nhãn hiện "Đang lấy tên…" chứ không phải mã | không |
| ô lọc | ẩn khi không ở trang danh sách | pytest-qt |
| di trú `%APPDATA%` | thư mục cũ được đổi tên, dữ liệu còn nguyên | thư mục tạm |

Phần không test tự động được: nó có **đẹp** không. Cái đó phải chụp ảnh ra nhìn, và người dùng quyết.

## 12. Thứ tự công việc

| Task | Nội dung | Vì sao ở vị trí này |
|---|---|---|
| 1 | `theme.py` mở rộng + test tương phản | nền móng, mọi thứ sau đọc từ đây |
| 2 | `icons.py` + đường lui | cần trước khi vẽ lại thanh phát |
| 3 | `logo.py` + icon khay + icon exe | độc lập, làm được song song |
| 4 | Cách vẽ dòng dùng chung + danh sách bài | khối lớn nhất |
| 5 | Thanh phát vẽ lại | cần Task 2 |
| 6 | Hàng đợi tải + sửa lỗi mã video | cần Task 4 |
| 7 | Tìm nhạc thành trang + ẩn ô lọc | cần Task 4 |
| 8 | Trạng thái rỗng năm chỗ | cần tất cả màn hình đã xong |
| 9 | Đổi tên + di trú `%APPDATA%` + build lại | cuối, vì nó chạm cả script build |

## 13. Sau bản này

4b — màn hình Cài đặt, viết trong ngôn ngữ này: chọn thư mục nhạc (di chuyển file thật và cập nhật database), hiện tổng dung lượng và số bài, và ba công tắc hiện chỉ sửa được bằng tay trong `config.json`.
