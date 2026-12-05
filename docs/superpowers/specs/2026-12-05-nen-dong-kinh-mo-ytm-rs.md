# Spec: Nâng cấp giao diện Mousike — Living Ambient Canvas & Translucent Glass (Phương án 3)

**Ngày chốt:** 2026-12-05  
**Tham chiếu:** Video `ytm-rs` (`https://www.tiktok.com/@dungtuan_do/video/7713616422844255540`) + tiêu chuẩn kiểm định `/unslop-anything`  
**Phạm vi:** Chỉ nâng cấp tầng giao diện (`src/musicplayer/ui/`) và cấu hình giao diện (`config.py`), giữ nguyên toàn bộ backend (`playback.py`, `player.py`, `queue.py`, `library.py`, `downloader.py`, `local_server.py`).

---

## 1. Quyết định sản phẩm đã chốt
1. **Mặc định khi mở app:**
   - **Hiệu ứng nền (`kieu_nen`):** `"mesh_dong"` — **Nền động Apple Music Blur** (cũng hỗ trợ chuyển nhanh sang `"mica"` — Kính Windows Mica/Acrylic, hoặc `"tinh"` — Nền tĩnh tối giản trong Cài đặt).
   - **Màn hình mở đầu (Phương án 3):** Khi thư viện đã có nhạc, mở thẳng vào **Màn hình Đang phát tràn viền (Theater Mode)** giống khung hình 00:27 trong video TikTok (nền Apple Music Blur sống động + ảnh bìa lớn căn giữa + danh sách `Sắp phát` / `Lời`, hiển thị sẵn bài gần nhất/đang phát mà không tự phát nhạc ngoài ý muốn). Khi thư viện trống (lần đầu dùng app), giữ ở **Thư viện** để mời người dùng thêm nhạc.
2. **Tab mặc định ở Màn hình Đang phát:**
   - Lần đầu mở là **`Sắp phát`** (`"tab_dang_phat": "sap_phat"`), luôn có nội dung thật kể cả với bài offline chưa có lyrics, và tự ghi nhớ tab anh chọn gần nhất (`"sap_phat"` hoặc `"loi"`).

---

## 2. Kiến trúc kỹ thuật chi tiết

### 2.1 Canvas nền động toàn cửa sổ (`src/musicplayer/ui/ambient_canvas.py`)
- Lớp nền gốc duy nhất `NenDongToanCuaSo(QWidget)` (thay `QWidget` đặc cũ làm central widget của `MainWindow`):
  - **Trích bảng 4 màu sống động (`bang_mau_anh_bia` ở `ui/covers.py`):** chia ảnh bìa `24×24` thành 4 góc phần tư, lọc màu quá tối (`< 28`) / cháy trắng (`> 240`), đẩy nhẹ độ bão hòa (`×1.32`) và độ sáng phù hợp nền tối; fallback sang 4 sắc độ hài hòa theo `MAU["nhan"]` khi không có bìa.
  - **Lớp 1 — Base blur cache:** dựng **1 lần** mỗi khi đổi bài (scale `48×27` → tăng bão hòa nhẹ → `192×108` + `QGraphicsBlurEffect(radius=18)`), **tuyệt đối không chạy blur trong `paintEvent`**.
  - **Lớp 2 — Living Mesh Orbs (20 FPS):** vẽ 4 dải sáng `QRadialGradient` trôi chậm theo quỹ đạo lệch pha (chu kỳ 18–26s) lên buffer nhỏ `160×90px` rồi phóng mượt ra toàn cửa sổ (`< 2.5 ms/frame`).
  - **Lớp 3 — Crossfade 650ms:** khi đổi bài hát, chụp snapshot nền cũ (`160×90px`) và hòa chuyển mượt (`easeOutCubic`) sang nền mới.
  - **Lớp 4 — Scrim bảo vệ tương phản theo ngữ cảnh:**
    - *Đang phát (Theater Mode):* scrim nhẹ thích ứng theo độ sáng ảnh bìa (`alpha = 58..145`) + vignette mềm ở viền để giữ sắc màu rực rỡ mà chữ trắng vẫn đạt WCAG AA (`>= 4.5:1`).
    - *Thư viện / Cài đặt / Tìm kiếm:* phủ lớp tối dịu `rgba(11, 10, 17, 138..172)` (Tối) hoặc sáng dịu `rgba(248, 247, 252, 196..218)` (Sáng).
  - **Tự ngủ về 0% CPU:** timer 20 FPS **chỉ chạy** khi `kieu_nen == "mesh_dong"` **AND** đang phát nhạc (`playing`) **AND** cửa sổ đang hiển thị không thu nhỏ **AND** hệ thống không bật Reduce Motion (`not giam_chuyen_dong()`).

