# Human review · P0 trước production DI

Hiện chưa có content correction, review policy engine, review issue/task hoặc approval record. Checkbox công bố cho khách hiện có thuộc publication/site, không phải approval extraction. Canonical review_status=not_started là trạng thái máy thật, không gán human_approved.

Đích Phase3 giữ sáu lớp bất biến theo Master16, original asset, machine extraction, correction draft, approved canonical revision, review history và approval record. Canonical snapshot T-008 là machine layer đầu tiên, không ghi đè khi sửa.

```mermaid
flowchart TD
 E[Canonical extraction] --> Q[Quality rules]
 Q --> P{Review policy theo hierarchy}
 P --> A[Auto approval nếu policy và chất lượng cho phép]
 P --> H[Needs review]
 H --> C[Reviewer đối chiếu original và sửa draft]
 C --> V[Revalidate affected blocks]
 V --> B{Còn blocking issue?}
 B -->|Có| H
 B -->|Không| O[Approve đúng content revision bằng OCC]
 A --> J[Durable approval event]
 O --> J
 J --> I[Chunk và index approved revision]
```

Organization/workspace/KB/type/document policy không được hạ mandatory của cấp trên. Legal/financial/critical_policy là ứng viên, chưa chốt category cụ thể. Smart mode mặc định trong đích, chưa có config giả cho mode này trong ứng dụng.

API phải kiểm quyền IT theo không gian ở mỗi save/approve/reject/suspend, CSRF, expected revision và source mapping. Thay sau approval tạo content revision mới, stale approval409, không index khi còn blocking/khác revision. Worker chờ review phải release lease/tài nguyên và resume bằng DB event bền vững, không polling GPU.

UI review ba vùng là việc DI-05, không đặt nút OCR/approve giả trong T-008. Không rollout Document Intelligence production trước các ca mandatory bypass, concurrent reviewer, revoke, suspend, correction immutable, audit và stale approval đạt.
