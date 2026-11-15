# Vận hành và bảo trì

> 🌐 Language / Ngôn ngữ: [English](OPERATIONS.md) | **Tiếng Việt**

## Theo dõi dịch vụ

- Xác nhận workspace, environment Modal và các Secret cần thiết. Dùng bước kiểm tra cơ sở dữ liệu chỉ đọc trong [hướng dẫn triển khai](DEPLOYMENT.vi.md) để kiểm tra phiên bản migration và tác vụ chưa được xử lý dứt điểm trước khi triển khai.
- `GET /v1/health` công khai kiểm tra CPU còn hoạt động, không xác nhận GPU sẵn sàng; `GET /v1/models` cho biết model được cấu hình. Thông tin xác thực owner riêng dùng cho `GET /v1/ops/metrics`. Token client chỉ đọc trạng thái và WAV của tác vụ thuộc client đó. Xem [API](API.vi.md).
- Sau khi đổi cấu hình, có thể thực hiện phép thử tổng hợp có xác thực, giới hạn phạm vi và được chấp thuận chi phí để kiểm tra tác vụ hoàn thành và tính toàn vẹn WAV. Lưu riêng khóa ban đầu, trạng thái và mã băm. Kiểm thử CPU không xác nhận giọng nói trên GPU.

## Khôi phục tác vụ an toàn

Bộ lập lịch CPU có thể kích hoạt lại tác vụ đang chờ mà không gửi lại công việc GPU. Nếu tác vụ đang chạy quá hạn heartbeat, GET có thể báo `indeterminate` (chưa rõ kết quả) mà không sửa cơ sở dữ liệu; kết quả đến muộn vẫn có thể được ghi nhận. Trạng thái `indeterminate` đã lưu trong cơ sở dữ liệu giữ vị trí xử lý của model. Cả hai trường hợp đều không chứng minh worker đã dừng.

Dùng lệnh kiểm tra chỉ đọc `python scripts/reconcile_job.py JOB_ID CLIENT_ID` tại mục 6 của hướng dẫn triển khai. Chỉ sau khi xác nhận độc lập worker đã dừng, người vận hành mới được dùng tùy chọn `--confirm-stopped` theo hướng dẫn để đánh dấu tác vụ thất bại và giải phóng vị trí xử lý. Không tự gửi lại tác vụ đang chạy hoặc chưa rõ kết quả, cũng không dùng khóa mới để bỏ qua chúng. Giải phóng slot có thể khiến bộ lập lịch định kỳ tự động chạy tác vụ đang queued và phát sinh phí GPU dù không gửi POST mới. Trước khi đóng tác vụ, cần kiểm tra các tác vụ đang chờ, bằng chứng worker đã dừng và chấp thuận của người vận hành cho hệ quả này.

## Bảo trì dữ liệu và kiểm soát chi phí

Tác vụ hoàn thành, tác vụ thất bại đã được người vận hành xác nhận và bản ghi kiểm toán liên quan được xóa sau thời gian lưu giữ đã cấu hình (mặc định bảy ngày). Tác vụ đang chờ, đang chạy và chưa rõ kết quả được giữ lại. Bản sao lưu và thời gian lưu của nhà cung cấp có phạm vi riêng.

Trước khi dừng ứng dụng, thay Secret hoặc quay về phiên bản trước, kiểm tra tác vụ tồn đọng và điều kiện khôi phục. Làm theo mục 11 của [hướng dẫn triển khai](DEPLOYMENT.vi.md). Quay về phiên bản trước không khôi phục dữ liệu hay đảo ngược migration; thay khóa Fernet cần mã hóa lại dữ liệu và xác minh kết quả. Dừng ứng dụng Modal khi không còn cần dịch vụ để dừng API và các hàm CPU định kỳ. Cơ sở dữ liệu và Volume có chi phí riêng; sổ theo dõi ngân sách GPU chỉ là ước tính, không phải hóa đơn hay giới hạn chi tiêu cứng.

Xem [bảo mật](SECURITY.vi.md) và [xử lý sự cố](TROUBLESHOOTING.vi.md).
