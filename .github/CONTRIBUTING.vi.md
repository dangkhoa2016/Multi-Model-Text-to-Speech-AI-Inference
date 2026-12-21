# Hướng dẫn đóng góp

> 🌐 Language / Ngôn ngữ: [English](CONTRIBUTING.md) | **Tiếng Việt**

Tất cả thành viên cần tuân thủ [Quy tắc ứng xử](CODE_OF_CONDUCT.vi.md) ([English](CODE_OF_CONDUCT.md)). Báo cáo vấn đề ứng xử qua kênh liên lạc riêng được hướng dẫn trong tài liệu; báo cáo lỗ hổng phần mềm theo [Chính sách bảo mật](SECURITY.vi.md).

Đọc README EN/VI, tài liệu API và bảo mật. Chạy Ruff và bộ kiểm thử CPU trước khi mở pull request. Giữ nguyên xác thực, quyền sở hữu job, tùy chọn và giấy phép riêng của từng model. Cập nhật tài liệu song ngữ; không commit thông tin bí mật hoặc audio riêng tư. Khi sửa mã nguồn, chạy `python scripts/verify_source_checksums.py --write` và `python scripts/verify_source_checksums.py --check`. Metadata dependency (`pyproject.toml`) và file workflow CI được cố ý loại khỏi manifest checksum, nên PR nâng cấp không cần commit refresh checksum. Rà soát tương thích runtime và giấy phép trước khi nâng cấp dependency.

## Bản địa hóa notebook

Trong [notebook demo](../notebooks/tts_api_demo.ipynb), lưu danh mục thông báo tiếng Anh và tiếng Việt riêng biệt trong `_TTS_EN_MESSAGES` và `_TTS_VI_MESSAGES`. Hai danh mục phải có cùng bộ khóa ngữ nghĩa, ví dụ `connection.bearer_token_prompt` và `batch.example_label`. Dùng khóa có dấu chấm, mô tả rõ ý nghĩa thay vì chỉ số. Giữ tương ứng tham số định dạng và kiểu giá trị giữa hai ngôn ngữ. Dùng `_tr("batch.example_label", 7)` cho thông báo giao diện; tách văn bản đầu vào tổng hợp giọng nói khỏi bản địa hóa giao diện. Giữ phần hướng dẫn từng ngôn ngữ trong các cell riêng, dùng chung mã thực thi. Chạy notebook validator và regression tests khi chỉnh sửa danh mục.
