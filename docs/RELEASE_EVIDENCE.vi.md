# Kiểm chứng và phạm vi phát hành

> 🌐 Language / Ngôn ngữ: [English](RELEASE_EVIDENCE.md) | **Tiếng Việt**

Tài liệu trình bày các nội dung dự án kiểm chứng, cách tái lập kiểm tra và những kết quả phụ thuộc vào cấu hình triển khai của bạn.

## Suy luận GPU

Cả ba model đã được kiểm chứng khả năng tổng hợp giọng nói qua HTTPS có xác thực và tải WAV trên Modal L40S với từng cấu hình được kiểm tra riêng.

| Model | Runtime / GPU | Thời lượng | Tần số lấy mẫu | Định dạng | Kích thước WAV (byte) | Kết quả |
| --- | --- | ---: | ---: | --- | ---: | --- |
| MOSS-TTS-v1.5 | Runtime cố định phiên bản · L40S | 12,24 giây | 24.000 Hz | PCM16 mono | 587.564 | PASS |
| VoxCPM2 | Runtime cố định phiên bản · L40S | 3,04 giây | 48.000 Hz | PCM16 mono | 291.884 | PASS |
| Higgs TTS 3 | SGLang-Omni image bất biến · L40S · eager | 3,88 giây | 24.000 Hz | PCM16 mono | 186.284 | PASS |

### Tính toàn vẹn WAV

| Model | SHA-256 |
| --- | --- |
| MOSS-TTS-v1.5 | `37c0b21b782040ce34efd8e8f1611d2bd61998411ee444f33de6303aec5743cf` |
| VoxCPM2 | `8e3cb530aef6b8108cdf7508c1f68576c23f4b84efebf74566028ab9edbda9ac` |
| Higgs TTS 3 | `5b672c5916f48cbe9151b23c18acb1527d1fda1d2ccb116f9ae76e1926633032` |

### Mẫu WAV MOSS bổ sung

Một lần tổng hợp MOSS-TTS-v1.5 có xác thực riêng trên Modal L40S tạo WAV PCM16 mono 9,68 giây ở 24.000 Hz (464.684 byte). SHA-256 ghi nhận: `f30497bb3d54545abd99cada06d55a603794ebfb74a62e145de0654f4f94acce`. Đây là một đầu ra riêng, không phải lần lặp mẫu 12,24 giây hay số đo độ trễ.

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

Một lần chạy Higgs độc lập trên L40S đã vượt qua kiểm tra CUDA kernel và checkpoint, tạo WAV PCM16 mono dài 4,32 giây ở 24.000 Hz (207.404 byte). SHA-256: `71a9dcb3fd8f3511a74e4cd5cfb797accca0105beb8b947e9e083d099547e143`. Đây là bằng chứng kiểm chứng runtime độc lập, không phải một lần kiểm tra gateway HTTPS khác.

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

### Quick

| Model | Ví dụ | Thời lượng (s) | WAV (byte) | Suy luận (ms) | RTF | Chờ hàng đợi (ms) | Worker (ms) | Đầu cuối (ms) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MOSS | 1 | 9.28 | 445484 | 50736 | 5.4672 | 4692 | 176608 | 181540 |
| Higgs | 1 | 8.00 | 384044 | 47306 | 5.9132 | 655 | 227030 | 227894 |
| VoxCPM2 | 1 | 10.56 | 1013804 | 6569 | 0.6221 | 694 | 253474 | 254529 |

| Model | Ví dụ | RMS (dBFS) | Peak (dBFS) | Near-clip | SHA-256 |
| --- | --- | --- | --- | --- | --- |
| MOSS | 1 | -29.02 | -7.14 | 0 | `8984a8027197d87c1d90ceb383fafc5127d2c90b2f13c00416013f10e6a8e817` |
| Higgs | 1 | -22.26 | -6.95 | 0 | `0e8b14f1320eb0ce7163b16db8b247ff604d250d0a594935f9550ee560e7f28a` |
| VoxCPM2 | 1 | -18.90 | -0.10 | 0 | `f2f43a122690ef331f359d8239ea4fe39a4544ec017778c5165109cd18a9eb93` |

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

