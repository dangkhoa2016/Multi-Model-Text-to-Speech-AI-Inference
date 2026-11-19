# Kiểm chứng và phạm vi phát hành

> 🌐 Language / Ngôn ngữ: [English](RELEASE_EVIDENCE.md) | **Tiếng Việt**

Tài liệu trình bày các nội dung dự án kiểm chứng, cách tái lập kiểm tra và những kết quả phụ thuộc vào cấu hình triển khai của bạn.

## Suy luận GPU

Cả ba model đã được kiểm chứng khả năng tổng hợp giọng nói qua HTTPS có xác thực và tải WAV trên Modal L40S với từng cấu hình được kiểm tra riêng. Các số liệu phản ánh cấu hình của những lần chạy tương ứng, không chứng nhận suy luận GPU trên mọi revision mã nguồn hoặc bộ dependency sau đó. Hãy kiểm chứng độc lập cấu hình triển khai trước khi gửi job suy luận.

| Model | Runtime / GPU | Thời lượng | Tần số lấy mẫu | Định dạng | Kích thước WAV (byte) | Kết quả |
| --- | --- | ---: | ---: | --- | ---: | --- |
| MOSS-TTS-v1.5 | Runtime cố định phiên bản · L40S | 12,24 giây | 24.000 Hz | PCM16 mono | 587.564 | PASS |
| VoxCPM2 | Runtime cố định phiên bản · L40S | 3,04 giây | 48.000 Hz | PCM16 mono | 291.884 | PASS |
| Higgs TTS 3 | SGLang-Omni image bất biến · L40S · eager | 3,88 giây | 24.000 Hz | PCM16 mono | 186.284 | PASS |

### Tính toàn vẹn WAV

Các WAV của những lần chạy riêng lẻ dưới đây không được cung cấp dưới dạng tệp tải xuống công khai. Các mã SHA-256 đã ghi nhận không được liệt kê vì người đọc không có tệp tương ứng để tự kiểm chứng.


### Mẫu WAV MOSS bổ sung

Một lần tổng hợp MOSS-TTS-v1.5 có xác thực riêng trên Modal L40S tạo WAV PCM16 mono 9,68 giây ở 24.000 Hz (464.684 byte). Đây là một đầu ra riêng, không phải lần lặp mẫu 12,24 giây hay số đo độ trễ.

SHA-256 của WAV Higgs HTTPS và WAV standalone bên dưới được tính lại trực tiếp từ tệp gốc còn lưu giữ. Mã băm của MOSS và VoxCPM2 là giá trị đã ghi nhận; không còn WAV gốc để tính lại.

### Thời gian xử lý và suy luận độc lập của Higgs TTS 3

Lần chạy HTTPS trên L40S với chế độ khởi động eager ghi nhận các số đo sau cho WAV dài 3,88 giây:

| Chỉ số | Giá trị |
| --- | ---: |
| Thời gian chờ hàng đợi | 4.573 ms |
| Thời gian worker | 145.346 ms |
| Thời gian suy luận | 38.070 ms |
| Tổng thời gian | 150.087 ms |
| Hệ số thời gian thực (RTF) suy luận | 9,81 |
| RTF theo thời gian worker | 37,46 |
| RTF đầu cuối | 38,68 |

RTF là thời gian xử lý tương ứng chia cho thời lượng âm thanh; giá trị thấp hơn biểu thị xử lý nhanh hơn so với độ dài đầu ra. Thời gian worker đã bao gồm thời gian suy luận, vì vậy không cộng các số đo này với nhau. Tổng thời gian bao gồm nhiều bước ngoài suy luận model. API tính `usage.realtime_factor` bằng `timing.inference_ms / (audio_duration_seconds * 1000)` (làm tròn đến bốn chữ số thập phân). Với mẫu này, tỷ lệ tương ứng là 9,8119; RTF theo thời gian worker dùng 145.346 ms, còn RTF đầu cuối dùng 150.087 ms. Đây là các tỷ lệ tính từ số đo, không phải các trường API được ghi nhận bổ sung.

