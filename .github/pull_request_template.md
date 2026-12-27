## Mục tiêu và thay đổi

Task […] · Feature ID […] · Commit […] · Mức [thấp/vừa/cao] vì […]

Mục tiêu đã xác nhận […] · Thay đổi chính […] · Ngoài phạm vi […]

## Bằng chứng theo tiêu chí

| Tiêu chí | Lệnh và môi trường | Kỳ vọng | Thực tế và mã thoát | Log hoặc hình đã che dữ liệu |
|---|---|---|---|---|
| Verify | […] | Xanh | Chưa chạy | […] |
| E2E và app thật | […] | […] | Chưa chạy | […] |

- Ảnh trước/sau hoặc video, statechart và test mới → […]
- Mức cao cần kế hoạch đã duyệt, property test, mô hình hoặc contract và kết quả → […]
- P9 trước thiết kế, repo, kho gói, URL GitHub, bản, giấy phép và quyết định hoặc lý do miễn → […]
- Skill đã dùng, review code, kiểm tra bảo mật khi áp dụng, phát hiện còn mở → […]
- Bug, test hồi quy, lỗi lặp và rule ngăn tái diễn → […]
- Flag, canary, rollback, migration và rủi ro còn lại → […]

## Trước khi merge

- [ ] Đã xác nhận phạm vi và phân loại đúng mức rủi ro.
- [ ] Verify và CI thành công trên đúng commit.
- [ ] Chạy app thật, bằng chứng đủ theo feature map và mức rủi ro.
- [ ] Không né lint, nới cấu hình hoặc dùng workaround chưa duyệt.
- [ ] Có quyết định khảo sát và kiểm tra giấy phép khi áp dụng.
- [ ] Có test hồi quy cho bug và kiểm tra mới cho lỗi lặp.
- [ ] Có phê duyệt của người theo mức rủi ro. Ghi lý do cho các mục không áp dụng.

## Hiệu lực bằng chứng

- Base và HEAD đã chạy […] · HEAD hiện tại […] · Bằng chứng đúng bản […]
- Ca tái hiện và đối chứng […] · Tự rà hay kiểm độc lập […] · Người kiểm […]
- [ ] Sau thay đổi cuối, đã kiểm lại phần bị ảnh hưởng và CI đúng bản. Mục chưa đạt hoặc chưa áp dụng có lý do rõ ràng.