### 2.2 Hỗ trợ kính xuyên desktop Windows 11 (`ui/win_chrome.py`)
- Bổ sung `ap_dung_nen_kinh_win11(cua_so, bat)` gọi DWM `DWMWA_SYSTEMBACKDROP_TYPE` (`DWMSBT_TRANSIENTWINDOW` / `DWMSBT_MAINWINDOW`) khi chạy trên Windows 11 thật (`>= 22621`); nếu không hỗ trợ hoặc chạy offscreen thì tự rơi an toàn về `"mesh_dong"`.

### 2.3 Bề mặt kính bán trong suốt (`ui/theme.py`, `ui/style.py`)
- Bổ sung nhóm token kính (`kinh_thanh_tren`, `kinh_sidebar`, `kinh_thanh_duoi`, `kinh_thanh_duoi_dang_phat`, `kinh_the`, `kinh_the_hover`, `kinh_the_chon`, `vien_kinh`) cho cả Dark & Light.
- Xóa mảng nền đặc cũ (`_NenNoiDung`, nền đặc của `ThanhTren`, `Sidebar`, `PlayerBar`, `khung_phu`); giữ nền đặc cho popup (`QDialog`, `QMenu`, `QComboBox QAbstractItemView`).
- Bỏfocus ring đỏ ngay lúc mới mở app (chỉ hiện focus ring khi điều hướng bằng bàn phím `Tab`).

### 2.4 Thành phần giao diện cập nhật
- **`ThanhTren` (`ui/titlebar.py`):**
  - Thêm cụm tab chuyển nhanh ở bên trái: **`Đang phát` | `Thư viện`**.
  - Hỗ trợ chế độ tràn viền `dat_che_do_dang_phat(True)`: ẩn hamburger, chữ Mousike, `< >`, ô tìm kiếm, thống kê và nút `Thêm nhạc`; hiện cụm tab `Đang phát` | `Thư viện` bên trái, khoảng trống giữa để kéo cửa sổ, và `Sắp phát` | `Lời` (+ `Tải lại lời` khi ở tab Lời) + 3 nút `- □ ×` mỏng trong suốt bên phải.
- **`ManHinhDangPhat` (`ui/now_playing_view.py`):**
  - Bố cục 2 cột `44% / 56%`: căn giữa cân đối ảnh bìa lớn (`_KhungBiaLon`) với vầng sáng màu bìa dịu phía sau + bóng đổ 2 lớp; ẩn hàng nút trùng ở đầu khi nhúng trong `MainWindow`; cột phải kính trong suốt dùng dòng kính sáng (`nen_kinh=True` trong `row.py` & `up_next_panel.py`).
- **`Sidebar` (`ui/sidebar.py`):**
  - Mục playlist cá nhân nâng cấp lên `42px` kèm ảnh bìa vuông nhỏ `28×28px` bo góc `6px` + số bài hát bên dưới.
- **`PlayerBar` (`ui/player_bar.py`):**
  - Đồng bộ thuộc tính động `dang_phat="true"` để thanh đáy trong suốt hòa vào nền Apple Music Blur và giữ màu chữ/icon sáng rõ ngay cả khi app đặt Light mode.
- **`SettingsPage` (`ui/settings_page.py`):**
  - Trong suốt nền scroll area, bổ sung mục chọn **Hiệu ứng nền** (`Nền động (Apple Music)` / `Kính Windows (Mica)` / `Nền tĩnh`) lưu ngay vào `config.json` không cần restart.

---

## 3. Ràng buộc kỹ thuật & Kiểm thử
- `minimumWidth() <= 683px` và `minimumHeight() <= 480px` ở cả màn `Đang phát` và `Thư viện`.
- `track_switch_setstylesheet_calls == 0`, `ambient_frame_paint_ms < 4.0 ms`, `ambient_timer_stopped_when_paused == True`.
- Xoay vòng kiểm định hình ảnh thật bằng Windows DirectWrite (`WA_DontShowOnScreen`) trên đủ các màn hình: Đang phát (`Sắp phát` & `Lời`), Thư viện Tối, Thư viện Sáng, Cài đặt.
- Toàn bộ suite `pytest tests/ -q` đạt `0 failed, 0 skipped`.
