# Thiết kế rebuild giao diện Mousike theo phong cách ytm-rs

**Ngày:** 2026-12-02  
**Trạng thái:** Chờ duyệt  
**Tham chiếu:** [grapedjuice/ytm-rs](https://github.com/grapedjuice/ytm-rs) · Hồ sơ dự án [chart.md](../../../.unslop-anything/chart.md)

---

## 1. Bối cảnh & Mục tiêu

### 1.1. Mục tiêu
Rebuild toàn bộ lớp giao diện (`src/musicplayer/ui/`) của Mousike trên Windows theo ngôn ngữ thiết kế của `ytm-rs`:
- **Cửa sổ một mặt phẳng (Single-Surface Shell):** Không viền hệ thống tách rời; thanh tiêu đề tích hợp chung hàng với điều hướng và ô tìm kiếm, sidebar thu gọn được thành dải icon, thanh phát đáy full-width với đường tua chạy sát mép trên.
- **Tôn vinh nội dung, xoá bỏ chrome trùng lặp:** Bỏ `TheNoiBat` (`HeroBanner`) và thẻ `the_dang_phat` trùng lặp ở sidebar; đưa danh sách playlist và bộ lọc lên vị trí trực tiếp nhất để mở app là thấy nhạc ngay.
- **Đủ cả Dark mode & Light mode:** Theo chế độ Sáng/Tối của Windows hoặc chọn tay, giữ đúng độ tương phản WCAG AA trên mọi bề mặt.
- **Màn hình Đang phát (Now Playing):** Tạm thời triển khai thật kỹ **1 kiểu duy nhất — Apple Music Blur** (ảnh bìa lớn bên trái, lời cỡ lớn bên phải trên nền mesh mờ chiết xuất tĩnh từ ảnh bìa).
- **Khắc phục triệt để các điểm yếu UX theo `unslop-anything`:** Khôi phục điều hướng bàn phím (`Tab` + focus ring rõ), gắn `accessibleName` cho toàn bộ nút icon, thêm kéo-thả hàng đợi phát, thêm **Toast có Hoàn tác (Undo)** cho thao tác xoá playlist/gỡ hàng đợi, và **loại bỏ việc gọi `setStyleSheet(sinh_qss())` toàn cửa sổ mỗi lần đổi bài**.

### 1.2. Phạm vi giữ nguyên (Off limits)
Chỉ thay đổi tầng UI. Không sửa logic nghiệp vụ, cơ sở dữ liệu hay giao thức mạng ở các module lõi:
`playback.py`, `player.py`, `queue.py`, `library.py`, `downloader.py`, `youtube_source.py`, `local_server.py`, `local_import.py`, `cli.py`.
Không thêm tính năng streaming, Jam/Listen Together, Spotify transfer, Equalizer 10-band hay Discord/Last.fm.

---

## 2. Hệ thống Token & Màu sắc (`ui/theme.py`, `ui/style.py`, `config.py`)

### 2.1. Cấu hình giao diện mới (`config.py`)
Bổ sung/chuẩn hoá các khoá cấu hình UI trong `DEFAULTS`:
- `che_do_mau`: `"he_thong"` (mặc định, tự đọc `HKCU\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize\AppsUseLightTheme`), `"toi"`, `"sang"`.
- `mau_nhan`: `"coral"` (mặc định kiểu ytm-rs), `"cobalt"`, `"emerald"`, `"amber"`, `"violet"`.
- `sidebar_thu_gon`: `False` (ghi nhớ trạng thái mở rộng `224px` hoặc thu gọn `64px`).
- Giữ `mau_nhan_tu_dong` (`True`): khi bật, màu ảnh bìa chỉ nhuộm **nền màn hình Đang phát, vệt sáng nhẹ ở thanh đáy và tiến trình**, **không** gọi lại `setStyleSheet(sinh_qss())` toàn cửa sổ để tránh giật UI khi chuyển bài.
- Tương thích ngược: Nếu `config.json` cũ còn khoá `theme` (`obsidian`, `violet`, `emerald`, `amber`, `rose`), ánh xạ sang `mau_nhan` tương ứng khi nạp config lần đầu.

### 2.2. Bảng màu Dark & Light (WCAG AA)

Giữ nguyên toàn bộ khoá trong `MAU` để tương thích với delegate & test (`nen`, `nen_phu`, `nen_noi`, `nen_chon`, `vien`, `chu`, `chu_vua`, `chu_mo`, `nhan`, `nhan_sang`, `nhan_toi`, `tren_nhan`, `loi`):

| Token | Dark (`toi`) | Light (`sang`) | Vai trò |
|---|---|---|---|
| `nen` | `#0c0a0e` | `#f6f4f8` | Nền trang chính |
| `nen_phu` | `#141118` | `#efecf3` | Sidebar, thanh đáy, ngăn kéo phải |
| `nen_noi` | `#1c1820` | `#ffffff` | Ô nhập, nút phụ, menu, pop-up |
| `nen_chon` | `#26222a` | `#e5e0ec` | Mục đang chọn / nền track slider |
| `vien` | `#2a2530` | `#ddd7e6` | Đường kẻ hairline 1px |
| `chu` | `#f2f0f5` | `#16141a` | Chữ chính (≥ 14:1) |
| `chu_vua` | `#b2acba` | `#56525e` | Nghệ sĩ, nhãn phụ (≥ 7:1) |
| `chu_mo` | `#827c8c` | `#6f6878` | Thời lượng, gợi ý (≥ 4.5:1 trên `nen`) |
| `nhan` | `#ff4d62` | `#c91d36` | Màu nhấn chính (coral-red kiểu ytm-rs, ≥ 4.5:1) |
| `nhan_sang` | `#ff7080` | `#e02b45` | Hover của nhấn |
| `nhan_toi` | `#e03349` | `#a6152a` | Pressed của nhấn |
| `tren_nhan` | `#ffffff` | `#ffffff` | Chữ/icon trên nền `nhan` |
| `loi` | `#f87171` | `#c81e1e` | Trạng thái lỗi (≥ 4.5:1) |

- Bộ màu nhấn tuỳ chọn (`BO_MAU_NHAN`) định nghĩa tách riêng cặp giá trị `(nhan, nhan_sang, nhan_toi, tren_nhan)` cho **Dark** và **Light**, đảm bảo mọi cặp màu trong `CAP_TUONG_PHAN` đạt chuẩn WCAG AA (`>= 4.5:1` với chữ chính/vừa/accent, `>= 3.0:1` với `chu_mo`).

### 2.3. Thang chữ & Số đo (`CO_CHU`, `SO_DO`)
- **Typography:** Giữ họ font hệ thống Windows (`"Segoe UI Variable", "Segoe UI", sans-serif`) + monospace/tabular cho thời lượng và mốc thời gian (`QFont.StyleHint.Monospace`, `tabular-nums` khi vẽ số).
- **`CO_CHU` (giảm dần chặt chẽ):** `lon: 16`, `vua: 14`, `thuong: 12`, `nho: 11`, `rat_nho: 9`.
- **`SO_DO`:**
  - `titlebar_cao: 52`
  - `sidebar_rong: 224`
  - `sidebar_thu_gon: 64`
  - `dong_cao: 50`
  - `bia_nho: 38`
  - `bia_lon: 48`
  - `thanh_duoi_cao: 70`
  - `bo_goc: 8`, `bo_goc_bia: 6`, `bo_goc_nut: 18`
  - `le_nho: 8`, `le: 12`, `le_lon: 20`

### 2.4. Khả năng tiếp cận (Accessibility & Focus)
- Bỏ `FocusPolicy.NoFocus` khỏi các nút điều hướng sidebar, chip lọc, nút điều khiển ở `PlayerBar` và `TopBar`; dùng `Qt.FocusPolicy.TabFocus` (hoặc `StrongFocus` với thanh trượt & danh sách).
- Vẽ **vòng focus 2px** màu `MAU["nhan"]` khi widget nhận focus từ bàn phím (ẩn viền nét đứt mặc định của Qt bằng QSS `:focus` sạch hoặc vẽ trong `paintEvent` khi `hasFocus()`).
- Gắn `setAccessibleName(...)` cho mọi nút chỉ có icon ở TopBar, Sidebar, PlayerBar, MiniOverlay và dòng bài hát.
- Kiểm tra giảm chuyển động (`Reduce Motion` / `SystemParametersInfoW SPI_GETCLIENTAREAANIMATION`): khi Windows tắt animation, mọi `QVariantAnimation` đặt thời lượng về `0ms`.

---

## 3. Cửa sổ một mặt phẳng & Thanh trên cùng (`ui/titlebar.py`, `ui/win_chrome.py`)

### 3.1. Frameless Window chuẩn Windows 10/11
- Trên Windows thật (`sys.platform == "win32"` và không chạy `offscreen`), bật `Qt.WindowType.FramelessWindowHint` kết hợp giữ style hệ thống (`WS_THICKFRAME | WS_CAPTION | WS_MAXIMIZEBOX | WS_MINIMIZEBOX`) và xử lý `WM_NCHITTEST` trong `nativeEvent`:
  - Trả `HTTOPLEFT / HTTOP / HTRIGHT / HTBOTTOM...` cho vùng biên `6px` để kéo giãn cửa sổ mượt và hỗ trợ **Windows Aero Snap** (kéo sát mép màn hình, `Win + Mũi tên`).
  - Trả `HTCAPTION` cho vùng trống của thanh trên cùng (`titlebar_cao = 52px`), ngoại trừ các widget tương tác (nút, ô tìm kiếm). Double-click vùng trống để phóng to/thu nhỏ cửa sổ.
  - Khi phóng to (`isMaximized()`), tự bù margin khung màn hình (`WM_NCCALCSIZE` hoặc padding `GetSystemMetrics`) để mép cửa sổ không bị lẹm ra ngoài màn hình.
- Trong môi trường `offscreen` hoặc non-Win32: tự động fallback an toàn, bỏ qua gọi Win32 API mà vẫn giữ đủ layout thanh trên cùng.

### 3.2. Bố cục Thanh trên cùng (`TopBar`, cao `52px`)
1 hàng duy nhất trải hết chiều ngang phía trên của `MainWindow`:
- **Cụm trái (khớp mép Sidebar):**
  - Nút `≡` (`36×36`, icon hamburger vector): thu gọn/mở rộng Sidebar (`224px ↔ 64px`).
  - Logo Mousike (`26×26`) + chữ `Mousike` (15px Bold). Bấm để quay về `Tất cả bài hát`.
- **Cụm giữa (điều hướng + ô tìm kiếm viên thuốc kiểu ytm-rs):**
  - Hai nút `<` và `>` (`30×30`): lùi / tiến lịch sử trang (`tat_ca`, `gan_day`, `dang_tai`, `tim`, `cai_dat`, hoặc `playlist_id`).
  - **Ô tìm kiếm viên thuốc (`o_tim`, cao `36px`, bo tròn `18px`, rộng tối đa `460px` co giãn):**
    - Khi ở trang Thư viện / Nghe gần đây / Playlist: gõ để **lọc tức thì** trong thư viện (giữ shortcut `Ctrl+F` focus vào đây).
    - Nếu người dùng dán **link YouTube / playlist / SoundCloud / TikTok / Bandcamp** và nhấn `Enter` ở bất kỳ trang nào: tự động xếp vào hàng đợi tải (hoặc mở trang `Thêm nhạc` nếu là link playlist cần chọn bài) và báo Toast.
    - Nút `✕` xoá nhanh nội dung bên trong ô tìm kiếm.
- **Cụm phải:**
  - Nút pill `Thêm nhạc` (nền `nhan` hoặc nổi bật rõ là primary action, mở trang `SearchPage`).
  - Nút icon `Thống kê` (`HopThongKe`) + badge cập nhật `↑ vX.Y` (chỉ hiện khi có bản mới).
  - Trên Windows: cụm 3 nút cửa sổ kiểu tối giản (`—` Thu nhỏ về khay/mini overlay, `□` Phóng to/Khôi phục, `×` Thoát hẳn).

---

## 4. Sidebar thu gọn được (`ui/sidebar.py`)

- **Chiều rộng:** `224px` (mở rộng) ↔ `64px` (dải icon thu gọn). Lưu trạng thái vào config `sidebar_thu_gon`.
- **Xoá bỏ** hoàn toàn thẻ `the_dang_phat` ở đáy sidebar để không lặp thông tin của `PlayerBar` và nhường chỗ cho danh sách playlist.
- **Bố cục từ trên xuống dưới:**
  1. **Nhóm chính (4 mục cố định):**
     - `Tất cả bài hát` (`tat_ca`)
     - `Nghe gần đây` (`gan_day`)
     - `Đang tải` (`dang_tai`, kèm `badge_tai` / `badge_tai_loi`)
     - `Thêm nhạc` (`tim`)
  2. **Đường kẻ ngang mảnh `1px` (`vien`)**
  3. **Nhóm Playlist (có thanh cuộn dọc độc lập khi dài):**
     - Hàng tiêu đề `Playlist` (Sentence case, semibold — **không IN HOA giãn chữ**) + nút `+` tạo playlist mới.
     - 4 mục danh sách thông minh gọn: `Yêu thích`, `Nghe nhiều nhất`, `Mới thêm`, `Chưa từng nghe`.
     - Danh sách playlist cá nhân của người dùng (hiện tên + số bài bên phải khi mở rộng; khi thu gọn hiện avatar chữ cái/icon kèm tooltip tên đầy đủ).
     - Chuột phải lên từng playlist mở menu: *Đổi tên*, *Xuất M3U*, *Xuất thư mục/USB*, *Xoá playlist*.
     - **Kéo-thả bài hát (Drag & Drop):** cho phép kéo 1 hoặc nhiều dòng từ `TrackListView` thả thẳng lên mục playlist ở sidebar để thêm vào playlist đó.
  4. **Đáy Sidebar (tách bằng hairline `1px`):**
     - `Cài đặt` (`cai_dat`).
- **Trạng thái mục đang chọn:** nền pill bo `8px` (`nen_chon` dịu nhẹ) + vạch nhấn mảnh `3px` bên trái, chữ/icon sáng rõ.

---

## 5. Trang Thư viện, Nghe nhanh & Danh sách / Lưới (`ui/main_window.py`, `ui/track_list.py`, `ui/row.py`)

### 5.1. Loại bỏ thành phần thừa ở khu vực nội dung
- **Xoá bỏ `TheNoiBat` (`HeroBanner`)** cao `104px`.
- **Xoá bỏ nút `★ Yêu thích` và dropdown `Playlist ▾`** ở header (đã nằm gọn trong Sidebar).
- **Loại bỏ `_NenAmbient` nặng nề ở danh sách chính:** nền vùng danh sách giữ phẳng sạch theo Dark/Light mode để chữ và ảnh bìa đạt độ nét tối đa.

### 5.2. Đầu trang Thư viện gọn 1 dòng + Chip lọc
- **Hàng tiêu đề:**
  - Trái: Tên mục hiện tại (`Tất cả bài hát`, tên playlist...) cỡ `20px Bold` + `nhan_thong_ke_trang` (`128 bài · 7 giờ 42 phút`, luôn là thông tin thật, không bao giờ bị ghi đè bởi thông báo hành động).
  - Phải: Nút `Phát tất cả` (chỉ hiện khi danh sách có bài), `QComboBox` sắp xếp (`Mới thêm`, `Ngẫu nhiên`, `Tên A–Z`, `Nghệ sĩ`, `Thời lượng`), và nút chuyển chế độ `Danh sách / Lưới`.
- **Dải chip lọc nhanh (`hang_pill_widget`):** Giữ duy nhất **1 hàng** khi đang ở `Tất cả bài hát` (`Tất cả`, `Yêu thích`, `Nghe nhiều`, `Mới thêm`, `Chưa nghe`), đồng bộ hai chiều với Sidebar.

### 5.3. Khối "Nghe nhanh" (Quick Picks kiểu `ytm-rs`)
- Hiển thị ngay trên đầu trang `Tất cả bài hát` (chỉ hiện khi không nhập từ khoá lọc, thư viện có ≥ 12 bài và có bài đã từng nghe hoặc yêu thích; tự thu gọn ở cửa sổ hẹp `< 520px` chiều cao).
- Trình bày dạng lưới **2–3 cột × 3 hàng** (tối đa 6–9 bài) lấy từ `Nghe gần đây` / `Nghe nhiều nhất`: mỗi ô gồm ảnh bìa `40×40` bo `6px` + tên bài + nghệ sĩ + thời lượng, click 1 lần là phát ngay.

### 5.4. Danh sách bài hát (`row.py`)
- Chiều cao dòng: `50px`, ảnh bìa `38×38` bo `6px`.
- **Chỉ báo đang phát trung thực:** Bỏ 3 cột sóng `sin()` chạy timer giả; thay bằng vạch nhấn `2.5px` sát mép trái + icon Play/Pause tĩnh (nếu đang phát hoặc tạm dừng) hoặc số thứ tự mờ ở mép trái.
- **Thao tác nhanh khi hover:** Hiện nút `♡ / ♥` (Yêu thích) và `⋮` (Menu chuột phải) sát bên phải cột thời lượng để thao tác 1 chạm mà không cần nhớ chuột phải.
- **Thời lượng:** Canh phải thẳng hàng với font tabular-nums.
- Hỗ trợ kéo bài từ `TrackListView` (DragEnabled) để thả vào playlist ở Sidebar.

### 5.5. Chế độ Lưới ảnh bìa (`Album Grid` trong `track_list.py`)
- **Bỏ hộp thẻ card viền 1px bọc quanh mỗi bài:** Vẽ trực tiếp ảnh bìa vuông `144×144` bo `8px` trên nền (chỉ thêm hairline `1px` cực mảnh quanh chính ảnh bìa để không chìm vào nền tối) + tên bài (`13px DemiBold`) + nghệ sĩ (`11px`).
- Khi hover ảnh bìa: hiện nút tròn Play (`36×36`, nền `nhan` hoặc trắng tương phản cao) ở góc dưới-phải của ảnh bìa + badge thời lượng khi chưa hover.

---

## 6. Thanh phát đáy (`ui/player_bar.py`)

Thiết kế lại từ Floating Glass Dock (`84px`, hở mép 8px) thành **thanh đáy nguyên khối gắn sát mép dưới cửa sổ (`70px`, full-width)** giống `ytm-rs`:

1. **Thanh tua full-width chạy sát mép trên của dock:**
   - Bình thường là đường mảnh `2.5px` kéo dài từ mép trái tới mép phải cửa sổ; khi di chuột hoặc kéo (gồm vùng đệm `6px` phía trên), rãnh nở lên `5px` + hiện nút kéo tròn và tooltip mốc thời gian tại vị trí con trỏ.
2. **Bố cục 1 hàng 3 cụm cân đối:**
   - **Trái (giãn theo tỉ lệ, tối thiểu `180px`, không cắt cứng `144px`):** Ảnh bìa `48×48` bo `6px` (click mở `ManHinhDangPhat`) + Tên bài (`13px DemiBold`, elide động theo chiều rộng thực tế) & Nghệ sĩ (`11px`) + nút `♡ / ♥` Yêu thích ngay bên cạnh.
   - **Giữa (cụm 5 nút điều khiển cân giữa):** `Ngẫu nhiên` (`30×30`) · `Trước` (`32×32`) · **Nút tròn `Play/Pause` (`38×38`, tương phản cao)** · `Sau` (`32×32`) · `Lặp` (`30×30`).
   - **Phải (cụm trạng thái & công cụ gọn):** Mốc thời gian `1:05 / 2:55` (tabular-nums) · nút `Loa` + thanh âm lượng mảnh (`76px`) · nút `Tốc độ` (`1x`) · nút `Hẹn giờ` · nút `Lời` · nút `Hàng đợi` · nút `^` mở/đóng màn hình Đang phát.

---

## 7. Màn hình Đang phát — Apple Music Blur (`ui/now_playing_view.py`, `ui/lyrics_service.py`)

Chỉ giữ **1 kiểu duy nhất: Apple Music Blur** (mô phỏng trực tiếp ảnh chính của `ytm-rs`):

1. **Nền Apple Music Blur mượt & nhẹ:**
   - Khi đổi bài, tạo **1 lần duy nhất** ảnh nền mesh/gradient pha trộn 3–4 vùng màu lấy từ ảnh bìa + làm mờ bán kính lớn (`QGraphicsBlurEffect`), phủ thêm lớp scrim cân bằng độ sáng để chữ trắng (`#ffffff`) luôn đạt tương phản ≥ 4.5:1 kể cả khi ảnh bìa sáng chói.
   - **Không** chạy timer animation hay blur lại mỗi frame — đổi bài mới render 1 lần rồi cache theo `(cover_path, kích thước)`.
2. **Thanh trên màn hình Đang phát:**
   - Trái: nút `v` (`Thu gọn`, `Esc`) + tiêu đề bài hát nhỏ mờ khi cuộn.
   - Phải: 2 tab chuyển nhanh **`Lời` | `Sắp phát`** + nút `Tải lại lời`.
3. **Bố cục 2 cột (tỉ lệ `45% / 55%`):**
   - **Cột trái:**
     - Ảnh bìa vuông lớn (tự co giãn theo cửa sổ `260px` – `380px`, bo `12px`, đổ bóng mềm 2 lớp + viền sáng `1px` rất mảnh). **Không dán sóng nhạc `sin()` giả lên góc ảnh.**
     - Ngay dưới ảnh bìa (căn trái thẳng mép ảnh): Tên bài (`22px Bold`), Nghệ sĩ (`14px`, mờ 80%) + nút `♡` Yêu thích + thông tin thời lượng / lượt nghe.
   - **Cột phải (chuyển được giữa `Lời` và `Sắp phát`):**
     - **Tab Lời:** Căn trái hoàn toàn, font chữ lớn (`24px` câu đang hát trắng rõ `alpha 255`, các câu xung quanh `22px` dịu xuống `alpha 110–140` thay đổi **bằng độ đậm & alpha, không nhảy size chữ** gây giật dòng). Cuộn mượt đặt câu đang hát ở vị trí 1/3 trên khung nhìn; click vào bất kỳ câu nào để tua.
     - **Tab Sắp phát:** Tái sử dụng `BangHangDoiPhat` với nền trong suốt để xem, nhảy bài và kéo-thả thứ tự ngay trong chế độ Đang phát.
4. **Dịch vụ Lời bài hát dùng chung (`ui/lyrics_service.py`):**
   - Tách việc đọc `.lrc` cục bộ, truy vấn LRCLIB bất đồng bộ và lưu cache khỏi `BangLoiBaiHat` và `ManHinhDangPhat` để tránh tải trùng lặp và hiển thị đồng nhất 4 trạng thái (*Đang tìm lời*, *Không có mạng / Lỗi kèm nút Thử lại*, *Chưa có lời*, *Có lời đồng bộ / thường*).

---

## 8. Ngăn kéo phải, Mini Player, Cài đặt, Tìm kiếm, Đang tải, Thống kê & Toast/Undo

- **Toast có Hoàn tác (`ui/toast.py`):**
  - Hiện nổi ở góc dưới-phải ngay phía trên `PlayerBar`, tự ẩn sau 4.5 giây.
  - Dùng cho thông báo nhanh (*Đã thêm vào playlist*, *Đã xuất M3U*, *Đã xếp tải*) và nút **`Hoàn tác`** cho các thao tác huỷ có thể khôi phục (*Xoá playlist*, *Gỡ bài khỏi hàng đợi*, *Gỡ bài khỏi playlist*).
  - **Không** dùng `nhan_thong_ke_trang` để hiện thông báo tạm nữa.
- **Ngăn kéo phải (`_KhungPhu` + `BangHangDoiPhat` + `BangLoiBaiHat`):**
  - Dùng chung `row.ve_dong` phiên bản gọn (`44px`, ảnh bìa `32×32`) trong `BangHangDoiPhat` thay vì chuỗi text thô `1. Tên — Nghệ sĩ`.
  - Hỗ trợ **kéo-thả đổi thứ tự trực tiếp** và phím `Alt+↑` / `Alt+↓`, bỏ 2 nút `↑ Lên` / `↓ Xuống` cồng kềnh; nút `Gỡ` hiện khi hover từng dòng.
- **Mini Player (`ui/mini_overlay.py`):**
  - Tái thiết kế thành **dải ngang nhỏ gọn `360×96px`** giống ảnh `Mini player` của `ytm-rs`:
    - Ảnh bìa vuông lớn sát mép trái (`72×72` bo `8px`).
    - Cột phải tầng trên: Tên bài + Nghệ sĩ + 2 nút nhỏ `Mở rộng` / `Ẩn` hiện khi hover thẻ.
    - Cột phải tầng dưới: Hàng 5 nút cân đối (`♡`, `|<`, **nút tròn trắng `Play/Pause`**, `>|`, `Loa` + cuộn chuột chỉnh âm lượng).
    - Thanh tiến trình mảnh `3px` chạy sát cạnh dưới.
    - Giữ nguyên nguyên tắc kiến trúc: chỉ phát Signal, **không** import `Playback` hay `Library`.
- **Trang Cài đặt (`ui/settings_page.py`):**
  - Bỏ 6 khung `the_nhom` viền card và bỏ tiêu đề IN HOA giãn cách.
  - Chuyển sang 1 cột `max-width: 680px` căn giữa, phân nhóm bằng đường kẻ hairline `1px` + tiêu đề **Sentence case** đậm (`Giao diện`, `Thư viện`, `Tải nhạc`, `Tích hợp`, `Bàn phím`, `Cập nhật ứng dụng`).
  - Nhóm **Giao diện** có chọn `Chế độ màu` (`Theo Windows` / `Tối` / `Sáng`) và chọn `Màu nhấn` trực quan (các chấm tròn màu có tên + vòng chọn), giữ công tắc `Tự đổi màu nhấn theo ảnh bìa`.
- **Trang Tìm kiếm (`ui/search_page.py`) & Đang tải (`ui/download_panel.py`):**
  - Bỏ trùng lặp ô nhập khi có TopBar: thanh search ở TopBar và ô tìm của `SearchPage` đồng bộ với nhau; hiển thị trạng thái rõ khi thiếu API key YouTube (kèm nút mở thẳng `Cài đặt`) hoặc mất mạng.
  - `DownloadPanel` giữ 1 hàng nút hành động rõ chính/phụ, hỗ trợ chuột phải và nút hành động trực tiếp khi hover dòng lỗi (`Thử lại`, `Huỷ`).
- **Hộp thoại Thống kê (`ui/stats_dialog.py`) & Sửa bài:**
  - Dùng hoàn toàn token từ `theme.py` (hỗ trợ cả Dark & Light, bỏ inline stylesheet cứng); bỏ 4 stat card viền hộp, thay bằng hàng số liệu lớn `tabular-nums` ngăn bởi hairline và danh sách Top bài hát (click đúp để phát ngay).
