# Kế hoạch triển khai rebuild giao diện Mousike theo phong cách ytm-rs

**Spec:** [2026-12-02-giao-dien-ytm-rs-design.md](../specs/2026-12-02-giao-dien-ytm-rs-design.md)  
**Chart:** [chart.md](../../../.unslop-anything/chart.md)  
**Nguyên tắc thực hiện (theo `unslop-anything`):** Tokens trước → Shared components → Khung cửa sổ (Shell) → Từng màn hình & hộp thoại → Kiểm chứng & dọn dẹp.

---

## Pha 1 — Tokens, Theme Sáng/Tối & Cấu hình (`theme.py`, `style.py`, `config.py`, `icons.py`)

### Task 1.1: Sửa bẫy khởi tạo `QFontDatabase` và bổ sung Reduce Motion
- **Files:** `src/musicplayer/ui/icons.py`, `src/musicplayer/ui/motion.py`
- **Chi tiết:**
  - Trong `icons.py::co_font_icon()`, kiểm tra `QCoreApplication.instance() is None` trước khi gọi `QFontDatabase.families()` để tránh crash PySide6 khi module gọi `sinh_qss()` mà chưa khởi tạo `QApplication` (hiện tượng đã thấy khi chạy `tests/test_theme.py` đứng trước các test khởi tạo `qapp`).
  - Trong `motion.py`, thêm hàm `giam_chuyen_dong() -> bool` đọc `SPI_GETCLIENTAREAANIMATION` trên Windows; mọi `QVariantAnimation` dùng thời lượng `0ms` khi người dùng tắt hiệu ứng hệ thống.

### Task 1.2: Bảng màu Dark/Light theo `ytm-rs` & `config.py`
- **Files:** `src/musicplayer/config.py`, `src/musicplayer/ui/theme.py`, `src/musicplayer/ui/style.py`
- **Chi tiết:**
  - Thêm `che_do_mau` (`"he_thong"` / `"toi"` / `"sang"`), `mau_nhan` (`"coral"`, `"cobalt"`, `"emerald"`, `"amber"`, `"violet"`), `sidebar_thu_gon` (`False`) vào `DEFAULTS` trong `config.py`; giữ ánh xạ tương thích từ khoá `theme` cũ.
  - Cập nhật `theme.py`: giữ nguyên 13 khoá `MAU`, thêm hàm đọc Dark/Light của Windows (`HKCU\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize\AppsUseLightTheme`), hàm `ap_dung_theme(che_do_mau, mau_nhan)`, thang `CO_CHU` (`16/14/12/11/9`) và `SO_DO` mới (`titlebar_cao: 52`, `sidebar_rong: 224`, `sidebar_thu_gon: 64`, `dong_cao: 50`, `bia_nho: 38`, `bia_lon: 48`, `thanh_duoi_cao: 70`).
  - Kiểm chứng tự động toàn bộ cặp màu trong `CAP_TUONG_PHAN` đạt chuẩn WCAG AA cho cả `toi` và `sang`.
  - Cập nhật `style.py`: bổ sung `:focus` ring sạch (`2px solid {nhan}` hoặc vẽ trong `paintEvent`), bỏ `outline: none` làm mất tiêu điểm bàn phím ở sidebar/nút điều khiển, style cho thanh tìm kiếm viên thuốc, Toast và bảng Cài đặt không viền card.

---

## Pha 2 — Shared Components & Dịch vụ dùng chung

### Task 2.1: Dịch vụ Lời bài hát dùng chung (`ui/lyrics_service.py`)
- **Files:** `src/musicplayer/ui/lyrics_service.py` (mới), `src/musicplayer/ui/lyrics_panel.py`, `src/musicplayer/ui/now_playing_view.py`
- **Chi tiết:**
  - Hợp nhất logic đọc `.lrc` cục bộ, tìm bất đồng bộ trên LRCLIB, lưu cache và phân biệt 4 trạng thái (*Đang tìm*, *Lỗi mạng / Không có mạng*, *Chưa có lời*, *Đã có lời*) vào `lyrics_service.py`.

### Task 2.2: Thành phần dòng, nút focus & Toast có Undo
- **Files:** `src/musicplayer/ui/row.py`, `src/musicplayer/ui/vector_icons.py`, `src/musicplayer/ui/toast.py` (mới)
- **Chi tiết:**
  - Cập nhật `vector_icons.py`: bổ sung các icon còn thiếu cho shell mới (`hamburger`, `tui`, `toi`, `sao_chep`, `them_playlist`, `keo`, `thong_ke`, `len_man_hinh`, `xuong_man_hinh`).
  - Cập nhật `row.py`: chiều cao `50px`, bìa `38×38`, bỏ sóng `sin()` giả → vẽ chỉ báo phát tĩnh + vạch trái `2.5px`, hỗ trợ vùng nút hover `♡` và `⋮`, thời lượng `tabular-nums`, vẽ focus indicator rõ khi dòng có focus bàn phím.
  - Tạo `ui/toast.py`: widget `ThanhThongBao` nổi ở góc dưới-phải trên `PlayerBar`, hỗ trợ callback `hoan_tac` với hẹn giờ tự đóng 4.5s.

