# Hợp đồng HTTP API TTS

> 🌐 Language / Ngôn ngữ: [English](API.md) | **Tiếng Việt**


Dùng HTTPS cho mọi endpoint. Ngoại trừ `GET /v1/health` và `GET /v1/models` công khai, mọi route API `/v1/*` cần `Authorization: Bearer <CLIENT_TOKEN>`. Không để token trong URL, notebook công khai hoặc log. Response được bảo vệ và catalog có `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`. Token operator độc lập với token client.

## Landing page song ngữ công khai

- `GET /` hiển thị HTML tiếng Anh, `GET /?lang=vi` hiển thị tiếng Việt. Giá trị ngôn ngữ không hỗ trợ sẽ trở về tiếng Anh.
- Trang hoàn toàn tĩnh, không chứa secrets, dữ liệu client, tài nguyên ngoài hoặc thông báo sai rằng GPU đã sẵn sàng; render không khởi chạy GPU.
- Landing page liên kết đến health và catalog GET công khai. Chi tiết từng model và toàn bộ job API vẫn yêu cầu Bearer token.

## Khám phá model

- `GET /v1/health`: chỉ kiểm tra gateway, không khởi động GPU.
- `GET /v1/models`: danh sách công khai model, checkpoint, giấy phép, capabilities và JSON Schema riêng `model_config_schema`.
- `GET /v1/models/{model_id}`: cần Bearer token, kiểu dữ liệu/enum/giới hạn/default của model.

Model ID: `moss-tts-v1.5`, `higgs-tts-3`, `voxcpm2`. Khóa `model_config` không hỗ trợ bị từ chối HTTP 422 trước khi gọi GPU. Thuộc tính giọng của Vox là mô tả bằng ngôn ngữ tự nhiên, không phải lựa chọn định danh người nói chính xác. Xem [phạm vi kiểm chứng](RELEASE_EVIDENCE.vi.md) để biết cấu hình GPU đã được kiểm tra và các giới hạn áp dụng. Giấy phép riêng của Higgs vẫn áp dụng.

## Gửi job bền vững

`POST /v1/audio/jobs` với header `Idempotency-Key` **được khuyến nghị mạnh** (8–128 ký tự ASCII hợp lệ). Giữ nguyên key cho cùng một yêu cầu khi mạng bị timeout. Gửi lại cùng client/key/payload trả HTTP 202 cùng `job_id` và `reused=true`; cùng key với payload khác trả HTTP 409. Namespace key thuộc từng client. POST gửi lại vẫn phải vượt qua chính sách triển khai và kiểm tra request hiện hành trước khi tra cứu idempotency. Ví dụ, model bị tắt hoặc quyền clone giọng tham chiếu bị thu hồi có thể khiến lần gửi lại bị từ chối dù job đã tồn tại. Ưu tiên GET có xác thực bằng job ID đã biết; nếu chưa có ID và chính sách hiện hành chặn gửi lại, hãy nhờ operator đối soát lần gửi ban đầu. Khi job completed hoặc failed đã được xác nhận bị xóa theo retention, key cũng hết hiệu lực; không bảo đảm dedup mãi mãi.

```http
POST /v1/audio/jobs HTTP/1.1
Authorization: Bearer YOUR_PRIVATE_CLIENT_TOKEN
Idempotency-Key: speech-2026-001
Content-Type: application/json
```

```json
{
  "model": "voxcpm2", "input": "Xin chào, chào mừng các bạn!",
  "model_config": {
    "voice_description": "Giọng phát thanh ấm áp và truyền cảm giác an tâm",
    "gender": "female", "age": "adult", "emotion": "cheerful",
    "pace": "slow", "cfg_value": 2.0, "inference_timesteps": 10
  }
}
```

Phản hồi minh họa:

```json
{"job_id":"<32-hex-id>","model":"voxcpm2","status":"queued","reused":false,"status_url":"/v1/audio/jobs/<32-hex-id>"}
```

Ví dụ trước chọn **VoxCPM2**. Muốn gọi **MOSS-TTS-v1.5**,
giữ nguyên authenticated POST nhưng dùng idempotency key mới và payload:

```json
{"model":"moss-tts-v1.5","input":"Xin chào, đây là bản thử MOSS.","model_config":{"voice":"default"}}
```

Với **Higgs TTS 3** đã được chọn và deploy với OCI digest bất biến
đã kiểm toán, dùng cùng endpoint:

```json
{"model":"higgs-tts-3","input":"Xin chào, đây là bản thử Higgs.","model_config":{"max_new_tokens":256,"seed":12345}}
```

