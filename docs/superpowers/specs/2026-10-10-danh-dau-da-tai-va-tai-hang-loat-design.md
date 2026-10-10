# Đánh dấu bài đã có và tải hàng loạt - thiết kế

Ngày: 2026-10-10
Trạng thái: CHỜ DUYỆT (chưa code)

## Mục tiêu

1. Bài nào đã có trong thư viện thì hiện dấu "Đã có" trong kết quả tìm kiếm và không cho xếp hàng tải lại.
2. Tải nhiều bài cùng lúc, theo hai cách:
   - **Danh sách phát**: dán link playlist công khai, hoặc playlist riêng tư khi có đăng nhập Google.
   - **Chọn nhiều trong kết quả tìm kiếm**: chọn nhiều dòng rồi xếp cả loạt vào hàng đợi.

## Phạm vi

Trong phạm vi:
- Kiểm tra trùng theo `video_id` bằng `Library.exists`, áp dụng cho kết quả tìm, playlist và cả hàng đợi đang chờ.
- Ô dán link kênh/playlist trong trang Tìm kiếm, tự nhận diện loại link.
- Đa chọn trong danh sách kết quả (Ctrl/Shift), nút "Xếp vào hàng đợi" xử lý cả loạt.
- Đăng nhập Google để đọc playlist riêng tư: chỉ dùng cookie từ trình duyệt Chrome cục bộ qua tùy chọn của yt-dlp (`cookiesfrombrowser`). Không lưu cookie vào config hay DB, không gửi đi đâu.

Ngoài phạm vi (làm sau nếu cần):
- Tải hàng loạt theo kênh YouTube (dán link kênh, lấy video của kênh).
- Nhóm tự tạo trong app.
- Đồng bộ playlist hai chiều, tải lại khi kênh có video mới.
- Tải album/mix của YouTube Music ở dạng đặc biệt (chỉ xử lý như playlist thường).

## Thiết kế

### 1. Kiểm tra trùng

- `YouTubeSource.search` và luồng kênh/playlist đều trả về danh sách `SearchResult` có `video_id`.
- Thêm một hàm thuần `danh_dau_da_co(ket_qua, library)` trả về mỗi kết quả kèm cờ `da_co`. Hàm này chỉ đọc, không ghi DB.
- Hàng đợi (`DownloadManager.them`) từ chối `video_id` đã có trong thư viện hoặc đang chờ/đang tải, và trả lại lý do để hiện thông báo. Đây là lớp chặn cuối cùng, không phụ thuộc giao diện.
- Dòng đã có: hiện nhãn "Đã có", chữ mờ, không cho chọn để tải.

### 2. Nguồn playlist

- Dùng yt-dlp với `extract_flat` để liệt kê, không tải nội dung. Danh sách trả về nhanh và không tốn băng thông.
- Nhận diện link playlist: có `list=` trong URL. Mở rộng `url_parse.py` và giữ nguyên test cũ.
- Playlist lớn có thể có nhiều trang. Liệt kê toàn bộ trên luồng nền, có nút hủy.
- Playlist riêng tư: nếu người dùng bật tùy chọn "Dùng đăng nhập Chrome" trong Cài đặt, thêm `cookiesfrombrowser=("chrome",)` vào opts. Mặc định tắt.

### 3. Tải hàng loạt

- Mỗi bài vẫn là một mục trong `DownloadManager`, nên hàng đợi, thử lại và xóa đã có sẵn; không tạo luồng tải song song mới.
- Giới hạn số tải đồng thời hiện có giữ nguyên, không tăng để tránh bị YouTube chặn.
- Khi xếp loạt, các bài đã có hoặc đã trong hàng đợi bị bỏ qua và báo số lượng: "Đã xếp 37, bỏ qua 13 bài đã có".

### 4. Giao diện

- Ô dán link playlist cạnh ô tìm kiếm, nhận diện link khi dán.
- Danh sách kết quả: cho phép chọn nhiều, thanh trạng thái hiện "Đã chọn N bài".
- Nút "Chọn tất cả bài chưa có" để thao tác nhanh.

## Kiểm thử

- Test đơn vị: `danh_dau_da_co`, nhận diện link kênh/playlist, lọc trùng khi xếp loạt.
- Test hàng đợi: từ chối bài đã có, từ chối bài đang chờ, không tạo mục trùng.
- Test giao diện: nhãn "Đã có" hiển thị, dòng đó không chọn được.
- Test mạng (đánh dấu `network`): liệt kê một playlist công khai nhỏ, chỉ chạy khi chủ động yêu cầu.
- Test cookie: mock `cookiesfrombrowser`, không chạy Chrome thật trong test.

## Rủi ro

- Chrome đang mở có thể khóa file cookie. yt-dlp báo lỗi khi đó. Cần thông báo rõ "Đóng Chrome rồi thử lại", không để app treo.
- YouTube có thể đổi cấu trúc playlist và làm `extract_flat` trả về ít dữ liệu. Ghi lại trong nhật ký để dễ phát hiện.
- Liệt kê playlist lớn tốn thời gian. Chạy trên luồng nền, có thể hủy.

## Câu hỏi còn lại cho người duyệt

- Tùy chọn Chrome cookie mặc định tắt có ổn không?