---

## Pha 3 — Khung cửa sổ một mặt phẳng (`win_chrome.py`, `titlebar.py`, `sidebar.py`, `player_bar.py`)

### Task 3.1: Frameless Window & Top Bar (`win_chrome.py`, `titlebar.py`)
- **Files:** `src/musicplayer/ui/win_chrome.py`, `src/musicplayer/ui/titlebar.py` (mới)
- **Chi tiết:**
  - Nâng cấp `win_chrome.py` xử lý `WM_NCHITTEST` (biên resize `6px`, vùng kéo `HTCAPTION`, Aero Snap, bù margin khi maximize) khi chạy Windows thật; fallback an toàn khi `offscreen`.
  - Tạo `titlebar.py` (`ThanhTren`, cao `52px`): nút `≡`, logo Mousike, `< >` lịch sử điều hướng, ô tìm kiếm viên thuốc đồng bộ lọc thư viện + nhận dán link YouTube/nguồn ngoài, nút `Thêm nhạc`, nút `Thống kê`, badge cập nhật, cụm `— □ ×`.

### Task 3.2: Sidebar thu gọn được & Danh sách Playlist (`sidebar.py`)
- **Files:** `src/musicplayer/ui/sidebar.py`
- **Chi tiết:**
  - Hỗ trợ thu gọn `224px ↔ 64px` (`dat_thu_gon(bool)`).
  - Xoá bỏ `the_dang_phat` trùng lặp.
  - Giữ các API/thuộc tính tương thích (`khoa_cac_muc()`, `chon()`, `bo_chon_het()`, `dat_badge_tai()`, `da_chon`), thêm mục `tim`, nhóm `Playlist` (Smart playlists + danh sách playlist cá nhân + nút `+ Tạo`), menu chuột phải trên playlist, nhận sự kiện thả bài hát (`dragEnterEvent`/`dropEvent`) để thêm bài vào playlist.
  - Bật `TabFocus` và `setAccessibleName` cho toàn bộ nút.

### Task 3.3: Thanh phát đáy gắn sát mép (`player_bar.py`)
- **Files:** `src/musicplayer/ui/player_bar.py`
- **Chi tiết:**
  - Chuyển sang dock full-width cao `70px`, **thanh tua full-width sát mép trên** (có `SEEK_LIP` mở rộng vùng bấm lên trên + tooltip mốc thời gian khi hover/keo).
  - Bỏ cố định `RONG_COT_TEN = 144`: cột trái co giãn theo chiều rộng cửa sổ (elide theo kích thước thực tế khi layout, có nút `♡` ngay cạnh tên bài).
  - Gom thời lượng dạng `1:05 / 2:55` (tabular-nums) sang cụm phải cùng loa, âm lượng, tốc độ, hẹn giờ, lời, hàng đợi, mở Đang phát.
  - Bật `TabFocus`, vẽ focus ring và gắn `setAccessibleName` cho mọi nút.

---

## Pha 4 — Các màn hình & Hộp thoại

### Task 4.1: `MainWindow` mới + Quick Picks + Toast Undo (`main_window.py`)
- **Files:** `src/musicplayer/ui/main_window.py`, xoá/ngừng import `src/musicplayer/ui/hero_banner.py`
- **Chi tiết:**
  - Gỡ bỏ `TheNoiBat`, `nut_loc_yeu_thich` trùng lặp, `nut_playlist` dropdown, `_NenAmbient`.
  - Kết nối `ThanhTren` (lịch sử `< >`, thanh tìm kiếm chung, thu gọn sidebar), tích hợp `ThanhThongBao` (Toast + Undo cho *Xoá playlist*, *Gỡ khỏi hàng đợi*, *Gỡ khỏi playlist*).
  - Bổ sung khối **Nghe nhanh** (lưới 2–3 cột, tối đa 6–9 bài) ở đầu trang `Tất cả bài hát` khi đủ điều kiện và không đang lọc.
  - Bỏ gọi `setStyleSheet(sinh_qss())` khi chuyển bài (chỉ cập nhật màu ảnh bìa cho `ManHinhDangPhat` và vệt sáng `PlayerBar`); chỉ chạy `sinh_qss()` khi người dùng đổi Chế độ màu / Màu nhấn trong Cài đặt.

