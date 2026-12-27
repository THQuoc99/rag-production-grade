---
name: independent-verification
description: Dùng cho lượt kiểm tra chéo trước bàn giao hoặc khi bản vá thay đổi. Đối chiếu hành vi trên đúng commit và ghi rõ kiểm tra độc lập hay tự rà soát.
---
# Kiểm chứng độc lập

1. Lấy yêu cầu đã chốt, ca thất bại, commit nền, HEAD đề nghị, vùng thay đổi, môi trường, tiêu chí và dữ liệu thử an toàn. Đọc templates/review-evidence.md. Nếu là tác giả hoặc chỉ tiếp tục phiên tác giả, ghi TỰ RÀ SOÁT.
2. Kiểm ở bản sao riêng khi có quyền. Trước khi xem kết luận của tác giả, viết dự đoán, chọn hành vi có khả năng sai nhất và một ca đối chứng. Không sửa code, test, dữ liệu gốc hoặc tiêu chí trong lượt này.
3. Dùng cùng thao tác hoặc giao diện thực, tự chạy lệnh đã rà soát, kiểm đầu ra và tác dụng phụ. So với bản nền nếu có nghi vấn. Kiểm cả nhánh lân cận. Đối chiếu CI và bằng chứng đúng SHA. Chỉ đọc diff thì giới hạn kết luận ở phần đã đọc.
4. Trả CHẶN, CHƯA ĐỦ BẰNG CHỨNG hoặc ĐỦ ĐỂ XIN DUYỆT. Nêu cách tái hiện, tác động, vị trí, lệnh, quan sát và chỗ chưa kiểm. Chuyển lỗi lại cho tác giả. Nếu SHA thay đổi, kết quả cũ là lịch sử. Rà diff mới, chạy lại phần ảnh hưởng và lấy CI hiện hành.
5. Không tự duyệt PR. Muốn xác nhận độc lập cần người khác hoặc một agent độc lập đã được phép, có kết quả thực. Vùng rủi ro cao luôn cần người duyệt.
