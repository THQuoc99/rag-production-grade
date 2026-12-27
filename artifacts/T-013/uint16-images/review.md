# Tự code/security review · unsigned16

Đã rà decoder, temporary Pillow codec entry, source schema/quality, DOCX preview/cache, image reader profile, API workflow và SourceLocator TS. Không Git, không review độc lập.

Bounds/byte/frame/pixel preflight giữ trước array/model. Chỉ mode unsigned16 một kênh và tag đã biết được chuyển qua uint32; signed/F/custom range-transfer fail closed, không ImageMath hay auto contrast. Dynamic range mapping có version, source metadata bị cấm trên native/PDF. Source preview DOCX rederive normalization từ raw asset và so lại metadata; source hash/quyền vẫn được route hiện có kiểm.

Pillow entry là thay đổi table tạm trong process decoder, không sửa package cài. Khóa quanh decode, chỉ đúng13.0.0 và baseline table match, restore trong finally; test có thành công/lỗi/version lạ và table equality. Contract private child là điều kiện cần; không quảng bá helper thành decoder dùng chung tùy ý trong API hoặc background thread. Future Pillow upgrade phải P17/review lại, không bỏ pin để giữ test xanh.

Metadata đi qua actual canonical→quality→approval→index/citation, không chỉ gắn vào decoder helper. Warning giảm bit depth và mandatory OCR review giữ nguyên; UI hiển thị description qua component generic, TS thêm type nullable. Optional guard được kiểm bằng subprocess giả lập thiếu Pillow, không uninstall dependency hoặc lấy skip làm inference proof. Không API1/SQL migration hoặc permission/provider change.

Không phát hiện lỗi chặn thêm trong scope đã kiểm31/31. Corpus scanner16 thật, màu/transfer nâng cao, model tiếng Việt và production/executor/independent acceptance còn mở; kiểm chức năng không thay clearance từ Q-026 dev-only.