### Task 4.2: Danh sách / Lưới không viền card (`track_list.py`)
- **Files:** `src/musicplayer/ui/track_list.py`
- **Chi tiết:**
  - Cập nhật chế độ Danh sách (`dong_cao = 50`, nút hover `♡` và `⋮`, bỏ timer `_nhip_song`).
  - Cập nhật chế độ Lưới ảnh bìa: bỏ khung card viền bao ngoài từng bài, đặt ảnh bìa `144×144` bo `8px` trực tiếp lên nền cùng tiêu đề và nghệ sĩ bên dưới; bật kéo bài sang Sidebar.

### Task 4.3: Màn hình Đang phát — Apple Music Blur (`now_playing_view.py`)
- **Files:** `src/musicplayer/ui/now_playing_view.py`
- **Chi tiết:**
  - Render nền blur mesh từ ảnh bìa **1 lần khi đổi bài** + lớp scrim thích nghi độ sáng ảnh bìa; không chạy timer sóng nhạc trên ảnh bìa.
  - Thanh trên có `v` thu gọn và tab chuyển nhanh `Lời | Sắp phát`.
  - Bố cục 2 cột `45% / 55%`: bìa vuông lớn căn trái cùng tên bài/nghệ sĩ/nút `♡` bên dưới; cột lời cỡ lớn (`24px`) giữ nguyên kích thước dòng đang hát (chỉ đổi weight + alpha) để không giật layout khi đổi câu.

### Task 4.4: Hàng đợi kéo-thả, Mini Player, Cài đặt, Tìm kiếm, Đang tải & Thống kê
- **Files:** `up_next_panel.py`, `lyrics_panel.py`, `mini_overlay.py`, `settings_page.py`, `search_page.py`, `download_panel.py`, `stats_dialog.py`, `empty_state.py`
- **Chi tiết:**
  - `up_next_panel.py`: dùng `row.ve_dong` gọn, hỗ trợ kéo-thả đổi thứ tự và `Alt+↑/↓`, nút hover gỡ bài.
  - `mini_overlay.py`: dải ngang `360×96px` theo `ytm-rs` (bìa vuông trái, tên/nghệ sĩ tầng trên, 5 nút `♡ |< ▶ >| 🔊` tầng dưới, progress bar đáy, vẫn độc lập không import `Playback`/`Library`).
  - `settings_page.py`: bố cục 1 cột `max-width 680px`, bỏ 6 khung `the_nhom` và tiêu đề IN HOA, thêm chọn *Chế độ màu* (`Theo Windows / Tối / Sáng`) + *Màu nhấn*.
  - `stats_dialog.py`: bỏ 4 stat card viền hộp, đồng bộ Dark/Light với `theme.py`, bấm đúp top bài hát để phát.

---

## Pha 5 — Cập nhật Test & Kiểm chứng tổng thể

### Lưu ý tương thích test hiện có (đã đo trước khi sửa)
Khi rebuild UI theo spec mới, một số test cũ bám sát thiết kế Dot 6 trước đây cần được cập nhật đồng bộ cùng pha code tương ứng:
1. **Khởi tạo `QApplication` trước `QFontDatabase`:** `tests/test_theme.py` cần chạy an toàn cả khi chạy lẻ một mình (sẽ ổn sau Task 1.1 ở `icons.py`).
2. **Độ dài tên bài trong `PlayerBar`:** Test `tests/test_player_bar.py::test_dat_bai_thi_hien_ten_va_nghe_si` hiện đang fail ở baseline vì `RONG_COT_TEN = 144` cắt `'Noi nay co anh'` thành `'Noi nay co…'`; sau Task 3.3 cột tên co giãn động sẽ hiển thị trọn vẹn tên bài ở kích thước chuẩn.
3. **`test_theme.py` & `test_dot6_giao_dien_cao_cap.py`:** cập nhật giá trị kiểm tra `SO_DO` mới (`sidebar_rong`, `dong_cao`, `bia_nho`, `bia_lon`, `thanh_duoi_cao`), bổ sung test tương phản cho cả Dark và Light mode và bộ màu nhấn mới.
4. **`test_sidebar.py` & `test_main_window.py`:** cập nhật `khoa_cac_muc()` (có thêm `"tim"`), bỏ assertion kiểm tra `sidebar.the_dang_phat` (đã bỏ thẻ trùng lặp), bỏ assertion kiểm tra `HeroBanner` (`banner_noi_bat`), bổ sung test cho playlist trên sidebar, Toast/Undo và thanh điều hướng `< >`.
5. **`test_player_bar.py`:** bỏ `test_nut_dieu_khien_khong_nhan_tieu_diem` (vì đã cố ý khôi phục `TabFocus` theo chuẩn tiếp cận của `unslop-anything`), thay bằng test kiểm tra `TabFocus` + `accessibleName` + kích thước thanh đáy `70px`.
6. **`test_mini_overlay.py`:** cập nhật kích thước mới (`360×96px`), giữ nguyên `test_overlay_khong_cam_playback`.

