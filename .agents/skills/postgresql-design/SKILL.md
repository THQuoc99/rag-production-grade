---
name: postgresql-design
description: Dùng khi có thay đổi truy vấn, dữ liệu, chỉ mục hoặc migration PostgreSQL.
---
# postgresql-design

1. Xác định chủ sở hữu dữ liệu, ràng buộc, transaction và truy vấn cần hỗ trợ. Kiểm cả trường hợp trùng, thiếu và cập nhật đồng thời.
2. Trên DB thử, kiểm migration từ bản cũ và cài mới, kế hoạch tương thích và phục hồi. Không đổi dữ liệu thật.
3. Nếu tối ưu, so kế hoạch truy vấn và thời gian trên dữ liệu đại diện. Ghi ảnh hưởng ghi và dung lượng trước khi đề nghị chỉ mục.
4. Gắn contract, property test, kế hoạch rollback và bằng chứng cho người review.