| Model | Ví dụ | RMS (dBFS) | Peak (dBFS) | Near-clip | SHA-256 |
| --- | --- | --- | --- | --- | --- |
| MOSS | 1 | -26.84 | -10.10 | 0 | `37846225790dd0ee6607061b2150a9ceee40b245aa0bffbb5c77e766faad4667` |
| MOSS | 2 | -21.19 | -2.50 | 0 | `ac084a7252be8891e7e9accac07ab84c933a91d1988da82582022db0e90f0ad0` |
| MOSS | 3 | -16.32 | -0.00 | 17 | `53cc376f22825ab59b1c3d5d6c4b6052fa5ea74d115b854047ba18069de02d79` |
| MOSS | 4 | -19.44 | -2.68 | 0 | `8aa94285ad63bec3785d0d94d93f46a694a24fbddbb8c8e801665cbdfab82a62` |
| MOSS | 5 | -17.14 | -2.19 | 0 | `be4d3dfb21d69679fc00a72f79605fba0ba24a5b6022f95a58f3207a4a10af84` |
| MOSS | 6 | -24.03 | -4.64 | 0 | `4262b74e74531ecec6398584679eab548eb518ffc5007cd28e3289800f9a75ed` |
| Higgs | 1 | -22.26 | -6.95 | 0 | `0e8b14f1320eb0ce7163b16db8b247ff604d250d0a594935f9550ee560e7f28a` |
| Higgs | 2 | -16.71 | -2.28 | 0 | `faea2b9d8574863c95606f0524939bf0be5c627165be5740184928e874301c82` |
| Higgs | 3 | -16.63 | -2.19 | 0 | `1c2fdaa75d1000758f28bb2a7917c404d431278da3e2f807a07d33f59830f498` |
| Higgs | 4 | -19.60 | -5.56 | 0 | `d0b8cb283f513f909d6a117562607a3c44c29b08d18d08cbacabf8582e274877` |
| Higgs | 5 | -20.42 | -5.24 | 0 | `d8ca630a1a1f26db535b44750aa5d43a807d9d1acce92d4be9138576b1ead080` |
| Higgs | 6 | -14.29 | -0.00 | 19 | `f347db9da77e03f27716901356bdf7c7588b902c6a496895cb8790fedab3569d` |
| VoxCPM2 | 1 | -16.16 | -1.27 | 0 | `a5c8a24cd305411b90f6176b95071005b0680aef6f7598a822265255a5272fa1` |
| VoxCPM2 | 2 | -22.67 | -1.41 | 0 | `586ae321e63b1977369b161a34a24106c4f7afbabb781ac01dd46a25fdff4814` |
| VoxCPM2 | 3 | -20.58 | -3.04 | 0 | `3e0af5146c24d213ac583d3c185320e84627203dcb80686b2732e954e31a22e8` |
| VoxCPM2 | 4 | -22.99 | -4.21 | 0 | `acda2d03f834d84c40ec573a4d8fe204025614c582148fbab6e9c93333e81438` |
| VoxCPM2 | 5 | -21.03 | -3.32 | 0 | `7ce5c32f8ba6f1abed1155a6a07a72a10106d2dd2ab8c045be7711b192aee138` |
| VoxCPM2 | 6 | -17.08 | -4.94 | 0 | `5bbdc71427806c7895e86b9c148bbd1533dc231a53a2068bb99954473c82aaf4` |

### Phạm vi đo lường

Multilingual tạo 245,44 giây audio, 15.491.352 byte WAV, với 16/18 inference RTF dưới 1. Tổng thời gian từng tác vụ không phải thời gian chạy notebook; worker wall bao gồm inference. Không đủ telemetry để xác định cold/warm start, GPU cụ thể, peak VRAM, chi phí hoặc SHA backend đang triển khai.

SHA-256 và chỉ số tín hiệu được đối chiếu từ WAV nhúng đã giải mã, không phải từ tệp export độc lập. Hai mẫu Multilingual có near-clip (MOSS ví dụ 3: 17; Higgs ví dụ 6: 19, gồm 18 mẫu tại biên PCM16); đây không phải kết luận về méo tiếng cảm nhận được. Giữ nguyên WAV gốc, không normalization hoặc hậu xử lý. Người dùng tự đánh giá chất lượng giọng nói. Các kết quả minh họa vận hành, không phải kiểm chứng GPU theo đúng SHA phát hành hay xếp hạng tốc độ/chất lượng trong điều kiện kiểm soát.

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