### Lệnh kiểm chứng sau mỗi pha và cuối cùng
```powershell
$env:QT_QPA_PLATFORM = "offscreen"; .venv\Scripts\python.exe -m pytest tests/ -q
$env:PYTHONPATH = "src"; .venv\Scripts\python.exe -m musicplayer gui
.venv\Scripts\python.exe scripts/build.py
.venv\Scripts\python.exe scripts/check_build.py
```
Ngoài chạy test tự động, cần mở app thực tế trên Windows để kiểm tra Dark/Light mode, Aero Snap của frameless window, kích thước `900×600` / `1280×720` / `1920×1080`, DPI scaling và thao tác hoàn toàn bằng bàn phím (`Tab` / `Enter` / `Space` / `Esc`).

---

## Thực tế khác kế hoạch ở đâu

- **Đo lường `minimumWidth() <= 683px` & `minimumHeight() <= 480px`:** Phát hiện `DownloadPanel`, `hang_pill_widget`, `TrangThaiRong`, `_NhanTieuDeCoGian` (`min(72, ...)`), `_HopComboCoGian` (`AdjustToContents` với `minimumSizeHint <= 84`), và `self.chong` (`Ignored` vertical policy, `minimumHeight(80)`) giúp giữ `minimumWidth() = 640px` (offscreen `bench_ui.py`) / `666px` (Windows DirectWrite) và `minimumHeight() = 468px` ngay cả khi khối `Nghe nhanh` đang hiển thị.
- **Độ sâu bề mặt tối, font `"Segoe UI"` & phản hồi ảnh chụp thực tế:** Thay `"Segoe UI Variable"` và `QFont.StyleHint.Monospace` bằng `"Segoe UI"` không dùng `Monospace` ở `style.py`, `row.py`, `track_list.py`, `now_playing_view.py`, `mini_overlay.py`, `stats_dialog.py` để dấu tiếng Việt sắc nét và không đè dòng; nâng `BANG_NEN["toi"]` phân tầng (`#100f15` / `#17151f` / `#211e2c` / `#2a2638` / `#353047`), tăng `SO_DO["dong_cao"] = 56`, `bia_nho = 42`, `thanh_duoi_cao = 76`, bổ sung glow bìa tĩnh ở đỉnh `_NenNoiDung`, thẻ `Nghe nhanh` có viền tối đa 2 hàng (`cache.da_nap` cập nhật ảnh bìa bất đồng bộ, 0 `setStyleSheet`), `#hop_trong` trong suốt và `QEvent.Type.Resize` + `layout().activate()` cho `PlayerBar._khung_chu`.
- **Thu gọn xuống khay hệ thống & Win32 frameless chrome:** Nối `thanh_tren.yeu_cau_thu_nho` trực tiếp tới `MainWindow.thu_gon_xuong_khay()` (thay vì phụ thuộc sự kiện `WindowMinimized`), tăng kích thước nút cửa sổ `38×30` (`co_icon = 12.0`), và gọi `SetWindowPos(..., SWP_FRAMECHANGED)` trong `bat_aero_snap_win32()`.
- **An toàn `QThread` và vòng đời test:** Bổ sung `self.trang_tim.dung()` trong `MainWindow.closeEvent`, không ghi đè callback `dat_xep_hang` khi `download_manager` là `None`, bắt `RuntimeError` khi `QThreadPool` phát signal lúc shutdown trong `lyrics_service.py`, và fixture `autouse` khôi phục `dark_coral` trong `tests/conftest.py`.
- **Độ mượt `giam_chuyen_dong()` trên Windows:** Tôn trọng `SPI_GETCLIENTAREAANIMATION` trong `motion.py` và kiểm chứng cả hai nhánh trong `test_sidebar.py`.
- **Kiểm chứng tổng thể sau đợt polish:** `tests/test_theme.py` (`29 passed`), toàn bộ bộ test ngoài sandbox (`883 passed in 52.39s`, `0 failed, 0 skipped`), kiểm tra render Windows DirectWrite (`WA_DontShowOnScreen`) trên Dark/Now Playing/Light, và benchmark `bench_ui.py` (`track_switch_p50_ms`: `126.757 -> 30.554 ms`, `setStyleSheet`: `30 -> 0`, `active_anim_timers_while_playing`: `2 -> 0`, `minimum_width_px`: `951 -> 640 px`). Chưa đóng gói PyInstaller (`scripts/build.py`).
