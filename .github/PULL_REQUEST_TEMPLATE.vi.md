# Mẫu Pull Request

> 🌐 Language / Ngôn ngữ: [English](PULL_REQUEST_TEMPLATE.md) | **Tiếng Việt**

## Mô tả

Tuân thủ [Quy tắc ứng xử](CODE_OF_CONDUCT.vi.md) ([English](CODE_OF_CONDUCT.md)).
Mô tả thay đổi, model/API bị ảnh hưởng và hành vi người dùng.

## Kiểm thử

- [ ] Ruff, CPU pytest, notebook validator và source checksums PASS.
- [ ] Cập nhật đồng bộ tài liệu EN/VI.
- [ ] Có source SHA và bằng chứng theo từng model nếu thay đổi GPU.
- [ ] Không chứa credentials, checkpoints hoặc audio riêng tư.
- [ ] Giữ cơ chế xác thực, phân quyền client và khôi phục request.

## Giấy phép

- [ ] Tuân thủ từng giấy phép model upstream, bao gồm Higgs TTS 3; không cờ cấu hình nào tự cấp thêm quyền.
