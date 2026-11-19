# Hướng dẫn notebook

[English](NOTEBOOK.md) | **Tiếng Việt**

Notebook CPU gọi gateway; chỉ sửa cell cấu hình đầu tiên. Các chế độ discovery/single/quick/multilingual/full/classic có 0/1/3/18/24/9 job khi cả ba model bật. Mock chỉ tạo im lặng.

Khôi phục thuần GET: mapping job đã biết, danh sách stage mới rỗng, xác nhận chi phí False. Tiếp tục có kiểm soát chỉ POST stage được xác minh chưa submit, với run ID/scope gốc, xác nhận phí và export; giữ retry uncertain False. Journal cục bộ không bảo đảm exactly-once.

## Chạy notebook

- **Kaggle:** import notebook từ repository vào phiên CPU riêng tư, bật Internet, tạo hai Secrets kết nối gateway và cấp quyền truy cập.
- **Colab:** tải notebook lên, chọn CPU và nhập URL/token theo lời nhắc nếu thiếu. Không lưu thông tin xác thực trong mã nguồn.
- **Jupyter cục bộ:** tại thư mục gốc repository, kích hoạt môi trường ảo Python 3.11–3.13 rồi chạy:

```bash
python -m pip install -e '.[notebook]' jupyterlab
jupyter lab notebooks/tts_api_demo.ipynb
```

