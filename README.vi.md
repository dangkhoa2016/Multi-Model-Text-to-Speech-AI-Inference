# Multi-Model Text-to-Speech AI Inference

🌐 Language / Ngôn ngữ: [English](README.md) | **Tiếng Việt**

[![CI provider: CircleCI](https://img.shields.io/badge/CI-CircleCI-343434?logo=circleci)](https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/commits/main/)

[![Giấy phép mã nguồn: MIT](https://img.shields.io/badge/Source%20License-MIT-green.svg)](LICENSE) [![Phiên bản](https://img.shields.io/badge/version-1.0.0-blue.svg)](pyproject.toml) [![Python](https://img.shields.io/badge/Python-3.11--3.13-blue.svg)](pyproject.toml)
[![Release](https://img.shields.io/badge/GitHub-release%20v1.0.0-blue)](https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/releases/tag/v1.0.0) [![FastAPI](https://img.shields.io/badge/API-FastAPI-009688)](docs/API.vi.md) [![Modal](https://img.shields.io/badge/Deploy-Modal-111827)](docs/DEPLOYMENT.vi.md)

**Cổng API suy luận Text-to-Speech đa mô hình, mã nguồn mở, tự triển khai trên Modal.** API thống nhất, GPU worker độc lập, quản lý tác vụ bất đồng bộ và cơ chế bảo mật hỗ trợ tái thực hiện các ví dụ suy luận trong workspace của bạn. Dự án cung cấp mã nguồn và hướng dẫn triển khai, không cung cấp dịch vụ TTS do dự án vận hành.

[Chạy thử CPU](#chạy-thử-trên-cpu-không-cần-gpu) · [Mở notebook](notebooks/tts_api_demo.ipynb) · [Triển khai trên Modal](#triển-khai-trên-modal-của-bạn) · [Tạo giọng nói đầu tiên](#tạo-giọng-nói-đầu-tiên-sau-khi-triển-khai)

Dùng README và notebook tương ứng với mã nguồn bạn đang chạy. Xem [phạm vi kiểm chứng](docs/RELEASE_EVIDENCE.vi.md) để lựa chọn cấu hình triển khai và đối chiếu kết quả CI.

## Vì sao nên sử dụng dự án này?

- Tích hợp ba model TTS qua một HTTP API thay vì duy trì nhiều cách tích hợp riêng.
- So sánh cùng nội dung giữa các model được kích hoạt mà vẫn giữ tùy chọn giọng riêng của từng model.
- Phân bổ GPU độc lập, giảm worker về 0 khi rảnh và kiểm soát việc gửi job có phí.
- Xử lý suy luận bất đồng bộ an toàn nhờ cơ chế lưu trữ tác vụ bền vững có mã hóa và khả năng khôi phục chủ động.
- Khám phá giọng nói đa ngôn ngữ, nghe WAV và xem các chỉ số API đo được trong notebook.

| Model / checkpoint đầy đủ | Tính năng tùy chỉnh | Tài nguyên |
| --- | --- | --- |
| [OpenMOSS-Team/MOSS-TTS-v1.5](https://huggingface.co/OpenMOSS-Team/MOSS-TTS-v1.5) | Ngôn ngữ, giọng tùy chỉnh/tham chiếu, phát âm, thời lượng, sampling | GPU + Volume riêng |
| [bosonai/higgs-tts-3-4b](https://huggingface.co/bosonai/higgs-tts-3-4b) | Cảm xúc, thì thầm/hát/hét, cao độ, tốc độ, giọng tham chiếu, sampling | GPU + Volume riêng; **giấy phép model hạn chế** |
| [openbmb/VoxCPM2](https://huggingface.co/openbmb/VoxCPM2) | Thiết kế giọng bằng mô tả tuổi, giới tính, sắc thái và tốc độ đọc; clone giọng; sampling | GPU + Volume riêng |

Đây là **các tùy chọn API hỗ trợ**. Mẫu âm thanh và số liệu vận hành minh họa chức năng hệ thống; người dùng tự đánh giá chất lượng giọng nói và mức độ phù hợp của từng model theo nhu cầu. Kết quả phụ thuộc checkpoint và cấu hình đã chọn. `sampling` là nhóm tham số lấy mẫu/giải mã được schema từng model quy định; `Volume` là vùng lưu trữ checkpoint tồn tại giữa các lần chạy.

Mã nguồn dự án theo MIT, nhưng **trọng số và runtime upstream có giấy phép riêng**. Việc cung cấp Higgs TTS 3 theo hosted API có thể yêu cầu quyền thương mại riêng. Xem [Giấy phép model](MODEL_LICENSES.vi.md).

> CPU mock chỉ tạo **0,5 giây WAV im lặng**. Xem [kết quả kiểm chứng và cấu hình triển khai đã xác nhận](docs/RELEASE_EVIDENCE.vi.md) trước khi chọn model để triển khai.

## Chạy thử trên CPU, không cần GPU

Python 3.11–3.13, không cần tài khoản cloud. Các lệnh bên dưới dùng **Bash** (Linux/macOS hoặc Windows WSL), không phải cú pháp PowerShell. Trên Windows PowerShell, lệnh kích hoạt môi trường ảo là `.venv\Scripts\Activate.ps1`; hãy chạy các ví dụ biến shell `JOB_RESPONSE` và `curl` bằng Bash (hoặc chuyển sang cú pháp PowerShell). Xem [Triển khai](docs/DEPLOYMENT.vi.md).

```bash
git clone https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference.git
cd Multi-Model-Text-to-Speech-AI-Inference
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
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

**Mock vs production:** POST trả `queued`, GET có thể trả ngay `completed` với WAV im lặng. Mock chỉ tái dùng cùng client/key/payload trong RAM, mất khi restart; payload khác trả HTTP 409. Production dùng PostgreSQL bền vững, Redis phân tán và các GPU worker.

**Notebook:** Mở [demo API EN/VI](notebooks/tts_api_demo.ipynb) bằng VS Code có tiện ích Jupyter hoặc JupyterLab. Trong `.venv`, chạy `python -m pip install -e '.[dev,notebook]'` khi dùng CPU mock, hoặc `python -m pip install -e '.[notebook]'` khi đã có gateway HTTPS. Chọn Python trong `.venv` làm kernel. Nếu dùng JupyterLab lần đầu, cài thêm `python -m pip install jupyterlab` rồi chạy `jupyter lab notebooks/tts_api_demo.ipynb`. Với mock, dùng URL `http://127.0.0.1:8765` và token ở ví dụ trên.

## Nghe và so sánh các model

Mở [notebook hướng dẫn song ngữ](notebooks/tts_api_demo.ipynb) trên runtime CPU với gateway HTTPS do bạn triển khai. Cell code đầu tiên điều khiển ngôn ngữ, model được chọn, chế độ demo và xác nhận chạy suy luận có tính phí. Bắt đầu với quick (ba tác vụ khi cả ba model được kích hoạt); multilingual và full bổ sung văn bản đa ngôn ngữ, trộn ngôn ngữ và ví dụ nghe riêng theo model. Run All mặc định chỉ xem trước kế hoạch, không gửi POST. Xem [kết quả đo GPU/API](docs/RELEASE_EVIDENCE.vi.md) và [hướng dẫn thực hành](#tạo-giọng-nói-đầu-tiên-sau-khi-triển-khai).

## Kiến trúc

```mermaid
flowchart TB
    Client[Client tin cậy] --> API[FastAPI Gateway chỉ CPU]
    API --> Rate[(Redis/Valkey: quota và lockout)]
    API --> DB[(PostgreSQL: job, audio mã hóa, audit)]
    API --> Runner[CPU Dispatcher]
    Sweep[CPU sweep theo lịch] --> Runner
    Runner --> DB
    Runner --> Moss[MOSS GPU]
    Runner --> Higgs[Higgs GPU]
    Runner --> Vox[VoxCPM2 GPU]
    Moss --- MVol[(Volume MOSS)]
    Higgs --- HVol[(Volume Higgs)]
    Vox --- VVol[(Volume VoxCPM2)]
```

Mỗi client dùng Bearer token riêng và chỉ truy cập được tác vụ của mình. Người vận hành dùng thông tin xác thực owner riêng để xem chỉ số vận hành. Gateway so sánh token dưới dạng hash **trước khi đọc body**, rate-limit phân tán bằng Redis, ghi job vào PostgreSQL trước khi đánh thức CPU runner. `Idempotency-Key` là tùy chọn được khuyến nghị, cho phép tái sử dụng job ID thay vì vô tình chạy GPU trùng. PostgreSQL lưu trạng thái, quota, input/giọng tham chiếu đã mã hóa, WAV đã mã hóa và audit metadata. Ba GPU worker hoạt động độc lập và scale về 0 khi rảnh; **Gateway không có GPU hoặc mount trọng số model**. Mỗi model cung cấp JSON Schema option riêng.

Trạng thái: `queued` → `running` → `completed` hoặc `indeterminate`; operator có thể đóng job đã xác nhận GPU dừng thành `failed`. Nếu không chắc GPU đã dừng, **không tự retry**; job tiếp tục giữ slot của model cho tới khi người vận hành xác nhận đã dừng. CPU sweep chỉ đánh thức lại job còn `queued`. Không cam kết exactly-once khi RPC GPU gặp lỗi không rõ kết quả. Xem [Kiến trúc](docs/ARCHITECTURE.vi.md).

## Endpoint API

| Method | Path | Mục đích |
| --- | --- | --- |
| `GET` | `/` | Landing page EN/VI công khai (`/?lang=vi`), không bật GPU |
| `GET` | `/v1/health` | Liveness CPU, không dùng để kiểm tra GPU |
| `GET` | `/v1/models` | Danh sách model và JSON Schema tùy chọn, công khai |
| `GET` | `/v1/models/{model_id}` | Tính năng, giấy phép, tham số hợp lệ (Bearer) |
| `POST` | `/v1/audio/jobs` | Đưa job vào database, Idempotency-Key tùy chọn (khóa chống tạo job trùng khi retry), HTTP 202 |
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

Clone giọng bằng `reference_audio_base64` chứa WAV PCM, kèm `reference_consent: true`; **cờ này chỉ là lời khai từ client**, không chứng minh sự đồng ý của người nói. Cần kiểm tra quyền sử dụng giọng tại ứng dụng thực. Option không phù hợp model trả 422 trước khi gọi GPU. WAV đầu ra được mã hóa bằng Fernet trong PostgreSQL; job completed và failed đã được operator xác nhận được xóa theo retention; giữ queued, running và indeterminate để xử lý hoặc đối soát. Xem [Tài liệu API](docs/API.vi.md).

## Triển khai trên Modal của bạn

Clone repository, vào thư mục gốc và tạo/kích hoạt môi trường Python như phần chạy thử CPU. Không cần khởi động CPU mock.

**Quy trình ngắn:** Cài Modal, chọn workspace/environment, tạo bốn Secret cần thiết (hash token API, PostgreSQL + Fernet key, Redis TLS, Hugging Face read token) và migrate database một lần. [Hướng dẫn triển khai](docs/DEPLOYMENT.vi.md) ghi rõ cách tạo các giá trị và chạy migration.

**Ví dụ triển khai với hai model được lựa chọn (MOSS và VoxCPM2):**

```bash
python -m pip install -e '.[modal,dev]'
modal setup
export MODAL_ENVIRONMENT="your-modal-environment"
# Sau khi cấu hình Secret và migrate PostgreSQL, tải trọng số bằng CPU:
# Kiểm tra quyền truy cập checkpoint trước khi tải trọng số (xem hướng dẫn triển khai).
modal run --env "$MODAL_ENVIRONMENT" modal_checkpoint_app.py::check_hugging_face_model_access --model-id moss-tts-v1.5
modal run --env "$MODAL_ENVIRONMENT" modal_checkpoint_app.py::check_hugging_face_model_access --model-id voxcpm2

modal run --env "$MODAL_ENVIRONMENT" modal_checkpoint_app.py::download_moss_tts_model
modal run --env "$MODAL_ENVIRONMENT" modal_checkpoint_app.py::download_moss_audio_tokenizer
modal run --env "$MODAL_ENVIRONMENT" modal_checkpoint_app.py::download_voxcpm2_model

# Tùy chọn chỉ hai model đã chuẩn bị; đây không phải mặc định cả ba model.
TEXT_TO_SPEECH_ENABLED_MODELS=moss-tts-v1.5,voxcpm2 \
  modal deploy --env "$MODAL_ENVIRONMENT" modal_app.py
```

Mặc định **cả ba model trong catalog đều được chọn**. Dùng `TEXT_TO_SPEECH_ENABLED_MODELS` để chọn một tập con hoặc đặt chuỗi rỗng để tắt tất cả. Gọi `GET /v1/models` công khai để xem tham số và giá trị mặc định trước khi chọn `model` và `model_config`. Worker kiểm tra tính toàn vẹn của checkpoint khi khởi động.

Mỗi worker có biến chọn GPU tùy chọn: `MOSS_TTS_GPU_TYPE`, `HIGGS_TTS_3_GPU_TYPE` hoặc `VOXCPM2_GPU_TYPE`. Cả ba mặc định dùng `L40S` nếu không khai báo. Thiết lập trước khi triển khai; cần kiểm tra runtime và bộ nhớ khi chọn GPU khác. Xem [cấu hình GPU](docs/NAMING_CONVENTIONS.vi.md#3-cấu-hình-gpu-worker).

**Triển khai Higgs và giấy phép.** Để triển khai, cần tham chiếu OCI image SGLang bất biến do người vận hành xác minh. [Giấy phép Boson](MODEL_LICENSES.vi.md) cho phép nghiên cứu và benchmark riêng tư đủ điều kiện theo điều kiện của giấy phép. Sử dụng model cho mục đích thương mại hoặc cung cấp dịch vụ suy luận cho bên thứ ba cần quyền riêng.

Cả ba model đã được kiểm chứng tổng hợp WAV qua HTTPS có xác thực trên L40S với cấu hình riêng. Higgs sử dụng eager mode (không dùng CUDA Graph). Biến `TEXT_TO_SPEECH_SGLANG_OMNI_STARTUP_ARGS` truyền tham số CLI upstream cho worker Higgs; khi không khai báo, mặc định SGLang giữ nguyên. Xem [phạm vi kiểm chứng](docs/RELEASE_EVIDENCE.vi.md) và tự xác nhận deployment của bạn.

Muốn triển khai cả ba model, hãy làm theo [cấu hình triển khai đầy đủ](docs/DEPLOYMENT.vi.md), gồm tải checkpoint Higgs riêng sau khi xác nhận quyền sử dụng.

## Tạo giọng nói đầu tiên sau khi triển khai

Hoàn thành [hướng dẫn triển khai](docs/DEPLOYMENT.vi.md), sau đó mở [notebook API song ngữ](notebooks/tts_api_demo.ipynb) trên môi trường CPU có Internet khi cần. Bản mô phỏng CPU chỉ tạo âm thanh im lặng, không phải giọng nói thật.

1. **Kết nối:** cung cấp URL gateway HTTPS và Bearer token gốc của bạn qua biến môi trường hoặc Kaggle Secrets: `TEXT_TO_SPEECH_API_BASE_URL` và `TEXT_TO_SPEECH_API_BEARER_TOKEN`. Phiên tương tác sẽ hỏi thông tin bắt buộc còn thiếu (token được nhập ẩn). Khi chạy nền qua Kaggle API/Batch hoặc phiên không tương tác, cần cấu hình trước; thiếu thông tin sẽ dừng ngay mà không chờ nhập. Không công bố thông tin xác thực trong mã nguồn hoặc kết quả notebook.
2. **Chạy thử không gửi tác vụ:** chỉ chỉnh ô mã đầu tiên, Cấu hình demo. Giữ `DEMO_MODE = "quick"`, `SELECTED_MODELS = "all"` và `CONFIRM_PAID_INFERENCE = False`, rồi chọn Run All. Notebook tìm các model đã bật, kiểm tra xác thực bằng GET có bảo vệ và xem trước kế hoạch mà không gửi tác vụ.
3. **Nghe kết quả:** nếu chấp nhận chi phí GPU, đặt `CONFIRM_PAID_INFERENCE = True` trong ô đó rồi Run All. Chế độ quick gửi một tác vụ cho mỗi model được chọn và đã bật (ba tác vụ nếu bật cả ba). Notebook hiển thị WAV đã hoàn thành, bảng kết quả và các chỉ số API có sẵn.

### Các chế độ khác và khôi phục tác vụ

| Chế độ demo | Số tác vụ khi bật cả ba model |
| --- | ---: |
| discovery | 0 |
| single | 1 |
| quick (khuyến nghị thử trước) | 3 |
| multilingual | 18 |
| full | 24 |
| classic | 9 |

Discovery đọc danh mục công khai mà không cần thông tin xác thực. Full gồm sáu văn bản chung và hai thử nghiệm riêng cho mỗi model; classic dùng ba văn bản tùy chỉnh. Không cần widget hoặc biểu mẫu tương tác. Tùy chọn xuất riêng tư lưu WAV, JSON và CSV trên máy chạy notebook.

Lượt chạy lớn có thể chạm giới hạn mặc định 12 tác vụ mới mỗi client trong 300 giây. Chỉ khi gateway xác nhận từ chối do giới hạn số tác vụ, notebook mới chờ trong `MAX_ADMISSION_WAIT_SECONDS` (mặc định 300 giây; tối đa hai lần thử lại mỗi tác vụ) với khóa ban đầu. Khi gián đoạn, giữ nguyên kết nối, dữ liệu gửi và định danh lượt chạy; có thể đọc tác vụ đã biết mà không POST. Không gửi lại tác vụ chưa rõ kết quả hoặc đổi generation để né giới hạn. Xem [lỗi và khôi phục API](docs/API.vi.md), [vận hành](docs/OPERATIONS.vi.md) và hướng dẫn trong notebook về `RETRY_UNCERTAIN_ADMISSION` và generation. Kết quả từng phần còn trong kernel. Model đã bật không chứng minh GPU sẵn sàng; thử nghiệm ngôn ngữ và giọng nói không phải chứng nhận chất lượng.

## Kiểm chứng âm thanh và cách nghe kết quả

Notebook cũng đã kiểm chứng suy luận Quick (3/3 tác vụ) và Multilingual (18/18 tác vụ), với 21 mẫu WAV nhúng được xác minh tính toàn vẹn. Chạy thử interactive và Kaggle Batch xác nhận kết nối và lập kế hoạch mà không gửi tác vụ tính phí; thiếu thông tin xác thực bắt buộc sẽ dừng chạy nền mà không chờ nhập liệu. Xem bảng số liệu và nội dung đầu vào trong [hướng dẫn kiểm chứng](docs/RELEASE_EVIDENCE.vi.md).

| Model | WAV đã nghiệm thu (mono PCM16) | Cấu hình GPU |
| --- | --- | --- |
| MOSS-TTS-v1.5 | 12,24 giây · 24 kHz | L40S |
| VoxCPM2 | 3,04 giây · 48 kHz | L40S |
| Higgs TTS 3 | 3,88 giây · 24 kHz | L40S · eager mode |

Cấu hình MOSS/VoxCPM2 có xác thực đạt 19/19 bài kiểm tra API; phép thử Higgs qua HTTPS có số đo thời gian, còn cả hai WAV Higgs đều được xác minh SHA-256 và chỉ số tín hiệu. Xem [kết quả đo chi tiết và tính toàn vẹn WAV](docs/RELEASE_EVIDENCE.vi.md) để phân biệt phạm vi kiểm chứng và số đo chưa có. Các WAV minh họa khả năng tổng hợp giọng nói trong cấu hình được kiểm chứng, không phải xếp hạng chất lượng hoặc chứng nhận mã nguồn phát hành hiện tại. Muốn nghe giọng thật, dùng gateway HTTPS của bạn và chế độ Run All đã chọn trong [notebook](notebooks/tts_api_demo.ipynb); job mới có thể phát sinh phí GPU. CPU mock chỉ tạo WAV im lặng.

## Bảo mật và vận hành

Gateway production yêu cầu PostgreSQL, Redis/Valkey qua TLS và Modal Secrets. Mặc định, yêu cầu clone giọng tham chiếu bị từ chối trước khi tạo job. Người vận hành phải bật tính năng và cấp quyền theo client bằng [cấu hình clone giọng](docs/DEPLOYMENT.vi.md); quyền sử dụng giọng cần được kiểm tra riêng. Xem [Bảo mật](docs/SECURITY.vi.md) về lưu trữ mã hóa và quota, và [Vận hành](docs/OPERATIONS.vi.md) về đối soát job chưa rõ kết quả và chi phí.

## Tài liệu

[Mục lục hướng dẫn kỹ thuật](docs/README.vi.md) · [API](docs/API.vi.md) · [Triển khai](docs/DEPLOYMENT.vi.md) · [Giấy phép model](MODEL_LICENSES.vi.md) · [Đóng góp](.github/CONTRIBUTING.vi.md) · [Quy tắc ứng xử](.github/CODE_OF_CONDUCT.vi.md)
