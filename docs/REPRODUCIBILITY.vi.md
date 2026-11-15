# Tái lập kết quả

> 🌐 Language / Ngôn ngữ: [English](REPRODUCIBILITY.md) | **Tiếng Việt**

## Lưu hồ sơ thử nghiệm có thể tái lập

Với mỗi phép kiểm chứng GPU được cho phép, lưu commit mã nguồn, phiên bản model/checkpoint, khóa phiên bản dependency và mã băm image runtime, phiên bản CUDA, loại GPU, ngôn ngữ/văn bản đầu vào (chỉ khi được phép), tham số yêu cầu, thời gian chờ/suy luận/worker/tổng thời gian, thời lượng/định dạng/kích thước WAV và SHA-256. Ghi rõ số đo không có. Không đưa thông tin xác thực, văn bản riêng tư hay giọng tham chiếu vào tài liệu công khai. Mã băm WAV xác minh tệp giống nhau từng byte, không chứng minh quá trình tổng hợp có tính tất định.

## Xác minh tính toàn vẹn mã nguồn và runtime

Các dependency của MOSS và VoxCPM2 được phân phối dưới dạng tệp khóa phiên bản nhị phân nén XZ. Công cụ kiểm tra khôi phục nguyên vẹn từng byte của tệp requirement gốc và đối chiếu SHA-256 trước khi Modal hoặc uv sử dụng. Mã băm của từng wheel vẫn bắt buộc; dữ liệu lỗi bị từ chối an toàn.

Tại thư mục gốc repository, sau khi chuẩn bị môi trường phát triển như trong [hướng dẫn kiểm thử](TESTING.vi.md):

```bash
git rev-parse HEAD
python scripts/verify_source_checksums.py --check
python -m pytest -q
```

CI trên CPU không xác nhận suy luận GPU. Xem [hướng dẫn triển khai](DEPLOYMENT.vi.md) để thực hiện phép kiểm chứng GPU được chấp thuận riêng, và [bằng chứng phát hành](RELEASE_EVIDENCE.vi.md) về phạm vi số đo. Không tự gửi lại tác vụ GPU chưa rõ kết quả.
