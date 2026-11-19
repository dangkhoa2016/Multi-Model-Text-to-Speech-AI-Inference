# Multi-Model Text-to-Speech AI Inference

🌐 Language / Ngôn ngữ: [English](README.md) | **Tiếng Việt**

[![CI provider: CircleCI](https://img.shields.io/badge/CI-CircleCI-343434?logo=circleci)](https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/commits/main/)

[![Giấy phép mã nguồn: MIT](https://img.shields.io/badge/Source%20License-MIT-green.svg)](LICENSE) [![Phiên bản](https://img.shields.io/badge/version-1.0.0-blue.svg)](pyproject.toml) [![Python](https://img.shields.io/badge/Python-3.11--3.13-blue.svg)](pyproject.toml)
[![Release](https://img.shields.io/badge/GitHub-release%20v1.0.0-blue)](https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/releases/tag/v1.0.0) [![FastAPI](https://img.shields.io/badge/API-FastAPI-009688)](docs/API.vi.md) [![Modal](https://img.shields.io/badge/Deploy-Modal-111827)](docs/DEPLOYMENT.vi.md)

**API tổng hợp giọng nói đa mô hình tự triển khai trên Modal.** Một API thống nhất giúp bạn tạo giọng nói, so sánh các model và tích hợp vào ứng dụng. GPU worker độc lập, job bất đồng bộ và cơ chế bảo mật hỗ trợ tái lập các thử nghiệm trong workspace của bạn. Dự án cung cấp mã nguồn và hướng dẫn triển khai, không phải dịch vụ TTS được cung cấp sẵn.

[Chạy thử CPU](#chạy-thử-trên-cpu-không-cần-gpu) · [Mở notebook](notebooks/tts_api_demo.ipynb) · [Triển khai trên Modal](#triển-khai-trên-modal-của-bạn) · [Tạo giọng nói đầu tiên](#tạo-giọng-nói-đầu-tiên-sau-khi-triển-khai) · [Chạy trên Kaggle](#chạy-trên-kaggle) · [Tải notebook v1.0.0](https://raw.githubusercontent.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/v1.0.0/notebooks/tts_api_demo.ipynb)

Dùng README và notebook tương ứng với mã nguồn bạn đang chạy. Xem [phạm vi kiểm chứng](docs/RELEASE_EVIDENCE.vi.md) để lựa chọn cấu hình triển khai và đối chiếu kết quả CI.

## Vì sao nên sử dụng dự án này?

- Tích hợp ba mô hình TTS thông qua một HTTP API thống nhất.
- So sánh cùng nội dung giữa các model được kích hoạt mà vẫn giữ tùy chọn giọng riêng của từng model.
- Phân bổ GPU độc lập, tự động giảm số lượng worker về 0 khi không có tác vụ và kiểm soát việc gửi job có phí.
- Xử lý suy luận bất đồng bộ an toàn nhờ cơ chế lưu trữ tác vụ bền vững có mã hóa và khả năng khôi phục chủ động.
- Khám phá giọng nói đa ngôn ngữ, nghe WAV và xem các chỉ số API đo được trong notebook.

| Model / checkpoint đầy đủ | Tính năng tùy chỉnh | Tài nguyên |
| --- | --- | --- |
| [OpenMOSS-Team/MOSS-TTS-v1.5](https://huggingface.co/OpenMOSS-Team/MOSS-TTS-v1.5) | Ngôn ngữ, giọng tùy chỉnh/tham chiếu, phát âm, thời lượng, sampling | GPU + Volume riêng |
| [bosonai/higgs-tts-3-4b](https://huggingface.co/bosonai/higgs-tts-3-4b) | Cảm xúc, thì thầm/hát/hét, cao độ, tốc độ, giọng tham chiếu, sampling | GPU + Volume riêng; **giấy phép mô hình có hạn chế sử dụng** |
| [openbmb/VoxCPM2](https://huggingface.co/openbmb/VoxCPM2) | Thiết kế giọng bằng mô tả tuổi, giới tính, sắc thái và tốc độ đọc; clone giọng; sampling | GPU + Volume riêng |

Đây là **các tùy chọn API hỗ trợ**. Mẫu âm thanh và số liệu vận hành minh họa chức năng hệ thống; người dùng tự đánh giá chất lượng giọng nói và mức độ phù hợp của từng model theo nhu cầu. Kết quả phụ thuộc checkpoint và cấu hình đã chọn. `sampling` là nhóm tham số lấy mẫu/giải mã được schema từng model quy định; `Volume` là vùng lưu trữ checkpoint tồn tại giữa các lần chạy.

Mã nguồn dự án theo MIT, nhưng **trọng số và runtime upstream có giấy phép riêng**. Việc cung cấp Higgs TTS 3 theo hosted API có thể yêu cầu quyền thương mại riêng. Xem [Giấy phép model](MODEL_LICENSES.vi.md).

> CPU mock chỉ tạo **0,5 giây WAV im lặng**. Xem [kết quả kiểm chứng và cấu hình triển khai đã xác nhận](docs/RELEASE_EVIDENCE.vi.md) trước khi chọn model để triển khai.

## Nghe mẫu âm thanh

| Bộ mẫu | Nội dung | Tải xuống |
| --- | --- | --- |
| Quick | 3 WAV, cùng văn bản tiếng Việt | [ZIP](https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/releases/download/v1.0.0/tts-benchmark-quick.zip) |
| Multilingual | 18 WAV, nhiều ngôn ngữ | [ZIP](https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/releases/download/v1.0.0/tts-benchmark-multilingual.zip) |

[SHA-256](https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/releases/download/v1.0.0/tts-benchmark-SHA256SUMS.txt) · [Trang release](https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/releases/tag/v1.0.0). Giải nén để nghe WAV và xem hướng dẫn. Đây là mẫu chức năng lịch sử, không phải xếp hạng chất lượng hay chứng nhận GPU cho commit hiện tại.

## Chọn cách bắt đầu

| Mục tiêu | Cách thực hiện |
| --- | --- |
| Nghe thử | Tải WAV; không cần deploy |
| Học API không dùng GPU | Chạy CPU mock bên dưới; WAV là im lặng |
| Tạo giọng nói thật | Dùng gateway được cấp quyền hoặc tự deploy Modal; có thể phát sinh phí GPU |

## Chạy thử trên CPU, không cần GPU

Python 3.11–3.13, không cần tài khoản cloud. Các lệnh bên dưới dùng **Bash** (Linux/macOS hoặc Windows WSL), không phải cú pháp PowerShell. Trên Windows PowerShell, lệnh kích hoạt môi trường ảo là `.venv\Scripts\Activate.ps1`; hãy chạy các ví dụ biến shell `JOB_RESPONSE` và `curl` bằng Bash (hoặc chuyển sang cú pháp PowerShell). Xem [Triển khai](docs/DEPLOYMENT.vi.md).

```bash
git clone --branch v1.0.0 https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference.git
cd Multi-Model-Text-to-Speech-AI-Inference
python -m venv .venv
source .venv/bin/activate
python -m pip install -e . 'uvicorn>=0.30,<1'
python scripts/local_demo.py
```

Mở terminal Bash thứ hai tại thư mục gốc repository và kích hoạt lại môi trường ảo trước khi gọi mock server:

```bash
source .venv/bin/activate
JOB_RESPONSE="$(curl -fsS -X POST http://127.0.0.1:8765/v1/audio/jobs \
  -H 'Authorization: Bearer local-demo-key-of-32-plus-characters' \
  -H 'Idempotency-Key: example-tts-vi-0001' \
  -H 'Content-Type: application/json' \
  -d '{"model":"voxcpm2","input":"Xin chào!","model_config":{"gender":"female","age":"young","emotion":"cheerful"}}' )"
```

### Kiểm tra trạng thái và tải WAV

POST trả HTTP 202 với JSON ví dụ `{"job_id":"<32-hex-id>","model":"voxcpm2","status":"queued","reused":false}`. Biến shell `JOB_RESPONSE` chứa JSON trả về; trích xuất `job_id` tự động trong **cùng terminal** (biến shell không được chia sẻ giữa các terminal):

```bash
printf 'Response: %s\n' "$JOB_RESPONSE"
JOB_ID="$(python -c 'import json,sys;print(json.loads(sys.argv[1])["job_id"])' "$JOB_RESPONSE")"
curl -fsS -H 'Authorization: Bearer local-demo-key-of-32-plus-characters' "http://127.0.0.1:8765/v1/audio/jobs/$JOB_ID"
curl -fsS -H 'Authorization: Bearer local-demo-key-of-32-plus-characters' "http://127.0.0.1:8765/v1/audio/jobs/$JOB_ID/audio" -o cpu-mock-result.wav
```

**Mô phỏng và môi trường thực tế:** POST trả `queued`, GET có thể trả ngay `completed` với WAV im lặng. Mock chỉ tái dùng cùng client/key/payload trong RAM, mất khi khởi động lại; payload khác trả HTTP 409. Production dùng PostgreSQL bền vững, Redis phân tán và các GPU worker.

**Notebook:** Mở [demo API EN/VI](notebooks/tts_api_demo.ipynb) bằng VS Code có tiện ích Jupyter hoặc JupyterLab. Trong `.venv`, chạy `python -m pip install -e '.[dev,notebook]'` khi dùng CPU mock, hoặc `python -m pip install -e '.[notebook]'` khi đã có gateway HTTPS. Chọn Python trong `.venv` làm kernel. Nếu dùng JupyterLab lần đầu, cài thêm `python -m pip install jupyterlab` rồi chạy `jupyter lab notebooks/tts_api_demo.ipynb`. Với mock, dùng URL `http://127.0.0.1:8765` và token ở ví dụ trên.

## Chạy notebook với gateway có sẵn

Bạn đã có gateway HTTPS và Bearer token? Tải [notebook v1.0.0](https://raw.githubusercontent.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/v1.0.0/notebooks/tts_api_demo.ipynb), mở trong notebook Kaggle riêng tư, chọn CPU, bật Internet và cấp quyền cho hai Secrets `TEXT_TO_SPEECH_API_BASE_URL`, `TEXT_TO_SPEECH_API_BEARER_TOKEN`. Chọn Run All để xem kế hoạch mặc định, không gửi POST. Kiểm tra cấu hình hiệu lực; chỉ đặt `DEMO_MODE="quick"` và `CONFIRM_PAID_INFERENCE=True` trong cell cấu hình đầu tiên khi chấp nhận chi phí.

Với Jupyter local (Bash, môi trường Python đã chuẩn bị như bên dưới):

```bash
export TEXT_TO_SPEECH_API_BASE_URL="https://your-gateway.example"
read -rs -p "Bearer token: " TEXT_TO_SPEECH_API_BEARER_TOKEN; echo
export TEXT_TO_SPEECH_API_BEARER_TOKEN
python -m pip install -e '.[notebook]' jupyterlab
jupyter lab notebooks/tts_api_demo.ipynb
```

Đọc thêm [các chế độ và cách khôi phục](#các-chế-độ-khác-và-khôi-phục-tác-vụ). Không đưa token vào lịch sử lệnh hoặc notebook công khai.

## Tạo giọng nói đầu tiên sau khi triển khai

Sử dụng gateway do bạn triển khai hoặc được cấp quyền truy cập. Để tạo giọng nói thật lần đầu:

1. Mở [notebook](notebooks/tts_api_demo.ipynb) và cung cấp thông tin kết nối như hướng dẫn ở trên.
2. Trong cell cấu hình đầu tiên, giữ `DEMO_MODE = "quick"` và `CONFIRM_PAID_INFERENCE = False`. Chọn Run All để xem trước danh sách tác vụ.
3. Nếu chấp nhận chi phí GPU và điều khoản sử dụng model, đặt xác nhận thành `True` trong cell đó rồi chọn Run All. Nghe WAV và so sánh thời gian xử lý đo được.

### Chạy trên Kaggle

Dùng notebook riêng tư, chọn CPU, bật Internet và cấp quyền cho hai Secrets kết nối gateway. Không cần GPU hoặc clone repository trên Kaggle. Xem [hướng dẫn notebook](docs/NOTEBOOK.vi.md) để chạy trên Jupyter, Kaggle, Colab và xử lý lỗi.

### Các chế độ khác và khôi phục tác vụ

| Chế độ | Số job dự kiến khi bật cả ba model |
| --- | ---: |
| discovery | 0 |
| single | 1 |
| quick | 3 |
| multilingual | 18 |
| full | 24 |
| classic | 9 |

Chỉ cell cấu hình đầu tiên quyết định cách chạy. Tùy chọn xuất kết quả lưu WAV, JSON, CSV và checksum trong ZIP riêng tư. Nếu chờ quá thời hạn, dùng GET để khôi phục job đã biết thay vì gửi lại. Xem [hướng dẫn notebook](docs/NOTEBOOK.vi.md) về tiếp tục có chọn lọc, khôi phục và giới hạn chờ.

## Kiến trúc

```mermaid
flowchart TB
    Client["Client API tin cậy"] --> API["FastAPI gateway có xác thực (CPU)"]
    API --> Rate[("Redis/Valkey: giới hạn tần suất và khóa truy cập")]
    API --> DB[("PostgreSQL: job và WAV mã hóa, nhật ký kiểm toán")]
    API --> Runner["Bộ điều phối (CPU)"]
    Sweep["Kiểm tra hàng đợi định kỳ (CPU)"] --> Runner
    Runner --> DB
    Runner --> Moss["MOSS GPU"]
    Runner --> Higgs["Higgs GPU"]
    Runner --> Vox["VoxCPM2 GPU"]
    Moss --- MVol[("Trọng số model MOSS")]
    Moss --- MCodec[("Bộ mã hóa âm thanh MOSS (audio tokenizer)")]
    Higgs --- HVol[("Trọng số model Higgs")]
    Vox --- VVol[("Trọng số model VoxCPM2")]
```

Mỗi client dùng Bearer token riêng và chỉ truy cập được tác vụ của mình. Người vận hành sử dụng thông tin xác thực riêng để truy cập các chỉ số hệ thống. Gateway so sánh token dưới dạng hash **trước khi đọc body**, rate-limit phân tán bằng Redis, ghi job vào PostgreSQL trước khi đánh thức CPU runner. `Idempotency-Key` là tùy chọn được khuyến nghị, cho phép tái sử dụng job ID thay vì vô tình chạy GPU trùng. PostgreSQL lưu trạng thái, quota, input/giọng tham chiếu đã mã hóa, WAV đã mã hóa và audit metadata. Ba GPU worker hoạt động độc lập và giảm số worker về 0 khi không có tác vụ; **Gateway không sử dụng GPU và không gắn vùng lưu trữ trọng số mô hình**. Mỗi model cung cấp JSON Schema riêng cho các tham số.

Trạng thái: `queued` → `running` → `completed` hoặc `indeterminate`; operator có thể đóng job đã xác nhận GPU dừng thành `failed`. Nếu không chắc GPU đã dừng, **không tự retry**; job tiếp tục giữ slot của model cho tới khi người vận hành xác nhận đã dừng. CPU sweep chỉ đánh thức lại job còn `queued`. Khi kết nối tới GPU worker bị gián đoạn và chưa xác định được kết quả, hệ thống không bảo đảm thực thi đúng một lần (exactly-once). Xem [Kiến trúc](docs/ARCHITECTURE.vi.md).

## Endpoint API

| Method | Path | Mục đích |
| --- | --- | --- |
| `GET` | `/` | Landing page EN/VI công khai (`/?lang=vi`), không bật GPU |
| `GET` | `/v1/health` | Liveness CPU, không dùng để kiểm tra GPU |
| `GET` | `/v1/models` | Danh sách model và JSON Schema tùy chọn, công khai |
| `GET` | `/v1/models/{model_id}` | Tính năng, giấy phép, tham số hợp lệ (Bearer) |
| `POST` | `/v1/audio/jobs` | Tiếp nhận và lưu trữ tác vụ, Idempotency-Key tùy chọn (khóa chống tạo job trùng khi retry), HTTP 202 |
| `GET` | `/v1/audio/jobs/{job_id}` | Trạng thái job, timing, usage, diagnostics an toàn và metadata WAV theo client |
| `GET` | `/v1/audio/jobs/{job_id}/audio` | Tải WAV có xác thực sau khi hoàn tất |
| `GET` | `/v1/ops/metrics` | Số liệu trạng thái DB chỉ dành cho owner |

Landing page `/` dùng HTML/CSS song ngữ, không kích hoạt GPU, không tải asset bên ngoài hoặc đọc secrets. Chuyển EN/VI bằng `/?lang=en` và `/?lang=vi`; health và danh mục model công khai; inference vẫn cần Bearer token. API giữ nguyên `inference_ms` và cung cấp `timing`, `usage`, `diagnostics` cùng `audio_quality` (RMS/peak dBFS, số mẫu gần clipping) đã lọc theo client. Cảnh báo chất lượng không loại bỏ WAV hợp lệ hoặc sửa waveform. Token counts và thời gian nạp model chưa đo được sẽ là `null`, không tự ước lượng. Xem [Tài liệu API](docs/API.vi.md).

Ví dụ yêu cầu VoxCPM2:

```json
{
  "model": "voxcpm2",
  "input": "Xin chào, chào mừng các bạn đến với chương trình!",
  "model_config": {
    "voice_description": "Giọng đọc ấm áp, rõ ràng",
    "gender": "female", "age": "adult", "emotion": "cheerful",
    "pace": "slow", "cfg_value": 2.0, "inference_timesteps": 10
  }
}
```

Nhân bản giọng nói bằng `reference_audio_base64` chứa WAV PCM, kèm `reference_consent: true`; **cờ này chỉ là lời khai từ client**, không chứng minh sự đồng ý của người nói. Cần kiểm tra quyền sử dụng giọng tại ứng dụng thực. Tham số không được model hỗ trợ trả về HTTP 422 trước khi gọi GPU. WAV đầu ra được mã hóa bằng Fernet trong PostgreSQL; job completed và failed đã được operator xác nhận được xóa theo retention; giữ queued, running và indeterminate để xử lý hoặc đối soát. Xem [Tài liệu API](docs/API.vi.md).

## Yêu cầu

| Thành phần | CPU mock | Triển khai Modal |
| --- | --- | --- |
| Python 3.11–3.13 | Có | Có |
| Modal và GPU | Không | Có |
| PostgreSQL và Redis/Valkey TLS | Không | Có |
| Quyền truy cập Hugging Face và Volume checkpoint | Không | Có |

## Triển khai trên Modal của bạn

Xem [hướng dẫn triển khai](docs/DEPLOYMENT.vi.md) để cấu hình Modal, Secrets, PostgreSQL, Redis/Valkey, checkpoint và worker GPU. Chọn model phù hợp, kiểm tra GET trước khi gửi job có tính phí. Mặc định GPU là L40S; kiểm tra tương thích trước khi đổi GPU. Higgs TTS 3 cần OCI image bất biến đã được operator xác minh và chỉ dùng trong phạm vi nghiên cứu phi thương mại đủ điều kiện nếu chưa có quyền riêng. Xem [giấy phép model](MODEL_LICENSES.vi.md).

## Bảo mật và vận hành

Gateway production yêu cầu PostgreSQL, Redis/Valkey qua TLS và Modal Secrets. Mặc định, yêu cầu clone giọng tham chiếu bị từ chối trước khi tạo job. Người vận hành phải bật tính năng và cấp quyền theo client bằng [cấu hình clone giọng](docs/DEPLOYMENT.vi.md); quyền sử dụng giọng cần được kiểm tra riêng. Xem [Bảo mật](docs/SECURITY.vi.md) về lưu trữ mã hóa và quota, và [Vận hành](docs/OPERATIONS.vi.md) về đối soát job chưa rõ kết quả và chi phí.

## Khả năng đã kiểm chứng

Bộ mẫu Quick và Multilingual trước đây có 3 và 18 WAV đã được kiểm tra tính toàn vẹn. Xem [kết quả và phạm vi kiểm chứng](docs/RELEASE_EVIDENCE.vi.md) để biết kết quả CPU/CI theo phiên bản, cấu hình và giới hạn. Đây là ví dụ minh họa chức năng, không phải xếp hạng chất lượng giọng; thời gian inference không bao gồm toàn bộ độ trễ từ đầu đến cuối.

## Tài liệu

Bắt đầu với [hướng dẫn notebook](docs/NOTEBOOK.vi.md) và [ví dụ thực hành](docs/EXAMPLES.vi.md). Tham khảo thêm tài liệu tích hợp và triển khai:

[Mục lục hướng dẫn kỹ thuật](docs/README.vi.md) · [API](docs/API.vi.md) · [Triển khai](docs/DEPLOYMENT.vi.md) · [Giấy phép model](MODEL_LICENSES.vi.md) · [Đóng góp](.github/CONTRIBUTING.vi.md) · [Quy tắc ứng xử](.github/CODE_OF_CONDUCT.vi.md)
