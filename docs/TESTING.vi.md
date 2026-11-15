# Kiểm thử và nghiệm thu

> 🌐 Language / Ngôn ngữ: [English](TESTING.md) | **Tiếng Việt**

Kiểm thử CPU: `python -m pytest -q`; Ruff: `ruff check .`; notebook validator: `python scripts/validate_notebook.py`; source checksums: `python scripts/verify_source_checksums.py --check`. CircleCI được cấu hình chạy ma trận CPU Python 3.11–3.13 và job tích hợp PostgreSQL 16 / Redis 7 riêng bằng Docker service tách biệt. Xem [cấu hình CI](../.circleci/config.yml). Kết nối repository với CircleCI, cấu hình trigger push/tag nếu cần và tắt GitHub Actions để tránh chạy trùng. Không dùng production credentials. Badge CI trong README chỉ xác định nhà cung cấp, không xác nhận build thành công.

Nghiệm thu GPU là bước riêng, không thể suy luận từ CPU CI. Một GPU canary không chứng minh tải nhiều replica, HA hoặc quyền hosted Higgs TTS 3.

Xem [bằng chứng phát hành](RELEASE_EVIDENCE.vi.md).
