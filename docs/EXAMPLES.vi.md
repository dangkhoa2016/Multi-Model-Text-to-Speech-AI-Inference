# Ví dụ thực hành TTS

[English](EXAMPLES.md) | **Tiếng Việt**

Kết nối gateway theo [hướng dẫn notebook](NOTEBOOK.vi.md). Các đoạn dưới đây là **giá trị cần chỉnh trong cell cấu hình đầu tiên**, không phải cell code mới. Giữ các giá trị mặc định còn lại khi bắt đầu một lần chạy mới. Ví dụ chỉ xem trước yêu cầu, không cho phép inference có tính phí.

## 1. So sánh model với cùng nội dung

```python
DEMO_MODE = "quick"
SELECTED_MODELS = "all"
CONFIRM_PAID_INFERENCE = False
```

Chọn Run All để xem trước một nội dung chung cho mỗi model đang bật. Đây là cách bắt đầu để so sánh giọng bằng cách nghe. Nếu cả ba model được bật, kế hoạch có ba job.

## 2. Đọc một thông báo tùy chỉnh

```python
DEMO_MODE = "single"
SELECTED_MODELS = ["voxcpm2"]
SINGLE_TEXT = "The library will close at six this evening."
SINGLE_MODEL_OPTIONS = {
    "gender": "female",
    "age": "young",
    "emotion": "cheerful",
}
CONFIRM_PAID_INFERENCE = False
```

Notebook kiểm tra request theo schema của model trước khi gửi. Thuộc tính giọng là các gợi ý điều khiển, không bảo đảm đặc tính âm học chính xác.

## 3. So sánh giọng nói đa ngôn ngữ

```python
DEMO_MODE = "multilingual"
SELECTED_MODELS = ["moss-tts-v1.5", "voxcpm2"]
EXPORT_RESULTS = True
CONFIRM_PAID_INFERENCE = False
```

Xem trước sáu nội dung chung trên mỗi model được chọn và đang bật (12 job nếu cả hai được bật). Kết quả xuất được lưu cục bộ và giữ riêng tư; dry run không tạo WAV. Kiểm tra kế hoạch, điều khoản model và chi phí trước khi chủ động bật xác nhận inference có phí. Không dùng các thiết lập này để bắt đầu lại một lần chạy bị gián đoạn.

## Tích hợp vào ứng dụng

Bắt đầu từ [hướng dẫn HTTP trên CPU](../README.vi.md#chạy-thử-trên-cpu-không-cần-gpu) để học cách gửi job, đọc trạng thái và tải WAV mà không cần GPU. Mock tạo âm thanh im lặng. Để tạo giọng thật, dùng gateway HTTPS được cấp quyền và client token, xem schema từng model, gửi với idempotency key và giữ nguyên key cho cùng yêu cầu logic. Dùng GET để đọc trạng thái và tải audio. Xem [tham chiếu API](API.vi.md) để biết trường request, xác thực, xử lý lỗi và thời gian lưu trữ.

Điều khoản model và sự đồng ý của người nói độc lập với giấy phép MIT của mã nguồn; xem [giấy phép model](../MODEL_LICENSES.vi.md).
