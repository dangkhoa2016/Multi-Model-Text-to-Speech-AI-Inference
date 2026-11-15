# Tổng quan thiết kế kỹ thuật

> 🌐 Language / Ngôn ngữ: [English](DEVELOPMENT_HISTORY.md) | **Tiếng Việt**

| Lựa chọn thiết kế | Lý do và đánh đổi |
| --- | --- |
| Gateway CPU và GPU worker độc lập | Xác thực và khám phá model không cần GPU; khởi động nguội ảnh hưởng độ trễ. |
| Tác vụ mã hóa trong PostgreSQL | Giữ quyền sở hữu và idempotency qua khởi động lại; cần chính sách lưu giữ và sao lưu. |
| Quota chia sẻ qua Redis | Phối hợp giới hạn client giữa các replica; yêu cầu xác thực phụ thuộc Redis. |
| Đối soát rõ ràng | Tránh lặp suy luận tính phí khi chưa rõ trạng thái; có thể cần người vận hành can thiệp. |
| Schema và runtime riêng từng model | Giữ tùy chọn và phụ thuộc riêng; mỗi cấu hình vẫn cần kiểm chứng. |
| Notebook là API client CPU | So sánh âm thanh không cần tải trọng số về máy; vẫn áp dụng chi phí GPU và điều kiện giấy phép. |

Xem [kiến trúc](ARCHITECTURE.vi.md) và [kết quả kiểm chứng](RELEASE_EVIDENCE.vi.md).
