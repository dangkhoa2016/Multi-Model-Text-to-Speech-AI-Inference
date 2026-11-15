# Giấy phép model và runtime

> 🌐 Language / Ngôn ngữ: [English](MODEL_LICENSES.md) | **Tiếng Việt**

Giấy phép MIT của dự án chỉ áp dụng cho mã nguồn và tài liệu gốc, không cấp quyền tự động đối với checkpoint, dependency hoặc âm thanh được tạo.

| Model | Upstream | Giấy phép | Điều kiện sử dụng |
|---|---|---|---|
| MOSS-TTS-v1.5 | [OpenMOSS-Team/MOSS-TTS-v1.5](https://huggingface.co/OpenMOSS-Team/MOSS-TTS-v1.5) | Apache-2.0 | Tuân thủ điều khoản upstream |
| Higgs TTS 3 | [bosonai/higgs-tts-3-4b](https://huggingface.co/bosonai/higgs-tts-3-4b) | Boson Higgs TTS 3 Research and Non-Commercial License | Nghiên cứu/benchmark đủ điều kiện được phép; cung cấp model cho bên thứ ba qua hosted API cần giấy phép thương mại riêng bằng văn bản |
| VoxCPM2 | [openbmb/VoxCPM2](https://huggingface.co/openbmb/VoxCPM2) | Apache-2.0 | Tuân thủ giấy phép, không mạo danh |

Các runtime như SGLang-Omni, VoxCPM, PyTorch và codec có giấy phép riêng; cần kiểm tra dependency và các layer của container trước khi phân phối image.

Giấy phép Boson cho phép nghiên cứu, benchmark và đánh giá phi thương mại đủ điều kiện; việc thuê GPU **không tự biến nghiên cứu đó thành sử dụng thương mại**. [Creator Use Grant](https://huggingface.co/bosonai/higgs-tts-3-4b/blob/main/LICENSE) riêng có thể cho phép sáng tạo và kiếm tiền từ nội dung đủ điều kiện, với yêu cầu ghi công và các điều kiện liên quan; **không mặc nhiên cấp quyền cung cấp model qua ứng dụng, API hay dịch vụ hosted cho bên thứ ba**. Production, sử dụng thương mại hoặc cung cấp hosted API/dịch vụ ngoài phạm vi được cấp phép cần giấy phép thương mại riêng bằng văn bản. Không có biến môi trường hoặc cờ cấu hình nào tự tạo ra quyền sử dụng.

Clone giọng cần sự đồng ý của người nói và quyền sử dụng bản ghi âm/giọng tham chiếu. `reference_consent` chỉ là lời khai từ client, không phải xác minh độc lập về sự đồng ý của người có giọng nói. Không sử dụng hệ thống để mạo danh, lừa đảo, thao túng bầu cử hoặc thực hiện hành vi trái pháp luật.
