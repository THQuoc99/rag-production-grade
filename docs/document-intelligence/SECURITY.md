# Security và giới hạn kiểm chứng

Tài sản là file gốc, canonical raw text, chunk/vector, quyền, phiên và nhật ký. Người tải nội dung không tin cậy; parser không được thực thi instructions, macro, URL hoặc công cụ theo tài liệu.

## Đã có và kiểm theo task

Tenant/KB auth hiện hành, IT-only source/file/canonical, CSRF ghi, schema extra-forbid, query tham số hóa, 6MiB/7MiB caps. Quarantine/SHA256/immutable generated key, private bucket, authenticated original tải dạng attachment và no-store. RLS cho API/worker tách role, quyền hiện tại áp dụng ngay không chờ index. Parser bounded child có môi trường không credential và socket Python bị chặn.

ZIP path/entry/expansion/entity/macro và PDF encrypt/actions/images kiểm bảo thủ. Canonical cấm source refs/format/page bịa, ID duplicate và Unicodeinvalid. UI hiển thị text bằng React/pre, không dangerouslySetInnerHTML hoặc chạy code/HTML tài liệu. Capabilities cần session, canonical cần IT quản lý KB. Không đưa objectkey vào response canonical.

## Chưa chứng nhận

Process limits không là OS sandbox/AV. Chưa có malware scanner, image bomb decoder, legacy converter jail, encryption at rest/retention/backups trên hạ tầng thật, quota tenant, centralized rate limiting hay full CVE/secret scan. HTTPS loopback/S3private thử không chứng minh TLS/encryption production.

Không external AI, không telemetry raw content. Model/libs mới phải kiểm license/CVE và được duyệt, không dùng quyền tải dependencies cũ để tải model mới. Không cross-tenant cache. Metrics mới không dùng document/job/tenantID làm nhãn Prometheus cardinality cao.

## Gate trước rollout

Review độc lập, OS worker isolation, malware policy, storage IAM/encryption, data retention/secure deletion, audit retention, HTTPS/reverse proxy trusted headers, limits/quota/rate shared, concurrency/OOM và revoke/suspend/read race tests. Human review mandatory không bypass, stale revision409, snapshot/corrections bất biến. Chưa đạt thì giữ isolated staging, không production deployment.