Đây là ví dụ, không phải mặc định bị áp đặt cho inference.
Tham số khởi động SGLang như
`TEXT_TO_SPEECH_SGLANG_OMNI_STARTUP_ARGS` do **operator đặt lúc deploy**,
không phải trường `model_config` của API request. Xem JSON Schema thực tế
tại `GET /v1/models/{model_id}` trước khi đổi tham số.

Phải lưu thành công trạng thái `queued` trong PostgreSQL trước khi đánh thức CPU runner. Rate-limit Redis cho việc nhận job mặc định 12 lần/5 phút/client, thêm trần 100 job/ngày/client và 500 job/ngày toàn hệ thống; DB giới hạn số job chưa hoàn tất. Retry idempotent thường không tiêu hao lại quota job; khi nhiều request cùng lúc tranh một key có thể tốn quota nhưng không tạo duplicate GPU.

## Trạng thái và tải audio

- `GET /v1/audio/jobs/{job_id}`: trạng thái thuộc client — `queued`, `running`, `completed`, `failed`, `indeterminate`, không lộ prompt/audio tham chiếu.
- `GET /v1/audio/jobs/{job_id}/audio`: WAV có xác thực khi `completed`; HTTP 409 nếu chưa sẵn sàng, 404 nếu không có quyền hoặc dữ liệu hết hạn.
- `GET /v1/ops/metrics`: **chỉ owner token**, tổng hợp trạng thái từ database; không có token, dữ liệu giọng, IP, tên client hoặc prompt. Token client khác nhận 404.

Kết quả thành công trả metadata WAV (`sample_rate`, `channels`, `duration_seconds`, `audio_bytes`), `inference_ms` và `audio_url`. `indeterminate` nghĩa là không xác định được kết quả GPU; **không tự gửi lại job với idempotency key mới**. Đọc [Vận hành](OPERATIONS.vi.md).

## Clone giọng

`reference_audio_base64` nhận Base64 thô của **PCM WAV** (không có `data:`), tối đa 6 MB/30 giây, mono/stereo, 8–96 kHz. Cần `reference_consent: true`, nhưng đây chỉ là xác nhận do client khai báo, không phải bằng chứng pháp lý/xác minh người nói. Với Vox `cloning_mode: continuation`, cần thêm `reference_text`.

```json
{
  "model": "voxcpm2",
  "input": "Cảm ơn bạn đã lắng nghe.",
  "reference_audio_base64": "<authorized raw Base64 PCM WAV>",
  "reference_text": "Nội dung được đọc trong tệp tham chiếu.",
  "reference_consent": true,
  "model_config": {"cloning_mode": "continuation"}
}
```

**Cloning production:** Chỉ khai báo `reference_consent: true` không đủ xác minh quyền sử dụng giọng. Gateway CPU từ chối request có `reference_audio_base64` bằng **HTTP 403 trước khi enqueue**, trừ khi operator bật `TEXT_TO_SPEECH_ENABLE_REFERENCE_VOICE_CLONING=1` **và** đưa client ID vào `TEXT_TO_SPEECH_REFERENCE_VOICE_CLONING_CLIENT_IDS_JSON` **trên máy chạy `modal deploy`**, rồi redeploy. Cờ không chứa bí mật được truyền vào CPU image; thao tác này không xác minh consent. Xem [Triển khai](DEPLOYMENT.vi.md). Lỗi từ chối trước khi nhận job chỉ cho biết kết quả của lần gửi đó. Nếu POST trước bị timeout hoặc mất phản hồi, hãy gửi lại trên gateway ban đầu với cùng client, key và payload trong thời gian gateway còn lưu job. Nếu đã có job ID, dùng ID để xem trạng thái. Xem [hướng dẫn notebook](../notebooks/tts_api_demo.ipynb).

## Tham số theo model

| Model | Tham số |
| --- | --- |
| MOSS-TTS-v1.5 | `language`, `instructions`, `voice`, `duration_tokens`, `max_new_tokens`, `text_temperature`, `audio_temperature`, `text_top_p`, `audio_top_p`, `text_top_k`, `audio_top_k`, `audio_repetition_penalty`, `seed` |
| Higgs TTS 3 | `voice`, `emotion`, `style`, `speed`, `pitch`, `expressiveness`, `temperature`, `top_p`, `top_k`, `max_new_tokens`, `seed` |
| VoxCPM2 | `voice_description`, `gender`, `age`, `emotion`, `tone`, `pace`, `cloning_mode`, `cfg_value`, `inference_timesteps`, `min_len`, `max_len`, `normalize`, `denoise` (chỉ `false`), `retry_badcase`, `retry_badcase_max_times`, `retry_badcase_ratio_threshold` |

