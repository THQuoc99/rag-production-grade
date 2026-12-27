# ADR-007 · Chất lượng và review trước chỉ mục

25/12/2026 · Q-024 giao triển khai Master còn lại; T-010/T-011 · rủi ro cao. Triển khai staging, không tự migrate production hoặc xóa original/active index.

## Tái dùng và P9

Repository đã có Pydantic strict canonical, snapshot immutable/source_units/chunk_evidence, SQL transaction/lease, HTTP quyền IT/tenant/KB/CSRF và Next design system. Chọn tái dùng chúng. Quality checks và review policy hierarchy là nghiệp vụ Master15/16, không cần framework workflow/LLM hoặc dependency mới. Không chọn Celery/Redis/newDB vì SQLqueue đã durable. P9 ngoại lệ tìm package: không thêm parser/numeric-correction model; dùng chuẩn Python/Pydantic hiện có, không chép mã ngoài.

T-010 chỉ triển khai quality report/rules và policy decision thật. Không giả định báo cáo đã enforce approval: gate downstream/correction/history/suspend là T-011, phải đạt trước rollout DI. Chưa có bộ dữ liệu/hiệu chuẩn OCR nên không tạo score/confidence/coverage hoặc tự đặt ngưỡng autoapproval. Smart Review có thể yêu cầu human review do các phép kiểm chưa đo; không gọi heuristic là accuracy.

## Contract T-010

GET /v1/documents/{doc}/versions/{rev}/quality-report có phiên IT quản lý đúng tenant/KB, phân trang và cùng safe-error convention. Đọc machine canonical hiện có; kiểm identity **và SHA** so metadata revision, so source_units cùng revision. Thiếu canonical trả404; canonical hỏng/mismatch trả503 che nội dung. Issue có ID ổn định, content revision fingerprint, version/block/source refs, severity, evidence thực, suggested action, retry eligibility và unresolved status. Không ghi hoặc sửa machine/source/index khi GET.

Pure engine kiểm Unicode/control, NFC/LF, duplicateblocks, numeric tokens chưa đối chứng, structure-size theo splitter hiện có và source snapshot completeness. Những thứ không chứng minh được (coverage, visible numeric correctness, reading order, layout/crosspage/visualgrounding) ghi unverified_checks, không gán pass hoặc tạo điểm số. Missing source là critical; parser/source validity không thay việc nhìn bản gốc.

Policy resolver thực thi hierarchy organization→workspace→KB→type→document và mandatory không bị override bởi automatic của cấp dưới. Report chưa đo hoặc có blocking issues không autoapprove. Chỉ quyết định, không tạo approval record ở T-010; T-011 phải ghi policyversion/approvedcontentrevision/OCC/audit và enforce retrieval.

## T-011 và rollback

Giữ machine, correction, approved revision, audit và approval riêng. Review approval khác publication. Owner migration cộng thêm; không rebuild jobs CHECK hiện tại để đặt trạng thái mới, trạng thái workflow độc lập/claim filtering phải được kiểm trước khi bật. No unapproved indexing/citations; approval event bền vững, không giữ worker đợi người. Sau approval sửa phải tạo revision mới, suspend chặn ngay tại authorization/retrieval. DB/worker/API/UI mới nâng cùng nhau, không cho binary cũ bypass trên schema đã bật review; rollback giữ data/bộ đọc và dừng nhận job mới nếu không đồng bộ.

Mọi lựa chọn cấp thấp chưa có code ở đây là kế hoạch, không công bố capability hoặc config. Model/runtime/dependency cần quyết định riêng theo P15/P17. Chưa có review độc lập; T-018 giữ gate trước production.
