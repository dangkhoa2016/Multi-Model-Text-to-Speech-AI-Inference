# Quy ước đặt tên dành cho người đóng góp

> 🌐 Language / Ngôn ngữ: [English](NAMING_CONVENTIONS.md) | **Tiếng Việt**

## 1. Nguyên tắc đặt tên

Dùng định danh tiếng Anh có ý nghĩa, dễ tìm kiếm, mô tả rõ tài nguyên, mục đích và phạm vi sử dụng. Ưu tiên sự rõ ràng thay vì viết tắt không cần thiết. Giữ nguyên tên model chính thức và thuật ngữ kỹ thuật đã được chuẩn hóa.

## 2. Biến môi trường

Dùng chữ in hoa và dấu gạch dưới cho biến môi trường. Bảng sau giải thích các nhóm tên được sử dụng trong dự án, không phải danh mục cấu hình đầy đủ.

| Nhóm tên | Ví dụ | Phạm vi |
| --- | --- | --- |
| `TEXT_TO_SPEECH_*` | `TEXT_TO_SPEECH_POSTGRESQL_DATABASE_URL` | Cấu hình dự án, bao gồm gateway, lưu trữ, bảo mật và model |
| `MOSS_TTS_GPU_TYPE` | `MOSS_TTS_GPU_TYPE=L40S` | GPU worker MOSS-TTS |
| `HIGGS_TTS_3_GPU_TYPE` | `HIGGS_TTS_3_GPU_TYPE=L40S` | GPU worker Higgs TTS 3 |
| `VOXCPM2_GPU_TYPE` | `VOXCPM2_GPU_TYPE=L40S` | GPU worker VoxCPM2 |
| Xác thực Hugging Face | `HUGGING_FACE_READ_TOKEN`, `HF_TOKEN` | Truy cập checkpoint chỉ bằng CPU |

Ưu tiên tiền tố `TEXT_TO_SPEECH_` cho các cấu hình mới do dự án quản lý. Ba biến chọn GPU là tên cấu hình riêng của từng model đang được ứng dụng hỗ trợ, vì vậy tài liệu giữ nguyên tên thực tế. Không mặc định rằng việc thêm tiền tố dự án vào một biến hiện có sẽ tạo ra tên thay thế hợp lệ. Giữ nguyên tên biến môi trường của hệ thống bên ngoài khi tích hợp runtime.

Xem [mẫu biến môi trường](../.env.example) và [hướng dẫn triển khai](DEPLOYMENT.vi.md) để biết giá trị cấu hình và cách sử dụng.

## 3. Cấu hình GPU worker

Mỗi model có một biến chọn GPU độc lập trong [modal_app.py](../modal_app.py). Modal sử dụng loại GPU được chọn cho worker tương ứng khi triển khai ứng dụng.

| Model | Biến môi trường | Mặc định |
| --- | --- | --- |
| MOSS-TTS-v1.5 | `MOSS_TTS_GPU_TYPE` | `L40S` |
| Higgs TTS 3 | `HIGGS_TTS_3_GPU_TYPE` | `L40S` |
| VoxCPM2 | `VOXCPM2_GPU_TYPE` | `L40S` |

Các biến này không bắt buộc: nếu không khai báo, worker sử dụng mặc định `L40S`. Chúng cho phép phân bổ tài nguyên độc lập mà không phải sửa mã Python. Chúng không bật model, không chọn GPU cho notebook và không cấp GPU cho CPU gateway. Khi chọn GPU khác, cần kiểm chứng dung lượng bộ nhớ và khả năng tương thích runtime; việc có biến cấu hình không đồng nghĩa với việc mọi loại GPU đều đã được kiểm chứng. Áp dụng thay đổi khi triển khai, không thông qua request suy luận.

## 4. Định danh Python

| Định danh | Quy ước | Ví dụ |
| --- | --- | --- |
| Class | PascalCase; giữ tên model có ý nghĩa | `MossTtsWorker`, `HiggsTts3Worker`, `VoxCPM2Worker` |
| Hàm | snake_case, mô tả hành động | `download_voxcpm2_model` |
| Biến | snake_case, mô tả mục đích | `selected_model_id` |
| Hằng số | UPPER_SNAKE_CASE | `MODAL_APPLICATION_NAME` |
| Hàm hỗ trợ nội bộ | Dấu gạch dưới ở đầu và snake_case | `_tr` |