Một lần chạy Higgs độc lập trên L40S đã vượt qua kiểm tra CUDA kernel và checkpoint, tạo WAV PCM16 mono dài 4,32 giây ở 24.000 Hz (207.404 byte). Đây là bằng chứng kiểm chứng runtime độc lập, không phải một lần kiểm tra gateway HTTPS khác.

### Chỉ số tín hiệu WAV của Higgs

| Mẫu | Biên độ đỉnh (dBFS) | RMS (dBFS) | Số mẫu gần biên PCM16 | Tổng số mẫu |
| --- | ---: | ---: | ---: | ---: |
| HTTPS | -4,36 | -18,91 | 0 | 93.120 |
| Standalone | -9,38 | -23,44 | 0 | 103.680 |

Các giá trị được tính lại từ WAV gốc bằng [hàm phân tích WAV của API](../tts_inference/wav.py), lấy 32768 làm mức toàn thang. Trường `clipped_samples` đếm mẫu nằm trong một bước lượng tử tính từ hai biên PCM16 (từ 32766 trở lên hoặc từ -32767 trở xuống); tỷ lệ mẫu gần biên của cả hai WAV bằng 0. Mức dBFS được làm tròn đến hai chữ số thập phân như API. Đây là chỉ số biên độ tín hiệu, không phải độ lớn cảm nhận, bằng chứng không có mọi dạng méo tiếng hay đánh giá chất lượng giọng nói.

### Kết quả kiểm chứng API

Cấu hình MOSS và VoxCPM2 đạt **19/19 bài kiểm tra API**: trạng thái tác vụ hoàn thành, tải WAV có xác thực, metadata và SHA-256 WAV, gửi lại cùng khóa idempotency (HTTP 202, reused), thay đổi payload với cùng khóa (HTTP 409), cách ly client/owner và từ chối model bị tắt (HTTP 503). Kết quả áp dụng cho cấu hình được kiểm chứng, không chứng nhận mọi model hay chế độ notebook.

Lần kiểm tra HTTPS Higgs riêng biệt cũng xác nhận tải âm thanh có xác thực (HTTP 200), từ chối tải âm thanh không xác thực (HTTP 401) và gửi lại cùng khóa idempotency (HTTP 202, reused, cùng mã tác vụ). Các kiểm tra này không nằm trong tổng số kiểm tra MOSS/VoxCPM2.

Chưa có dữ liệu đầu vào/tham số và số đo thời gian tương ứng của MOSS và VoxCPM2, số đo thời gian Higgs standalone hay bộ nhớ GPU cực đại của các mẫu này. Không ước tính các số đo còn thiếu. Thời lượng âm thanh không phải độ trễ suy luận; các mẫu không phải benchmark đối chứng.

Cấu hình Higgs sử dụng `--tts_engine.engine.disable_cuda_graph true` qua `TEXT_TO_SPEECH_SGLANG_OMNI_STARTUP_ARGS`. Kết quả này không xác nhận chế độ khởi động CUDA Graph mặc định. Mỗi model có điều kiện giấy phép riêng.

Các số liệu mô tả từng lần tổng hợp và tệp WAV được tạo, không phải so sánh đối chứng về độ trễ, thông lượng hay chất lượng giọng nói. Kết quả GPU chỉ áp dụng cho cấu hình được kiểm chứng; không chứng nhận toàn bộ mã nguồn bản phát hành hiện tại, mọi tùy chọn model hoặc cấu hình triển khai khác. Báo cáo và tệp WAV gốc không được phân phối cùng mã nguồn.

## Kiểm chứng notebook Kaggle

Chạy thử interactive và Batch với thông tin xác thực hợp lệ đều xác nhận protected GET, ba model được bật và kế hoạch ba tác vụ, không gửi POST. Hai lần chạy Batch riêng khi thiếu URL hoặc Bearer token đều dừng với lỗi cấu hình tương ứng, không yêu cầu nhập liệu. Các ca thiếu cấu hình sử dụng CPU và tắt Internet.

