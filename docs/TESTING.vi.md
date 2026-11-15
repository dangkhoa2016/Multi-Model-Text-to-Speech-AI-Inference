# Kiểm thử và nghiệm thu

> 🌐 Language / Ngôn ngữ: [English](TESTING.md) | **Tiếng Việt**

Tạo môi trường Python riêng và cài các dependency phát triển từ thư mục gốc của repository. Các lệnh sau chỉ kiểm thử CPU, không cần GPU.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pytest -q
python -m ruff check .
python scripts/validate_notebook.py
python scripts/verify_source_checksums.py --check
```

CircleCI chạy bộ kiểm thử CPU trên Python 3.11–3.13 và một bài kiểm thử tích hợp PostgreSQL 16 / Redis 7 riêng bằng các dịch vụ Docker độc lập. Xem [cấu hình CI](../.circleci/config.yml). Kết nối repository với CircleCI và cấu hình kích hoạt theo push/tag nếu cần. GitHub Actions là [phương án dự phòng chỉ chạy thủ công](../.github/workflows/ci.yml) bằng workflow_dispatch; push và pull request không tự kích hoạt. Không dùng thông tin xác thực production. Badge CI trên README xác định nhà cung cấp, không chứng minh build thành công.

Nghiệm thu GPU là bước riêng và cần được cho phép. Một tác vụ GPU không chứng minh khả năng xử lý đồng thời, tính sẵn sàng cao hoặc quyền cung cấp Higgs TTS 3 dưới dạng dịch vụ cho bên thứ ba.

Xem [bằng chứng phát hành](RELEASE_EVIDENCE.vi.md).

## Kiểm thử notebook

Chạy các bài kiểm thử CPU cho notebook trong repository, gồm quota, dữ liệu riêng tư và khôi phục.

```bash
python -m pytest -q tests/test_notebook_workflow.py tests/test_notebook_three_examples.py tests/test_notebook_idempotency_recovery.py
```
