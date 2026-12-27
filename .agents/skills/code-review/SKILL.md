---
name: code-review
description: Dùng khi cần review một diff, pull request hoặc thay đổi trước khi merge, mặc định chỉ đọc.
---
# Review code

1. Xác định phạm vi diff, commit gốc và tiêu chí nghiệm thu. Nếu chưa có Git, ghi phạm vi file được cung cấp. Không tự sửa mã, xác nhận thay người hoặc merge.
2. Đọc các nơi gọi và test bị ảnh hưởng, xét tính đúng, nhánh lỗi, tương thích ngược, ranh giới, tác dụng phụ, migration, chi phí và rủi ro. Kiểm các phép kiểm vừa bị nới.
3. So kỳ vọng với bằng chứng thật. Khi có dữ liệu, auth, thanh toán, tích hợp bên ngoài hoặc thay đổi nhạy cảm, dùng security-review. Yêu cầu người duyệt theo mức rủi ro.
4. Mỗi phát hiện ghi mức độ, file và vị trí, điều kiện xảy ra, hậu quả, đề xuất thay đổi tối thiểu và ca test chứng minh. Tách nhận định chưa xác minh khỏi lỗi chắc chắn.
5. Trả lỗi nghiêm trọng trước, sau đó thiếu bằng chứng và kết luận. Không có phát hiện vẫn phải ghi phạm vi đã đọc. Nếu đã viết code, ghi rõ đây là tự rà soát.