Hai lần chạy suy luận qua gateway đã hoàn tất 3/3 tác vụ Quick và 18/18 tác vụ Multilingual. Đã kiểm tra 21 lần xuất hiện WAV nhúng, không phải 21 WAV khác nhau. Cả hai chế độ dùng tùy chọn suy luận mặc định (model_config = {}). Tất cả WAV là PCM16 mono; MOSS và Higgs ở 24 kHz, VoxCPM2 ở 48 kHz.

### Nội dung đầu vào

Quick dùng ví dụ 1; Multilingual dùng cả sáu ví dụ cho từng model.

**1. Tiếng Việt tự nhiên (148 ký tự)**

> Xin chào! Hôm nay là một ngày tuyệt vời để bắt đầu một hành trình mới. Hãy cùng nhau khám phá những điều thú vị mà trí tuệ nhân tạo có thể mang lại.

**2. Giới thiệu tiếng Anh (157 ký tự)**

> Welcome to the next generation of artificial intelligence. With just a few lines of code, you can transform ordinary text into natural and expressive speech.

**3. Chuyển đổi Việt–Anh (181 ký tự)**

> Xin chào các bạn! Today, we're going to explore the power of artificial intelligence. Với công nghệ Text-to-Speech, chúng ta có thể biến văn bản thành giọng nói. Isn't that amazing?

**4. Lời chào quốc tế (92 ký tự)**

> Hello, everyone! 大家好，欢迎来到人工智能的世界。こんにちは、皆さん。Welcome to our multilingual speech demonstration.

**5. Số và thuật ngữ kỹ thuật (146 ký tự)**

> Hệ thống sử dụng FastAPI, PostgreSQL và Redis. Phiên bản 1.0.0 hỗ trợ 3 AI models. Ví dụ giả định: chi phí 12,50 USD, thời gian phản hồi 2,5 giây.

**6. Kể chuyện (423 ký tự)**

> Ngày xửa ngày xưa, tại một ngôi làng nhỏ dưới chân núi, có một cậu bé luôn mơ ước khám phá thế giới. Một buổi sáng, khi tia nắng đầu tiên xuyên qua khung cửa sổ, cậu nghe tiếng nhạc kỳ lạ từ khu rừng. Cậu bước ra ngoài, men theo con đường nhỏ và nhìn thấy một chú chim đang đậu trên cành cây. Chú chim khẽ nghiêng đầu, như muốn mời cậu đi cùng. Cậu mỉm cười, quay về lấy chiếc túi nhỏ rồi bắt đầu chuyến phiêu lưu của mình.

21 mẫu WAV gốc từ hai bộ benchmark Quick và Multilingual được cung cấp trong [tài nguyên phát hành v1.0.0](https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/releases/tag/v1.0.0), cùng văn bản đầu vào tương ứng, số liệu thời gian xử lý, hướng dẫn nghe song ngữ và mã kiểm tra SHA-256. Người đọc có thể nghe và kiểm tra độc lập tính toàn vẹn của tệp. Các mẫu phục vụ nghiên cứu phi thương mại và giáo dục theo điều khoản trong NOTICE.txt đi kèm. Các bảng bên dưới trình bày số liệu đã ghi nhận, không phải bảng xếp hạng chất lượng giọng nói hay hiệu năng suy luận trong điều kiện kiểm soát.

### Quick

| Model | Ví dụ | Thời lượng (s) | WAV (byte) | Suy luận (ms) | RTF | Chờ hàng đợi (ms) | Worker (ms) | Đầu cuối (ms) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MOSS | 1 | 9.28 | 445484 | 50736 | 5.4672 | 4692 | 176608 | 181540 |
| Higgs | 1 | 8.00 | 384044 | 47306 | 5.9132 | 655 | 227030 | 227894 |
| VoxCPM2 | 1 | 10.56 | 1013804 | 6569 | 0.6221 | 694 | 253474 | 254529 |

| Model | Ví dụ | RMS (dBFS) | Peak (dBFS) | Near-clip |
| --- | --- | --- | --- | --- |
| MOSS | 1 | -29.02 | -7.14 | 0 |
| Higgs | 1 | -22.26 | -6.95 | 0 |
| VoxCPM2 | 1 | -18.90 | -0.10 | 0 |

### Multilingual

