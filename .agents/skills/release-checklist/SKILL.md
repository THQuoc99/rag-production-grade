---
name: release-checklist
description: Dùng khi chuẩn bị phát hành, đánh giá khả năng triển khai hoặc kiểm tra kế hoạch rollback của một phiên bản.
---
# Kiểm tra trước phát hành

1. Đọc `playbook/release.md`, `docs/versions.md` và hồ sơ PR. Đối chiếu commit, mức rủi ro, CI, runtime và xác nhận cần thiết.
2. Điền `templates/release.md` cho phiên bản. Chỉ ra flag, nhóm canary, chỉ số, đường cơ sở, thời gian quan sát, ngưỡng dừng và người trực.
3. Kiểm bằng chứng diễn tập quay lại bản trước. Phân biệt rollback code và khôi phục dữ liệu. Thiếu bằng chứng hoặc quyền thì trả về danh sách thiếu.
4. Trả kết luận về mức sẵn sàng và phần chặn. Chỉ thao tác trên môi trường thật trong phạm vi được phép rõ ràng.
5. Khi có kết quả sau phát hành, ghi thời gian, sự cố, bằng chứng và phiên bản thực tế. Không đánh dấu phát hành chỉ từ kế hoạch.
