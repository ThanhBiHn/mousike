# Kế hoạch: đánh dấu bài đã có và tải hàng loạt

Spec: docs/superpowers/specs/2026-10-10-danh-dau-da-tai-va-tai-hang-loat-design.md

## Các bước

1. **Nhận diện link playlist** (`url_parse.py`)
   - Thêm `playlist_id_tu_url(text) -> str | None`, lấy giá trị `list=` từ URL youtube.com.
   - Test: link có `list=`, link không có, link video thường (không nhận nhầm).

2. **Liệt kê playlist** (`youtube_source.py`)
   - Thêm hàm thuần `build_flat_opts(...)`: yt-dlp với `extract_flat=True`, `skip_download=True`, và `cookiesfrombrowser=("chrome",)` khi bật.
   - Thêm `YouTubeSource.list_playlist(playlist_id, cookies_from_browser=False) -> list[SearchResult]`.
   - Map entry → `SearchResult`, thiếu duration/view thì để 0.
   - Test: mock `yt_dlp.YoutubeDL`, không gọi mạng thật. Có một test `network` đánh dấu riêng.

3. **Đánh dấu đã có** (`ui/search_page.py`, `ui/row.py`)
   - Hàm thuần `danh_dau_da_co(ket_qua, library) -> list[tuple[SearchResult, bool]]`.
   - Model giữ cờ `da_co` cho từng dòng; delegate vẽ nhãn "Đã có", chữ mờ.
   - Dòng đã có không cho chọn (không đưa vào danh sách tải).
   - Test: dòng đã có có nhãn, không được tính vào số bài xếp.

4. **Chọn nhiều và xếp loạt** (`ui/search_page.py`, `downloader.py`)
   - `SingleSelection` → `ExtendedSelection`.
   - `DownloadManager.them_nhieu(items) -> (so_da_xep, so_bo_qua)`: bỏ qua bài đã có trong thư viện, đang chờ hoặc đang tải. Phát `hang_doi_doi` một lần.
   - Nút "Xếp N bài vào hàng đợi" cập nhật theo lựa chọn; nút "Chọn tất cả bài chưa có".
   - Test: `them_nhieu` với trộn bài mới, bài đã có, bài trùng trong lô; số đếm đúng.

5. **Ô dán link playlist** (`ui/search_page.py`)
   - Khi nhấn Enter hoặc "Tải playlist" với link có `list=`: chạy `list_playlist` trên luồng nền (worker sẵn có), đổ kết quả vào cùng danh sách.
   - Lỗi hiện qua `that_bai` như tìm kiếm thường.
   - Test: worker nhận playlist id và phát `ket_qua_tim`; link không hợp lệ bị từ chối.

6. **Tùy chọn cookie Chrome** (`config.py`, `ui/settings_page.py`)
   - Khóa mới `playlist_dung_chrome_cookie` mặc định `False`.
   - Công tắc trong Cài đặt, nhóm "Tải nhạc". Dùng `ghi_khoa` như các công tắc khác.
   - Test: mặc định tắt; bật thì truyền `cookies_from_browser=True` vào worker.

7. **Kiểm chứng**
   - Chạy `pytest tests/ -q`. Mốc ban đầu: 644 passed, 5 skipped, 1 error (lỗi có sẵn ở `test_downloader.py`, chỉ lộ khi chạy cả bộ).
   - Chạy app thật bằng `python -m musicplayer gui` để xem giao diện.

## Thực tế khác kế hoạch ở đâu

- **Nhận diện playlist (đã đổi theo ý người dùng):** ban đầu chỉ nhận `playlist?list=`. Sau khi test thật, mix tự động `list=RD...` không mở được qua `/playlist`, chỉ mở được qua `watch?v=...&list=...`. Người dùng chọn coi link watch có `list=` là danh sách, nên `url_danh_sach_tu_text` giữ nguyên dạng watch. `video_id_tu_url` vẫn trả về một bài cho đường clipboard và extension.
- **Liệt kê thật:** mix `RDq8zsrBrbPLE` trả về 350 bài trong 11,5 giây, không trùng video_id.
- **Nhãn "Đã có" cập nhật khi tải xong:** nối `tai_xong` của `DownloadManager` vào `lam_moi_da_co`, và làm mới khi mở lại trang tìm kiếm (`showEvent`).
- **Nhãn nút:** rút ngắn thành "Xếp N bài", "Chọn mới" để giữ độ rộng tối thiểu của cửa sổ. Test `test_cua_so_thu_hep_duoc` yêu cầu cửa sổ snap được trên màn hình 1366, và chữ dài đã làm nó vượt giới hạn 683px.
- **Nhãn trạng thái:** bật xuống dòng. Chữ dài như "Đã xếp 37 bài, bỏ qua 13..." cũng kéo độ rộng tối thiểu của cửa sổ.
- **Lọc trùng trong lô:** không cần logic riêng. `QueueStore.them` đã từ chối bài đang chờ hoặc đang tải, nên lô có bài trùng vẫn đúng.
- **Dòng đã có không chọn được:** làm bằng `flags()` trong model thay vì chặn ở nơi khác, để `Chọn mới` và Ctrl/Shift đều tự bỏ qua.
- **Chưa kiểm chứng trực tiếp với YouTube:** phần liệt kê playlist được test bằng mock yt-dlp. Chưa có test mạng thật, nên chưa biết `extract_flat` trả về gì với playlist công khai thật.
- **Không đổi test cũ:** test `test_worker_khong_cham_database` vẫn pass, nên worker chỉ gọi `list_playlist` và không đụng DB.