| Model | Ví dụ | Thời lượng (s) | WAV (byte) | Suy luận (ms) | RTF | Chờ hàng đợi (ms) | Worker (ms) | Đầu cuối (ms) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MOSS | 1 | 8.32 | 399404 | 43889 | 5.2751 | 3820 | 155358 | 159382 |
| MOSS | 2 | 10.16 | 487724 | 3871 | 0.3810 | 963 | 3994 | 5165 |
| MOSS | 3 | 13.52 | 649004 | 4881 | 0.3610 | 771 | 4989 | 5991 |
| MOSS | 4 | 8.00 | 384044 | 3208 | 0.4010 | 781 | 3300 | 4268 |
| MOSS | 5 | 14.48 | 695084 | 5290 | 0.3653 | 843 | 5454 | 6545 |
| MOSS | 6 | 29.44 | 1413164 | 9888 | 0.3359 | 752 | 10079 | 11190 |
| Higgs | 1 | 8.00 | 384044 | 48469 | 6.0586 | 812 | 153489 | 154491 |
| Higgs | 2 | 11.64 | 558764 | 7506 | 0.6448 | 987 | 7597 | 8803 |
| Higgs | 3 | 11.56 | 554924 | 7525 | 0.6510 | 803 | 7618 | 8636 |
| Higgs | 4 | 11.88 | 570284 | 7672 | 0.6458 | 777 | 7752 | 8744 |
| Higgs | 5 | 13.84 | 664364 | 8711 | 0.6294 | 849 | 8808 | 9904 |
| Higgs | 6 | 27.32 | 1311404 | 16726 | 0.6122 | 806 | 16857 | 18013 |
| VoxCPM2 | 1 | 8.32 | 798764 | 5096 | 0.6125 | 874 | 33520 | 34659 |
| VoxCPM2 | 2 | 9.76 | 937004 | 4922 | 0.5043 | 862 | 5045 | 6208 |
| VoxCPM2 | 3 | 10.08 | 967724 | 5081 | 0.5041 | 799 | 5206 | 6287 |
| VoxCPM2 | 4 | 9.60 | 921644 | 4801 | 0.5001 | 805 | 4929 | 6011 |
| VoxCPM2 | 5 | 13.12 | 1259564 | 6755 | 0.5149 | 836 | 6909 | 8086 |
| VoxCPM2 | 6 | 26.40 | 2534444 | 13761 | 0.5212 | 829 | 14767 | 16140 |

| Model | Ví dụ | RMS (dBFS) | Peak (dBFS) | Near-clip |
| --- | --- | --- | --- | --- |
| MOSS | 1 | -26.84 | -10.10 | 0 |
| MOSS | 2 | -21.19 | -2.50 | 0 |
| MOSS | 3 | -16.32 | -0.00 | 17 |
| MOSS | 4 | -19.44 | -2.68 | 0 |
| MOSS | 5 | -17.14 | -2.19 | 0 |
| MOSS | 6 | -24.03 | -4.64 | 0 |
| Higgs | 1 | -22.26 | -6.95 | 0 |
| Higgs | 2 | -16.71 | -2.28 | 0 |
| Higgs | 3 | -16.63 | -2.19 | 0 |
| Higgs | 4 | -19.60 | -5.56 | 0 |
| Higgs | 5 | -20.42 | -5.24 | 0 |
| Higgs | 6 | -14.29 | -0.00 | 19 |
| VoxCPM2 | 1 | -16.16 | -1.27 | 0 |
| VoxCPM2 | 2 | -22.67 | -1.41 | 0 |
| VoxCPM2 | 3 | -20.58 | -3.04 | 0 |
| VoxCPM2 | 4 | -22.99 | -4.21 | 0 |
| VoxCPM2 | 5 | -21.03 | -3.32 | 0 |
| VoxCPM2 | 6 | -17.08 | -4.94 | 0 |

### Phạm vi đo lường

Multilingual tạo 245,44 giây audio, 15.491.352 byte WAV, với 16/18 inference RTF dưới 1. Tổng thời gian từng tác vụ không phải thời gian chạy notebook; worker wall bao gồm inference. Không đủ telemetry để xác định cold/warm start, GPU cụ thể, peak VRAM, chi phí hoặc SHA backend đang triển khai.

