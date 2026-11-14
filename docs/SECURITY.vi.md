# Bảo mật API Gateway và quyền riêng tư

> 🌐 Language / Ngôn ngữ: [English](SECURITY.md) | **Tiếng Việt**

Đây là mô tả các biện pháp **đã có trong mã nguồn**, không phải giấy chứng nhận an toàn cho deployment Modal. Kiểm thử CPU/SQLite không chứng minh được PostgreSQL/Redis nhiều replica, bảo mật runtime GPU hoặc tính hợp lệ của sự đồng ý clone giọng.

## Xác thực và phân quyền

- Toàn bộ route `/v1/*` được bảo vệ đều xác thực **trước khi đọc JSON/body**. Token Bearer phải ngẫu nhiên, có entropy cao. Gateway so sánh SHA-256 token bằng constant-time; registry chỉ chứa hash và owner token hash riêng, đặt trong Secret `text-to-speech-api-authentication`, **không truyền cho GPU**.
- Mỗi client có ID cố định gắn với job, idempotency và quyền đọc audio; truy cập job của client khác trả 404. Thu hồi bằng việc xóa hash hoặc cấu hình `TEXT_TO_SPEECH_REVOKED_CLIENT_IDS`, sau đó rollout gateway.
- `/v1/ops/metrics` chỉ nhận owner token, trả số đếm trạng thái DB, không có tên client, prompt, audio hay token.
- Rate-limit theo peer ASGI, không tin `X-Forwarded-For` do client tự gửi. Nếu reverse proxy gom nhiều người vào cùng peer IP, các client có thể chia sẻ quota; cần kiểm tra topology hạ tầng.

## Rate-limit phân tán

`RedisGuard` dùng Lua và thời gian của Redis để kiểm soát nguyên tử các cửa sổ cố định, gồm hash-tag tương thích Redis Cluster; production chỉ nhận URL `rediss://`, Redis Secret chỉ có ở gateway. Redis key dùng hash của định danh, không lưu IP/token gốc. Các nhóm biến Secret `TEXT_TO_SPEECH_RATE_*` và `TEXT_TO_SPEECH_AUTHENTICATION_*` trong [`.env.example`](../.env.example) cho phép điều chỉnh quota và lockout; cấu hình không hợp lệ khiến ứng dụng từ chối khởi động.

| Biện pháp | Mặc định |
| --- | ---: |
| Yêu cầu trước auth mỗi peer | 120/phút |
| Yêu cầu trước auth toàn hệ thống | 600/phút |
| Sai token trước khi khóa | 3 lần trong một cửa sổ 5 phút |
| Thời gian khóa tạm | 900 giây |
| Tạo job mỗi client | 12/300 giây |
| Trần job theo ngày mỗi client / toàn hệ thống | 100/ngày / 500/ngày |
| GET trạng thái/audio mỗi client | 120/phút |
| Job chưa hoàn tất mỗi client (PostgreSQL) | 20 |
| Job chưa hoàn tất mỗi model (PostgreSQL) | 20 |
| Một model được chạy/chưa rõ kết quả | 1 job |
| Giới hạn body có xác thực | 8.500.000 byte |

Token hợp lệ sẽ xóa bộ đếm sai/lockout nếu chưa vượt quota pre-auth. Nếu Redis hỏng, gateway trả 503 (fail-closed), không tự bỏ qua rate-limit. CPU mock chỉ có giới hạn trong một tiến trình, không phải bảo vệ phân tán. Mở internet cần WAF và giới hạn ở tầng hạ tầng.

## Mã hóa dữ liệu và giới hạn quyền

