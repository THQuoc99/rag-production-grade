---
name: systematic-debugging
description: Dùng khi gặp lỗi, test đỏ, hành vi không ổn định hoặc sự cố tái diễn trong ứng dụng được giao.
---
# Chẩn đoán có bằng chứng

1. Ghi hành vi mong muốn, quan sát được, phiên bản, dữ liệu giả tối thiểu và điều kiện tái hiện. Giữ nguyên thay đổi đang dở của người dùng.
2. Khoanh vùng đầu tiên nơi dữ liệu hoặc trạng thái đi lệch. So với một ca đúng. Liệt kê giả thuyết theo bằng chứng, mỗi lần chỉ thay một yếu tố.
3. Viết test tái hiện đỏ, xác nhận nguyên nhân với một đối chứng. Nếu chưa tái hiện được, nêu rõ giới hạn và dữ liệu chẩn đoán còn thiếu đã loại bí mật.
4. Sửa tối thiểu ở nơi gây lỗi. Chạy lại test, kiểm nhánh liền kề, rồi verify. Nếu tái diễn lần hai, theo playbook/recurrence.md và xem add-lint-rule.
5. Ghi vào task nguyên nhân, đối chứng, đường dẫn test và cách phát hiện sớm về sau.