Dùng CPU mock cục bộ hoặc gateway HTTPS được cấp quyền. Đối với mock, chạy `python scripts/local_demo.py` ở terminal riêng sau khi làm theo [hướng dẫn CPU](../README.vi.md#chạy-thử-trên-cpu-không-cần-gpu). WAV mock là im lặng, không phải giọng nói tổng hợp. Với gateway thật, hãy bắt đầu bằng dry run.

Xem [ví dụ thực hành](EXAMPLES.vi.md) để cấu hình một văn bản và so sánh model.

## Configuration / Cấu hình

### Tiếng Việt

Chỉ chỉnh cell cấu hình đầu tiên. Giá trị không hợp lệ sẽ dừng thực thi. Đặt URL gateway và token riêng tư trong biến môi trường hoặc Kaggle Secrets có tên `TEXT_TO_SPEECH_API_BASE_URL` và `TEXT_TO_SPEECH_API_BEARER_TOKEN`. Phiên tương tác sẽ hỏi thông tin còn thiếu; phiên chạy nền cần được cấu hình trước. Không lưu thông tin xác thực vào notebook công khai.

Quick xem trước một văn bản cho mỗi model đang bật. Thiết lập trong cell cấu hình đầu tiên (giá trị Python):

| Biến cấu hình | Kiểu | Mặc định | Ví dụ |
| --- | --- | --- | --- |
| `DEMO_MODE` | `enum` | `quick` | `full` |
| `DISPLAY_LANGUAGE` | `enum` | `en` | `vi` |
| `SELECTED_MODELS` | `string / Python list` | `all` | `["voxcpm2"]` |
| `CONFIRM_PAID_INFERENCE` | `boolean` | `False` | `True` |
| `EXPORT_RESULTS` | `boolean` | `False` | `True` |
| `INSTALL_DEPENDENCIES` | `boolean` | `False` | `True` |
| `PREVIEW_PRIVATE_INPUTS` | `boolean` | `False` | `True` |
| `SINGLE_TEXT` | `string` | `có sẵn` | `Hello!` |
| `SINGLE_MODEL_OPTIONS` | `dict / None` | `None` | `{}` |
| `CLASSIC_TEXTS` | `Python list` | `3 văn bản có sẵn` | `["Hello!", "Xin chào!", "Welcome!"]` |
| `SHOWCASE_OPTIONS` | `dict` | `{}` | `{}` |
| `FULL_SCHEMA_MODEL_ID` | `string` | `""` | `voxcpm2` |
| `MAX_ADMISSION_WAIT_SECONDS` | `integer` | `300` | `0–300` |
| `POLL_TIMEOUT_SECONDS` | `integer` | `1200` | `1800` |
| `POLL_INTERVAL_SECONDS` | `integer` | `5` | `10` |
| `REQUEST_GENERATION` | `integer` | `1` | `1` |
| `SHOWCASE_GENERATION` | `integer` | `1` | `1` |
| `SHOWCASE_RUN_ID` | `string` | `auto` | `auto` |
| `SHOWCASE_RESTORED_SCOPE` | `string` | `""` | `scope riêng tư` |
| `SHOWCASE_RECOVERED_JOB_IDS` | `dict` | `{}` | `{}` |
| `SHOWCASE_CONFIRMED_UNSUBMITTED_STAGES` | `Python list` | `[]` | `["voxcpm2:2"]` |
| `RETRY_UNCERTAIN_ADMISSION` | `boolean` | `False` | `False` |
| `RESUME_EXISTING_JOB_ID` | `string` | `""` | `ID job riêng tư` |
| `RESTORED_REQUEST_ID` | `string` | `""` | `ID request riêng tư` |
| `RESTORED_REQUEST_SCOPE` | `string` | `""` | `scope riêng tư` |

Ví dụ Full: đặt DEMO_MODE="full", SELECTED_MODELS="all", EXPORT_RESULTS=True; giữ CONFIRM_PAID_INFERENCE=False khi xem trước.

Giữ xác nhận chi phí ở False cho lần Run All đầu tiên; kiểm tra kế hoạch rồi chỉ đặt True khi chấp nhận chi phí. Đặt lại False sau khi chạy. Giữ tùy chọn gửi lại tác vụ chưa rõ kết quả ở False, trừ khi chủ động dùng lại khóa gốc sau khi đối soát.

Giữ `PREVIEW_PRIVATE_INPUTS=False` trừ khi chủ động muốn in đầy đủ đầu vào và tham số khi xem trước. Kết quả notebook đã lưu có thể chứa dữ liệu riêng tư. Sau khi xác nhận suy luận, thư viện nghe hiển thị văn bản và tùy chọn; không công bố các output đó. MAX_ADMISSION_WAIT_SECONDS giới hạn thời gian chờ tự động khi gateway từ chối rõ ràng do quota tác vụ; trường hợp chưa rõ kết quả gửi cần đối soát.

Polling timeout là giới hạn chờ của client, không chứng minh GPU đã dừng. Khôi phục tác vụ đã nhận bằng GET; không tạo lượt chạy mới chỉ vì hết thời gian chờ. Việc tắt kernel đột ngột có thể làm mất trạng thái trong RAM; hãy lưu riêng định danh lượt chạy và xác nhận tác vụ.

Kiểm tra cấu hình hiệu lực trước khi gửi tác vụ. Chỉ cell đầu tiên quyết định chế độ và xác nhận chi phí.

#### Kết quả cần thấy

Thiết lập đã chọn áp dụng cho toàn bộ lượt chạy. Không cần biểu mẫu tương tác hay widget.

Các biến môi trường và Secrets thiết lập lượt chạy cũ bị bỏ qua. Chuyển giá trị khôi phục vào cell này trước khi tiếp tục; giữ notebook và output riêng tư.

Tiếp tục có kiểm soát: cung cấp run ID và scope gốc chính xác, mapping job đã biết, danh sách stage có bằng chứng chưa từng submit, xác nhận trả phí và export. Giữ retry uncertain False. Đọc job đã biết trước; không submit stage bị bỏ qua. Giữ thư mục riêng .tts-continuation-journal qua các lần khởi động lại kernel; thiếu journal trên máy khác không chứng minh stage chưa từng submit. Không công khai mapping hoặc journal.

## Khôi phục sau khi gián đoạn

Hết thời gian chờ ở client không có nghĩa job trên server đã thất bại. Với batch job đã biết, điền ánh xạ stage và job ID vào SHOWCASE_RECOVERED_JOB_IDS, giữ SHOWCASE_CONFIRMED_UNSUBMITTED_STAGES rỗng và CONFIRM_PAID_INFERENCE=False. Giữ chế độ và model phù hợp. Với single job đã biết, dùng RESUME_EXISTING_JOB_ID và tắt xác nhận chi phí. Đọc trạng thái thay vì gửi lại.

Tiếp tục có chọn lọc khác với khôi phục: có thể gửi stage mới. Chỉ thực hiện khi có run ID gốc, scope chính xác, ánh xạ job đã biết và chứng cứ độc lập cho các stage chưa từng gửi. Cần bật xuất kết quả và xác nhận chi phí. Giữ journal và bản lưu khôi phục ở chế độ riêng tư. Xem [Vận hành](OPERATIONS.vi.md) trước khi retry trường hợp chưa rõ kết quả tiếp nhận.

Thời hạn polling mặc định là 1.200 giây mỗi job. Giới hạn chờ tiếp nhận 300 giây mặc định chỉ áp dụng khi gateway xác nhận từ chối vì quota job (tối đa hai lần thử lại cùng key), không cho phép retry khi chưa rõ kết quả GPU.