- `encrypted_input` và `encrypted_audio` trong PostgreSQL được mã hóa Fernet bằng khóa ổn định, chỉ có ở gateway và CPU dispatcher. Input mã hóa được xóa sau thành công hoặc khi kết quả không chắc chắn. Mất khóa sẽ không giải mã được job/audio; đổi khóa phải mã hóa lại có kiểm soát.
- Metadata/audit trong DB chỉ có mã job, owner, loại sự kiện và thời gian, không chủ động ghi token, nội dung text, audio hoặc exception nhạy cảm.
- Lỗi Pydantic 422 đã loại bỏ `input`/`ctx`, kiểm tra kích thước body trước parse, chỉ chấp nhận WAV PCM, không nhận URL/path tùy ý để tránh SSRF và đường dẫn nguy hiểm.
- WAV đầu ra tối đa 32 MB được mã hóa và lưu trong PostgreSQL BYTEA. CPU sweep chỉ xóa job completed và failed đã được operator xác nhận cùng audit event liên quan sau retention (mặc định 7 ngày); giữ queued, running và indeterminate. Backup và nền tảng ngoài có thời hạn lưu độc lập.
- GPU chỉ nhận payload cần thiết, không có Secret của PostgreSQL, Redis hay Bearer token. SGLang-Omni bind `127.0.0.1`, không công khai cổng nội bộ. Runtime MOSS-TTS-v1.5 và VoxCPM2 dùng dependency lock đã kiểm toán trong repository khi được chọn. Khi chọn Higgs cần OCI image reference bất biến đã kiểm toán và xác nhận quyền sử dụng; mặc định không dùng image `:dev` thay đổi được. Vẫn cần rà soát SBOM, chữ ký, dependency và kiểm thử GPU.

Notebook kiểm tra URL gateway trước khi cập nhật kết nối. Kết nối từ xa yêu cầu HTTPS; HTTP chỉ dùng loopback cho CPU mock. Nếu Bước 1 lỗi hoặc bị gián đoạn, các cell gọi mạng yêu cầu kết nối lại thành công trước khi dùng token. Job ID và thông tin idempotency vẫn được giữ để khôi phục. Không lưu token Bearer trong source hoặc output notebook.

## Phục hồi khi GPU không chắc chắn

CPU sweep mỗi phút chỉ đánh thức `queued`. Khi đã `running`, heartbeat quá hạn được báo `indeterminate` nhưng không tự retry. Nếu RPC GPU thất bại không rõ hậu quả, DB lưu `indeterminate` và **giữ slot GPU**. Chỉ người vận hành sau khi kiểm tra Modal logs, xác nhận GPU đã ngừng mới được đánh dấu đóng job. Không coi heartbeat timeout là bằng chứng GPU đã dừng. Hệ thống không bảo đảm exactly-once khi mạng/worker lỗi.

## Lưu ý và giới hạn khi vận hành thực tế

Dependabot hiện mở PR cập nhật pip và GitHub Actions hằng tuần, không tự merge. Cần review thay đổi dependency và kiểm tra tính tương thích, bảo mật trước khi tích hợp. Nên quét CVE riêng bằng pip-audit; `pip check` không phải công cụ quét lỗ hổng.

Voice cloning mặc định bị khóa trong production; operator phải bật `TEXT_TO_SPEECH_ENABLE_REFERENCE_VOICE_CLONING=1` **và** cấp quyền theo client ID trong `TEXT_TO_SPEECH_REFERENCE_VOICE_CLONING_CLIENT_IDS_JSON` sau khi có quy trình xác minh đồng ý, kiểm duyệt và xóa dữ liệu. Cờ `reference_consent=true` chỉ là tự khai báo. Cần chính sách chống lạm dụng, trần chi phí GPU **thực** (ledger PostgreSQL chỉ ước tính), nghiệm thu trên nhiều replica Modal và GPU, backup/restore, WAF, cảnh báo ngoài Modal, quét CVE và kiểm tra quyền thương mại Higgs. Monitor CPU chỉ báo số liệu tổng hợp trong Modal Logs. PostgreSQL BYTEA chỉ phù hợp ở quy mô nhỏ, cân nhắc R2/S3 có mã hóa/retention.

Chạy CPU tests bằng `python -m pytest -q`; đọc [Vận hành](OPERATIONS.vi.md) trước khi deploy GPU.

`GET /v1/health` và chính xác `GET /v1/models` công khai chỉ trả liveness và metadata model; chi tiết model, job và operations vẫn được bảo vệ. Landing HTML công khai chỉ chứa nội dung tĩnh, escape và CSP hạn chế; không gọi API có xác thực hoặc kiểm tra GPU. Diagnostics theo owner chỉ trả audit timeline đã cho phép, số liệu đo và mã lỗi an toàn. Không đưa log thô, giọng nói hay credentials vào status của job.
