# Bằng chứng và giới hạn phát hành

> 🌐 Language / Ngôn ngữ: [English](RELEASE_EVIDENCE.md) | **Tiếng Việt**

SHA nguồn trước đó 0d4f5a3d932b8acaceb2ded29a41fcc63fd5a977 đã PASS Python 3.11, 3.12, 3.13 và PostgreSQL 16 / Redis 7 trong [GitHub Actions run 44481659149](https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/actions/runs/44481659149).

GPU canary MOSS-TTS-v1.5 trên bản triển khai Modal trước đó dùng SHA nguồn b2f97b6869ff6c4cf74e64e165dc93b047310ef4, hoàn thành một job HTTPS có xác thực và trả WAV 24 kHz, PCM16 mono, 464.684 bytes (9,68 giây). WAV SHA-256: f30497bb3d54545abd99cada06d55a603794ebfb74a62e145de0654f4f94acce.

VoxCPM2 có nghiệm thu WAV GPU riêng; Higgs TTS 3 tắt. Bản triển khai MOSS trước đó đã dừng sau demo.

Mã nguồn dùng lockfile nén không thuộc bản triển khai MOSS trước đó. Nhận định này chỉ nói về canary lịch sử; bằng chứng GPU MOSS/Vox ngày 21/11 được ghi bên dưới. Chỉ PASS CPU tests và tái tạo lockfile chưa chứng minh GPU inference. Không khẳng định multi-replica, HA hay API 24/7. Credentials, WAV và evidence archive không được đưa lên release.

Xem [kiểm thử](TESTING.vi.md), [giấy phép](../MODEL_LICENSES.vi.md).


## Nghiệm thu HTTPS GPU MOSS-TTS-v1.5 và VoxCPM2 — 21/11/2026

Báo cáo nghiệm thu ngày 21/11/2026 ghi snapshot mã nguồn đã review f438860898f996b3013687c050f32ec7bb03502d. File modal_app.py của canary độc lập khớp snapshot này, ngoại trừ tên ứng dụng và tham chiếu Secret xác thực; kết quả được đối chiếu trực tiếp giữa hai file. Operator chọn MOSS-TTS-v1.5 cùng VoxCPM2 qua TEXT_TO_SPEECH_ENABLED_MODELS; Higgs vẫn tắt. Không cần các cờ thủ công GPU_ACCEPTED/CODEC_READY.

- **VoxCPM2:** HTTPS có xác thực -> CPU gateway -> GPU L40S -> WAV, mono 48.000 Hz, 3,04 giây, 291.884 bytes. SHA-256: 8e3cb530aef6b8108cdf7508c1f68576c23f4b84efebf74566028ab9edbda9ac.
- **MOSS-TTS-v1.5:** HTTPS có xác thực -> CPU gateway -> GPU L40S -> WAV, mono 24.000 Hz, 12,24 giây, 587.564 bytes. SHA-256: 37c0b21b782040ce34efd8e8f1611d2bd61998411ee444f33de6303aec5743cf.
- **Kiểm tra API cuối: 19/19 PASS** cho trạng thái job hoàn tất, tải WAV có xác thực, SHA-256/metadata, replay HTTP 202 reused, payload khác cùng key HTTP 409, phân quyền client/owner và từ chối Higgs tắt HTTP 503.
- Tổng 19/19 kiểm tra áp dụng cho hai job riêng biệt trong cùng một app canary.
- [GitHub Actions run 44866848762 trên main](https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/actions/runs/44866848762): PASS Python 3.11/3.12/3.13 và tích hợp PostgreSQL 16/Redis 7. CPU tests: 225 passed, 3 skipped. Source checksums: 113 verified.
- Đã dừng canary, **0 tasks đang chạy**. WAV, JSON và báo cáo được lưu trữ riêng ngoài repository (SHA-256 ZIP đã xác minh: 767378a5e0856b87f94f3f8194f973ecba2d0913ebd1785ccecc82982fcbdda2).

**Giới hạn:** Chỉ xác nhận hai model và cấu hình canary MOSS/Vox đã thử ngày 21/11, không bảo đảm tất cả operator, GPU, tham số model, thông lượng hoặc tải nhiều replica. Tại thời điểm đó Higgs hosted inference chưa được nghiệm thu và có giấy phép riêng; kết quả HTTPS E2E riêng tư sau đó được ghi bên dưới. Thay đổi tài liệu, CI và thứ tự xác minh cấu hình triển khai Higgs sau thử nghiệm không phải một lượt GPU canary mới. Thay đổi thứ tự xác minh sau đó chỉ được kiểm thử regression trên CPU.

## Higgs TTS 3 — suy luận GPU độc lập ngày 22/11/2026

Bài chạy riêng tư trên Modal L40S sử dụng SGLang-Omni OCI image có digest
bất biến đã kiểm toán, mã nguồn ghim ở commit cố định và checkpoint Higgs
trên Volume có sẵn. CUDA, kiểm tra integrity checkpoint, server health và
suy luận một lần sinh WAV đều PASS. Tệp đã đối chiếu thực tế dài
**4,32 giây, 24 kHz, mono PCM16, 207.404 byte**,
SHA-256: `71a9dcb3fd8f3511a74e4cd5cfb797accca0105beb8b947e9e083d099547e143`.
Không cấp phát GPU mới để kiểm tra lại tệp.