Tham số MOSS `language` chấp nhận tên đầy đủ hoặc mã ngôn ngữ được hỗ trợ, không phân biệt hoa thường (ví dụ `en`, `vi`, `zh`, `yue`, `ja`), hoặc `Auto` được chỉ định rõ. Giá trị không hỗ trợ trả HTTP 422 trước khi enqueue. Worker gửi tên chuẩn cho runtime; giá trị request ban đầu vẫn thuộc fingerprint idempotency. Giữ nguyên payload khi khôi phục. Chấp nhận ngôn ngữ không bảo đảm chất lượng audio.

Catalog trả thêm `enabled` cho từng model. Trong deployment Modal, enabled phản ánh lựa chọn của operator, không phải GPU readiness. MOSS-TTS-v1.5 và VoxCPM2 dùng runtime lock đã kiểm toán trong repository; khi chọn Higgs cần SGLang image reference bất biến đã kiểm toán và xác nhận quyền sử dụng. Cấu hình deployment bắt buộc không hợp lệ sẽ bị từ chối khi validation. Request cho model không được chọn trả HTTP 503 trước khi gọi GPU; worker được chọn kiểm tra integrity checkpoint lúc khởi động. `GET /v1/models/{id}` là nguồn chuẩn cho schema/enum/giới hạn. API không chấp nhận kwargs loader tùy ý hoặc đường dẫn file nội bộ. Cần kiểm tra giấy phép Higgs trước khi cung cấp inference dạng hosted API.

## Bảo mật và mã lỗi

- `401`: không có/sai token. `429`: vượt mức yêu cầu trước auth, 3 lần sai token trong cửa sổ 5 phút dẫn đến khóa tạm 15 phút, quota job, ngân sách GPU ước tính/ngày hoặc polling; có `Retry-After`. Token hợp lệ vẫn hoạt động trong thời gian lockout nếu chưa vượt pre-auth limit.
- `413`: body vượt giới hạn 8,5 MB; `422`: input/model option/WAV không hợp lệ, lỗi validation đã loại bỏ nội dung nhạy cảm; `409`: idempotency key xung đột hoặc audio chưa sẵn sàng.
- `404`: job không tồn tại hoặc không thuộc client; `503`: Redis/database/backend không sẵn sàng, từ chối an toàn.
- Pre-auth: 120 request/phút/peer, 600/phút toàn gateway replica, sử dụng Redis nguyên tử. Job mới: 12/5 phút/client, 100/ngày/client, 500/ngày toàn hệ thống; GET status/audio 120/phút/client. PostgreSQL: 20 job chưa xong/client, 20/model; một `running` hoặc `indeterminate` giữ slot của từng model.

Những giới hạn này không thay WAF và budget Modal. WAV đầu ra được mã hóa bằng Fernet và lưu trong PostgreSQL. Job completed và failed đã được operator xác nhận cùng audit event liên quan được xóa trong một transaction sau retention (mặc định 7 ngày); giữ queued, running và indeterminate. Xem [Kiến trúc](ARCHITECTURE.vi.md), [Bảo mật](SECURITY.vi.md).

## Timing, usage và diagnostics có cấu trúc

Endpoint có xác thực `GET /v1/audio/jobs/{job_id}` chỉ trả dữ liệu cho
client sở hữu job. Trường `inference_ms` và metadata WAV cũ được giữ nguyên,
bổ sung `timing`, `usage` và `diagnostics`. Job đang chờ hoặc không thành
công sẽ có `null` ở các số liệu chưa đo.

Ví dụ JSON cho job đã hoàn thành (số liệu minh họa, **không phải benchmark GPU**):