SHA-256 và chỉ số tín hiệu được đối chiếu từ WAV nhúng đã giải mã, không phải từ tệp export độc lập. Hai mẫu Multilingual có near-clip (MOSS ví dụ 3: 17; Higgs ví dụ 6: 19, gồm 18 mẫu tại biên PCM16); đây không phải kết luận về méo tiếng cảm nhận được. Giữ nguyên WAV gốc, không normalization hoặc hậu xử lý. Người dùng tự đánh giá chất lượng giọng nói. Các kết quả minh họa vận hành, không phải kiểm chứng GPU theo đúng SHA phát hành hay xếp hạng tốc độ/chất lượng trong điều kiện kiểm soát.

## Kiểm chứng khả năng chạy notebook nguyên bản

> Kết quả lịch sử trước thiết kế cấu hình chỉ trong cell đầu tiên; không phải kết quả source hiện tại.

| Phạm vi | Kết quả |
| --- | --- |
| Kiểm thử CPU | 513 thành công, 3 bỏ qua |
| Jupyter, Full dry run | 17/17 cell code, 0 POST |
| Jupyter, Full CPU mock | 17/17 cell code, 24/24 tác vụ (8/model) |
| WAV mock | 24/24 đầu ra nhúng và xuất giống nhau từng byte |
| ZIP mock | 28/28 file, 27/27 checksum |
| Cấu hình ngoài | Kiểm tra nguồn thiết lập, chặn tác vụ có phí nếu không đọc được chế độ, không in dữ liệu riêng tư |
| Biểu đồ tùy chọn | Lỗi biểu đồ không chặn xuất kết quả |

Các lượt chạy Jupyter dùng notebook nguyên bản, cấu hình ngoài và gateway mock CPU trên cùng máy. WAV mock là âm thanh im lặng; các kết quả này kiểm chứng quy trình client, không phải chất lượng TTS hay chạy GPU. Các số đo GPU ở trên áp dụng cho cấu hình đã ghi nhận.

## Kiểm chứng API và CPU

Bộ kiểm thử CPU kiểm tra hợp đồng model, xác thực, cách ly client, xử lý job bền vững, idempotency, giới hạn request, khôi phục an toàn và quy trình notebook. CircleCI kiểm tra Python 3.11–3.13 và tích hợp PostgreSQL/Redis. Xem [cấu hình CI](../.circleci/config.yml) và [bản phát hành](https://github.com/dangkhoa2016/Multi-Model-Text-to-Speech-AI-Inference/releases/tag/v1.0.0) để biết kết quả của phiên bản phát hành.

## Tái lập kiểm tra

- Làm theo [hướng dẫn kiểm thử](TESTING.vi.md) để chạy kiểm tra CPU trên máy cá nhân.
- Làm theo [hướng dẫn triển khai](DEPLOYMENT.vi.md) để cấu hình gateway, worker và xác minh checkpoint.
- Dùng [notebook API demo](../notebooks/tts_api_demo.ipynb) để chủ động gửi job tổng hợp giọng nói, tải WAV và xem các chỉ số API đo được. Chạy GPU có thể phát sinh chi phí. CPU mock chỉ tạo WAV im lặng.

## Phạm vi và giới hạn

Dự án không chứng nhận chất lượng giọng nói chủ quan, độ nhất quán voice cloning, thông lượng, tính sẵn sàng cao hoặc dịch vụ hoạt động liên tục. Việc sử dụng giọng tham chiếu cần sự đồng ý phù hợp và quyền do người vận hành cấp. Xem [giấy phép model](../MODEL_LICENSES.vi.md) trước khi sử dụng.

## Xác định phiên bản mã nguồn

Dùng README và notebook tương ứng với bản checkout. Chạy `git rev-parse 'v1.0.0^{commit}'` cho bản phát hành hoặc `git rev-parse HEAD` cho mã nguồn đang sử dụng. Đối chiếu commit với các kiểm tra CI tương ứng và tự kiểm chứng cấu hình GPU triển khai của bạn.
