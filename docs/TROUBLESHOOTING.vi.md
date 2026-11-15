# Xử lý sự cố

> 🌐 Language / Ngôn ngữ: [English](TROUBLESHOOTING.md) | **Tiếng Việt**

Bắt đầu từ mã trạng thái HTTP và trạng thái tác vụ, không gửi POST mới. Giữ kín token, văn bản đầu vào và giọng tham chiếu. Xem [API](API.vi.md) về các giới hạn và mục 6, 11 của [hướng dẫn triển khai](DEPLOYMENT.vi.md) về lệnh dành cho người vận hành.

| Triệu chứng | Nguyên nhân có thể | Cách xử lý an toàn |
| --- | --- | --- |
| HTTP 401 | Thiếu hoặc sai Bearer token | Kiểm tra URL gateway và token gốc của mình trong kho bí mật; không in token. |
| HTTP 429 | Giới hạn trước xác thực, khóa tạm nguồn kết nối, giới hạn tác vụ/GET hoặc ngân sách ước tính | Đọc `Retry-After`; giảm tần suất GET hoặc chờ. Chỉ thử lại có giới hạn với khóa cũ khi gateway xác nhận từ chối do giới hạn số tác vụ. Đối soát trước nếu chưa rõ yêu cầu đã được nhận hay chưa. |
| HTTP 403 khi sao chép giọng | Tính năng bị tắt hoặc client chưa được người vận hành cấp quyền | Kiểm tra quyền được cấp và sự đồng ý thực tế của người có giọng nói; không bỏ qua chính sách. |
| HTTP 422 | Dữ liệu đầu vào hoặc tùy chọn model không hợp lệ, gồm thiếu khai báo đồng ý bắt buộc | Sửa yêu cầu theo schema của model; xác minh riêng sự đồng ý thực tế của người có giọng nói. |
| HTTP 409 | Khóa idempotency xung đột với dữ liệu khác, hoặc WAV chưa sẵn sàng | Kiểm tra tác vụ đã có theo định danh ban đầu; tiếp tục GET nếu chưa sẵn sàng. Không đổi khóa để né xung đột. |
| HTTP 404 | Tác vụ không tồn tại, hết hạn hoặc thuộc client khác | Kiểm tra client, mã tác vụ ban đầu và thời gian lưu giữ. Không được truy cập tác vụ của client khác. |
| HTTP 503 | Model bị tắt hoặc dịch vụ phụ thuộc không khả dụng | Kiểm tra danh mục model, cấu hình vận hành, PostgreSQL/Redis và nhật ký runtime; không bỏ qua cơ chế từ chối an toàn. Với Higgs, xác minh image bất biến và quyền sử dụng. |
| Tác vụ giữ trạng thái `queued` | Bộ điều phối, cơ sở dữ liệu không khả dụng hoặc model đang bận | Kiểm tra bộ lập lịch CPU, PostgreSQL và tác vụ tồn đọng. Để bộ lập lịch kích hoạt lại tác vụ đang chờ. |
| `running` quá hạn / `indeterminate` | Thiếu heartbeat hoặc chưa rõ kết quả GPU | Kiểm tra worker và cơ sở dữ liệu; cảnh báo quá hạn từ GET không chứng minh worker đã dừng. Không tự thử lại; làm theo [hướng dẫn vận hành](OPERATIONS.vi.md) trước khi đối soát. |
| Thiếu WAV hoặc WAV không hợp lệ | Tác vụ chưa hoàn thành, hết hạn, quyền truy cập, khóa mã hóa hoặc PCM lỗi | Kiểm tra quyền sở hữu, trạng thái, thời gian lưu giữ, cấu hình mã hóa và nhật ký. Giữ nguyên định danh yêu cầu. |
| Checkpoint hoặc khóa phiên bản dependency không khớp | Dữ liệu lỗi hoặc sai phiên bản | Kiểm tra tính toàn vẹn checkpoint, tệp XZ và SHA-256 gốc. Không sửa mã băm để chấp nhận dữ liệu lỗi. |

Nếu đã biết mã tác vụ, dùng GET thay vì gửi lại yêu cầu. Chính sách tiếp nhận có thể từ chối yêu cầu lặp dù tác vụ gốc vẫn tồn tại; thời gian lưu giữ cũng giới hạn khả năng nhận diện yêu cầu lặp. Xem [bảo mật](SECURITY.vi.md) về ranh giới tin cậy và khôi phục.

Hết thời gian polling trong notebook không thay đổi trạng thái server. Tác vụ indeterminate trước đó vẫn giữ slot của model ngay cả khi container GPU đã dừng; do đó bộ lập lịch khỏe mạnh vẫn có thể để tác vụ mới ở trạng thái queued. Kiểm tra tác vụ gốc, bằng chứng function call và container trước khi đối soát. Worker MOSS chỉ ghi mã HTTP và type/code/param upstream thuộc danh sách cho phép, không ghi raw response, prompt hoặc credentials; giá trị không nhận diện được là unknown. Điều này không xác định nguyên nhân của lỗi HTTP trước đó.
