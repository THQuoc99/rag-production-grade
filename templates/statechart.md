# [Feature ID] · Máy trạng thái từ góc nhìn người dùng

**Ví dụ để thay thế** cho một thao tác gửi yêu cầu. Sửa tên trạng thái, sự kiện và hành vi theo feature map. Với mỗi mũi tên, gắn ca kiểm chứng.

```mermaid
stateDiagram-v2
    [*] --> SanSang
    SanSang --> DangGui: Gửi dữ liệu hợp lệ
    DangGui --> KetQua: Thành công
    DangGui --> BaoLoi: Lỗi
    BaoLoi --> DangGui: Thử lại
    KetQua --> SanSang: Nhập mới
    BaoLoi --> SanSang: Sửa đầu vào
```

| Trạng thái trước | Sự kiện và điều kiện | Trạng thái sau | Tác dụng phụ | Điều phải thấy | Test và bằng chứng |
|---|---|---|---|---|---|
| Đang gửi | Người dùng bấm gửi lần nữa | Đang gửi | Không tạo yêu cầu trùng | Vẫn hiển thị tiến trình | [điền] |

Ghi trạng thái khởi đầu/kết thúc, hành động bị cấm, timeout, hủy, thử lại, phản hồi muộn và bất biến. Đối chiếu với ảnh hoặc log thật. Với mức cao, ghi riêng contract hoặc mô hình, phạm vi đã kiểm và phản ví dụ nếu có.