Kết quả chứng minh khả năng sinh WAV trong runtime độc lập đã thử.
**Chưa** chứng minh Higgs chạy E2E qua HTTPS gateway có xác thực hoặc
hiệu năng thông lượng GPU. Dự án không nghiệm thu chất lượng giọng
hay độ nhất quán voice cloning; người dùng tự lựa chọn cấu hình model.

## Higgs TTS 3 — HTTPS E2E có xác thực ngày 22/11/2026

Canary riêng tư trên Modal L40S dùng checkout
`4d6baf2b943caf34af42c6d15fbb4d5e2e18ac2a`, chỉ đổi tên app,
hash token xác thực thử nghiệm và cho phép operator truyền tham số
startup riêng. Tái sử dụng Volume checkpoint, PostgreSQL, Redis.
Không sửa repository chính hoặc redeploy ứng dụng production.

- HTTPS: landing/health HTTP 200; model catalog và WAV GET khi
  không có token trả 401; có token hợp lệ trả 200. Chỉ bật Higgs TTS 3.
- Inference: POST 202, job hoàn thành với ID
  `570c1168e0834ba49f85b1210c75943e`. Lệnh GPU có
  `--tts_engine.engine.disable_cuda_graph true` do operator chọn.
- Thời gian: chờ queue 4.573 ms; worker wall 145.346 ms;
  inference 38.070 ms; tổng 150.087 ms (không phải benchmark latency thuần).
- WAV: mono PCM16 24 kHz, 3,88 giây, 186.284 byte; SHA-256
  `5b672c5916f48cbe9151b23c18acb1527d1fda1d2ccb116f9ae76e1926633032`.
- Replay cùng idempotency key: HTTP 202, reused=true, cùng job ID.
- Canary CUDA Graph mặc định trước đó dừng khi capture kéo dài
  (5/12 batch sau hơn sáu phút), chưa tạo WAV nghiệm thu. Sau khi
  xác minh GPU dừng, job indeterminate được đối soát thủ công thành
  failed, không tự retry inference.
- Dọn dẹp: stop canary, 0 container hoạt động; token thử nghiệm đã xóa;
  WAV và báo cáo lưu riêng ngoài Git.

**Phạm vi:** Higgs HTTPS E2E PASS với eager mode do operator lựa chọn.
Không suy ra CUDA Graph mặc định đã PASS, thông lượng hay chất lượng
giọng/voice cloning. Source được cập nhật tham số startup sau đó chỉ
được regression CPU, không phải bản mới deploy GPU trong canary.

## Xác định phiên bản mã nguồn

**Nguồn gốc và ngày tháng:** Repository giữ nguyên timestamp author/committer lịch sử, trong đó có commit tài liệu ghi ngày 19/11/2026 nhưng nội dung được cập nhật sau đó bằng bằng chứng nghiệm thu ngày 21–22/11. Ngày commit **không** chứng minh thời điểm chạy GPU hay thời điểm tạo báo cáo. Hãy đối chiếu báo cáo canary có ngày, source checkout, SHA-256 WAV và CI run ID để xác định provenance.

Dùng README và `notebooks/tts_api_demo.ipynb` từ phiên bản mã nguồn bạn định chạy.

| Mã nguồn | Cách xác định |
| --- | --- |
| Release `v1.0.0` | Chạy `git rev-parse 'v1.0.0^{commit}'`. Dùng README và notebook từ tag đó. GitHub Release và annotated tag ghi commit phát hành. |
| `main` hoặc checkout khác | Chạy `git rev-parse HEAD`. Làm theo README và mở notebook trong chính checkout đó. |
| Nghiệm thu GPU | Dùng mã nguồn và cấu hình của từng đợt canary ở trên, gồm `f438860898f996b3013687c050f32ec7bb03502d` cho MOSS/Vox và `4d6baf2b943caf34af42c6d15fbb4d5e2e18ac2a` cho Higgs HTTPS E2E. |

Đối chiếu tag trong bản clone bằng `git rev-parse 'v1.0.0^{commit}'`. Tag từng trỏ tới `cc431401081314590eaf79ce81b414988ed15003`. Commit canary cũ có thể vắng mặt trong lịch sử Git đã viết lại. Hãy so mã nguồn và cấu hình bạn dùng với canary đã ghi nhận trước khi trích dẫn kết quả. Các link GitHub Release và Actions có thể yêu cầu quyền truy cập repository. Người vận hành lưu WAV và hồ sơ nghiệm thu.

**Nhà cung cấp CI:** Cấu hình CI hiện tại sử dụng CircleCI. Các link GitHub Actions ở trên là bằng chứng lịch sử của từng source snapshot, không phải kết quả CircleCI. Cần xác minh riêng lượt chạy CircleCI trên release hiện tại.