## 5. Tài nguyên Modal

Dùng tên chữ thường, phân cách bằng dấu gạch nối và có tiền tố `text-to-speech-` cho tài nguyên Modal do dự án quản lý.

| Tài nguyên | Ví dụ |
| --- | --- |
| Ứng dụng | `text-to-speech-ai-inference` |
| Secret | `text-to-speech-job-database` |
| Volume trọng số model | `text-to-speech-higgs-tts-3-model-weights` |
| Ứng dụng chuẩn bị checkpoint | `text-to-speech-checkpoint-preparation` |

Đặt tên tài nguyên theo mục đích và phạm vi quyền truy cập. Phân biệt trọng số checkpoint, tài nguyên tokenizer, nơi lưu job và dữ liệu âm thanh. Tên tài nguyên xác định các đối tượng bên ngoài; đổi tên không chỉ là chỉnh sửa hình thức trong mã nguồn.

## 6. Định danh model và trường API

Giữ nguyên tên checkpoint chính thức và API model ID, phân biệt rõ hai loại định danh.

| Checkpoint chính thức | API model ID |
| --- | --- |
| `OpenMOSS-Team/MOSS-TTS-v1.5` | `moss-tts-v1.5` |
| `bosonai/higgs-tts-3-4b` | `higgs-tts-3` |
| `openbmb/VoxCPM2` | `voxcpm2` |

Giữ nguyên các trường API công khai như `model_config` và tham số suy luận upstream như `top_p`, `cfg_value`, `max_new_tokens`. Không tự tạo tên thay thế cho các định danh này. CPU, GPU, API, HTTPS, JSON, WAV, Redis, SHA-256 và TTS là chữ viết tắt kỹ thuật thông dụng; giải thích khi cần thiết. Xem [tài liệu API](API.vi.md).

## 7. Bảo mật và đặt tên thông tin xác thực

Dùng tên mô tả rõ mục đích cho các Modal Secret tách biệt: `text-to-speech-api-authentication`, `text-to-speech-job-database`, `text-to-speech-rate-limiting` và `text-to-speech-hugging-face-authentication`. Dùng giá trị mẫu trong ví dụ, không dùng thông tin xác thực thật. Các hàm checkpoint chỉ chạy CPU chấp nhận `HUGGING_FACE_READ_TOKEN` hoặc `HF_TOKEN`; biến thứ nhất được ưu tiên nếu cả hai được khai báo. Không cấp Hugging Face token cho gateway hoặc GPU worker. Xem [hướng dẫn bảo mật](SECURITY.vi.md) và [hướng dẫn triển khai](DEPLOYMENT.vi.md).

## 8. Tương thích cấu hình

Coi tên cấu hình công khai, định danh API và tên tài nguyên Modal là cam kết tương thích. Khi cần thay đổi, cập nhật đồng thời mã nguồn, mẫu biến môi trường, tài liệu song ngữ, notebook, tests và CI có liên quan. Đổi tên Modal Volume hoặc Secret không tự động di chuyển dữ liệu hoặc quyền truy cập. Lập kế hoạch và xác minh việc di chuyển dữ liệu, quyền truy cập trước khi loại bỏ tài nguyên hiện có.

## 9. Danh sách kiểm tra dành cho người đóng góp

- Dùng tên có ý nghĩa, nhất quán với nhóm tên tương ứng.
- Xác nhận cấu hình được mô tả thực sự được mã nguồn sử dụng.
- Giữ nguyên định danh công khai và tên upstream chính thức, trừ khi chủ động thay đổi cam kết tương thích.
- Giữ tài liệu và danh mục thông báo tiếng Anh, tiếng Việt nhất quán.
- Kiểm tra thay đổi cấu hình và cập nhật các bài kiểm thử, checksum liên quan.
- Không đưa thông tin xác thực thật hoặc dữ liệu vận hành riêng tư vào ví dụ.
