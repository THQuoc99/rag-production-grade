# Phát hành và hoàn tác

**Nguồn** · Lớp 5, mục 6.2, 9, 13.3–13.4 và 14.7 · trang 8, 11, 15, 21, 30.

Chuẩn bị [hồ sơ phát hành](../templates/release.md) trước khi tác động môi trường thật. Việc chuẩn bị kế hoạch không cấp quyền triển khai. Xác định ai quyết định tiếp tục, ai có thể dừng và bản nào có thể khôi phục.

## Trước khi phát hành

- [ ] Đúng commit, phiên bản, CI và bằng chứng từng luồng. Đã duyệt theo mức rủi ro.
- [ ] Có flag, giá trị an toàn, nhóm canary, cách phân nhóm và điều kiện mở rộng. Mức vừa/cao bắt buộc có cả flag và canary.
- [ ] Bật log, tracing, dashboard và thông báo. Chọn chỉ số lỗi, độ trễ và kết quả nghiệp vụ, đường cơ sở và ngưỡng dừng **trước** khi chạy.
- [ ] Đã thử rollback trên môi trường thử. Đo thời gian khôi phục. Nếu có migration, chứng minh tương thích ngược hoặc cách phục hồi dữ liệu đã kiểm.
- [ ] Đã chạy thử kịch bản smoke/fuzz sau phát hành trong môi trường thích hợp. Có người theo dõi và quyền triển khai đã được xác nhận.

## Khi triển khai đã được phép

1. Đưa phiên bản mới vào nhóm nhỏ đã chốt. Ghi mốc bắt đầu, kích thước nhóm và bản đối chứng.
2. Theo dõi đủ khoảng quan sát định trước. Đối chiếu cùng bộ chỉ số với nhóm đối chứng. Thiếu dữ liệu thì giữ nguyên phạm vi.
3. Nếu vượt ngưỡng hoặc phá bất biến, dừng mở rộng. Thực hiện phương án được phép như tắt flag hoặc quay về bản cũ. Nếu chưa có quyền, báo người phụ trách ngay. Không tự đảo migration có nguy cơ mất dữ liệu.
4. Chạy lại smoke/E2E cốt lõi, xác nhận lỗi và độ trễ về mức chấp nhận được, ghi thời gian phục hồi. Khi an toàn mới tăng tỷ lệ theo kế hoạch.
5. Sau phát hành, kiểm tra lại đường đi, giới hạn tần suất fuzz, tổng hợp sự cố và cập nhật [bảng phiên bản](../docs/versions.md), [chỉ số](metrics.md), task và thời điểm dọn flag.

## Trước khi giao việc song song

- [ ] Revert đạt ngưỡng nhiều tuần, tỷ lệ xanh lần đầu ổn định hoặc tăng và sự cố không tăng theo tốc độ.
- [ ] Không còn lỗi lặp thiếu kiểm tra. Có dữ liệu đủ để kết luận.
- [ ] Agent được giao quyền, worktree hoặc vùng ghi tách biệt. Có người hợp nhất và chạy verify tổng.
- [ ] Routine có danh sách quyền tối thiểu, giới hạn chi phí, thời gian, phạm vi, điều kiện dừng và log.
- [ ] Không giao đồng thời hai thay đổi xung đột schema, API hoặc lockfile khi chưa có phương án phối hợp.

Dùng Prompt 21 để kiểm bản giao của phiên dài. So lại HEAD với CI, bằng chứng và quyền phát hành. [Kế hoạch phiên](../templates/run-contract.md) không tự cho phép push, merge hoặc deploy.