```json
{
  "job_id": "0123456789abcdef0123456789abcdef",
  "model": "voxcpm2",
  "status": "completed",
  "inference_ms": 2100,
  "audio": {
    "sample_rate": 16000, "channels": 1,
    "duration_seconds": 3.0, "audio_bytes": 96044
  },
  "audio_url": "/v1/audio/jobs/0123456789abcdef0123456789abcdef/audio",
  "timing": {
    "queue_wait_ms": 120,
    "worker_wall_ms": 2400,
    "inference_ms": 2100,
    "audio_validation_ms": 3,
    "model_load_ms": null,
    "total_ms": 2590
  },
  "usage": {
    "input_characters": 46,
    "input_tokens": null,
    "output_tokens": null,
    "audio_duration_seconds": 3.0,
    "realtime_factor": 0.7
  },
  "audio_quality": {
    "rms_dbfs": -20.0,
    "peak_dbfs": -3.0,
    "clipped_samples": 0,
    "total_samples": 48000,
    "clipped_fraction": 0.0,
    "sample_width_bits": 16,
    "warnings": []
  },
  "diagnostics": {
    "request_id": "0123456789abcdef0123456789abcdef",
    "error_code": null,
    "warnings": [],
    "events": [
      {"event": "job_accepted", "at": "2000-01-01T09:00:00+00:00"},
      {"event": "job_claimed", "at": "2000-01-01T09:00:00+00:00"},
      {"event": "job_completed", "at": "2000-01-01T09:00:02+00:00"}
    ]
  }
}
```

- `timing.queue_wait_ms`: từ lúc database nhận job tới lúc CPU runner claim.
- `timing.worker_wall_ms`: thời gian CPU coordinator đợi GPU RPC;
  có thể bao gồm cold start, scheduler và network overhead.
- `timing.inference_ms`: thời gian xử lý trong GPU worker sau khởi động, bao gồm chuẩn bị reference, dựng payload, gọi tổng hợp, mã hóa WAV (VoxCPM2), kiểm tra kích thước và metadata. **Không phải** thời gian model generate thuần túy hoặc thời gian đầu-cuối. Giữ nguyên ý nghĩa của `inference_ms` cấp cao.
- `timing.audio_validation_ms`: lần đầu kiểm tra PCM WAV trên CPU,
  không tính mã hóa và lưu database sau đó.
- `timing.total_ms`: từ lúc nhận job tới timestamp hoàn tất trong database;
  không tính thời gian client tải WAV.
- `timing.model_load_ms`: `null` do backend chưa đo riêng.
- `usage.input_characters`: số ký tự Unicode của nội dung đã được nhận,
  **không phải** token. Job cũ trước migration có thể là `null`.
- `usage.input_tokens`, `usage.output_tokens`: `null` nếu backend không
  cung cấp số liệu tokenizer/codec thực, không tự ước lượng từ ký tự.
- `usage.audio_duration_seconds`: thời lượng WAV đã được xác thực;
  `usage.realtime_factor` = `timing.inference_ms / (audio_duration_seconds * 1000)`, làm tròn đến bốn chữ số thập phân khi có số đo. Tỷ lệ dùng khoảng thời gian suy luận đã đo, không dùng `worker_wall_ms` hay `total_ms`; không phải benchmark thuần model.
- `diagnostics.request_id`: dùng job ID làm mã đối chiếu;
  `diagnostics.events` trả tối đa 20 sự kiện vòng đời có timestamp
  chỉ của owner. `error_code` và `warnings` đã được giới hạn;
  **không** trả raw Modal logs, traceback, prompt, audio hoặc API tokens.
- `audio_quality` được đo từ toàn bộ mẫu PCM của WAV khi job hoàn thành, không lấy từ lời mô tả của model: `rms_dbfs`, `peak_dbfs`, `clipped_samples`, `total_samples`, `clipped_fraction`, `sample_width_bits`, `warnings`. Đếm các mẫu nằm trong **một bước lượng tử** sát đỉnh dương hoặc âm; cảnh báo `clipped_samples_present` cũng xuất hiện trong `diagnostics.warnings`, nhưng **không từ chối, không điều chỉnh âm lượng hay waveform**. Giá trị dBFS của tín hiệu im lặng là `null`, không tạo số đo giả. Kết quả có thể chỉ ra đỉnh gần clipping, **không khẳng định bằng tai có méo tiếng**.
- `audio_quality: null` với job chưa xong, thất bại, không xác định hoặc WAV của job cũ đã lưu trước thay đổi này. Không cần migration PostgreSQL vì chỉ bổ sung trường trong JSON metadata đã lưu. WAV tải qua endpoint audio giữ nguyên từng byte.
- CPU mock chỉ trả WAV im lặng, không được nhầm với GPU inference thực.

Alembic `0004` thêm cột nullable; `0005` chuẩn hóa nullability của fingerprint ở schema cũ và tạo index audit. Cần sao lưu và chạy migration trước khi triển khai CPU gateway mới; xem [Triển khai](DEPLOYMENT.vi.md) về khả năng tương thích với dữ liệu và runner cũ.
