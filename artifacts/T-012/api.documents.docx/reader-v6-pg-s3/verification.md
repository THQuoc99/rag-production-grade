# T-012 · Reader v6 và converter trên HTTPS/PostgreSQL/S3 · 26/12/2026

Kết quả: `python -m scripts.check_docx_pg` dùng `.venv\Scripts\python.exe`, Python exit 0. `TEST_OPENSSL=D:\APP\GIT\Git\usr\bin\openssl.exe`, `RAG_DOC_CONVERTER_IMAGE=sha256:307cfc4deaf158b711d0f1a70a8baafcc6e0f84c78b37484b4f8e3516097cc4b`. Tất cả dữ liệu do harness sinh, project Compose ngẫu nhiên riêng, DB `documents_test` trên tmpfs, tài khoản API/worker hạn chế, MinIO Community đã được duyệt chỉ thử cô lập. Không có dependency/image mới được cài hoặc tải.

[postgres-check.json](postgres-check.json) có 10 nhóm kiểm đạt: 3 nhóm HTTPS/review/RLS nền, 6 nhóm mới cho DOCX/DOC/assets, 1 nhóm chứa **23 test hồi quy PostgreSQL**, 0 skip; [postgres-tests.log](postgres-tests.log) ghi 74.788 giây. Không cộng số nhóm với số test thành một tổng test giả. Full suite 192/191/1 ở [checkpoint trước](../full-suite-sections-20261226.log) giữ làm baseline, không chạy lại toàn bộ trong lượt chỉ sửa harness/tài liệu này.

## Bằng chứng trực tiếp

- DOCX giả: HTTPS upload → worker dùng PostgreSQL role hạn chế → S3 thật → review/canonical v6. Phantom và first/even part bị tắt không thành text; section kế thừa được giữ tới retrieval/citation. Original tải đúng byte.
- DOC giả: sinh bằng fixture entrypoint trong image pin Q-028; public upload vẫn 415. Chỉ fixture thử được đưa vào quarantine nội bộ bằng một DOCX receipt giả và owner update có scope. Đây không phải triển khai endpoint DOC công khai.
- Converter thật → parser child → worker → PostgreSQL/S3 giữ original DOC và derived DOCX riêng. Derived 5.400 byte, size/hash/source asset khớp; review chặn active chunks trước approval. Sau explicit approval của harness, search/citation chỉ nguồn dẫn xuất đúng ID.
- Tạo lại container MinIO trên cùng volume thử: DOCX gốc, DOC gốc và derived DOCX nguyên byte. Unsigned S3 GET của derived bị từ chối; thành viên có phiên nhưng không có quyền KB bị từ chối tải cả ba loại qua HTTPS.

[https-assets.json](https-assets.json) ghi các request path/status, hashes, section refs và kết quả kiểm; không ghi cookie, credential hay header CSRF. API HTTPS dùng CA fixture và xác minh certificate; S3 nằm ở HTTP loopback của fixture, không chứng minh TLS tới storage production. [Log tiến trình](../pg-s3-reader-v6-run.log) bao gồm tạo lại MinIO và cleanup.

Harness đã dừng/xóa container/network của project `txt-0f30014d8120`; volume giả giữ nguyên, Docker daemon vẫn chạy. Hai container `txt-d39e931321d8-*` đã Exited từ trước lượt này được giữ nguyên. Không có converter container còn sót. Máy trước lượt có khoảng 568 MiB RAM trống; các bước chạy tuần tự, không OCR/VLM/GPU. Không coi mẫu đơn hoặc thời gian test là SLO/benchmark.

## Phạm vi và review

Chỉ thay `scripts/check_docx_assets.py`, `scripts/check_docx_pg.py`, callback tùy chọn/report của `scripts/check_review.py`, và kiểm nhãn log ở `scripts/check_repo.py`; không sửa logic app. 12 nguồn của checkpoint reader v6 được đối chiếu SHA với manifest trước; [manifest lượt này](source-current.json) ghi nguồn harness và bằng chứng.

Tự code/security review: source fixture cố định, URL loopback, random credentials không xuất log, role/RLS, isolated owner update, explicit review gate, immutable asset hashes, unsigned/unauthorized downloads và project cleanup. Ruff/Black đạt 4 file. Không có review độc lập. Q-026/Q-027 vẫn pending; T-012/toàn Master PARTIAL vì ảnh/OCR, broad fidelity, macro/external-link/recovery edges, executor T-017, corpus và nghiệm thu production.
