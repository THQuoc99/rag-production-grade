# T-014 · Một luồng ảnh → VLM → review

Ngày 28/12/2026, người dùng giao thử biểu đồ có đáp án, rồi triển khai một luồng ảnh→VLM→review; chưa chuyển T-015. Đây là phần của T-014, giữ API1 và các luồng native/OCR cũ. Không dependency, skill, lockfile, migration hoặc schema DB mới. Canonical schema1.0 được mở rộng cộng thêm provenance `vlm`/visual evidence, vẫn đọc snapshot cũ; JSON Schema đã export bằng DB dùng một lần.

## Hành vi và giới hạn triển khai

- Chỉ bật khi worker được truyền `visual_provider` và `visual_tenants`, bắt buộc `ocr_development=True`, tenant thuộc danh sách và đã bật review. Không tự bật từ `.env` khi worker chạy mặc định. Không tự gửi tài liệu doanh nghiệp hoặc ảnh ngoài tenant cho phép.
- PNG/JPEG một frame được decode/EXIF/alpha/bit-depth normalize và OCR trong parser child offline có giới hạn hiện hành. Vẫn giữ các block OCR nếu có; riêng `ocr_no_text` được phép tiếp tục visual. Không nuốt lỗi parser/model/budget khác. Không OCR lại hai lượt, không dựng model VLM local.
- Gửi PNG đã normalize, không gửi EXIF hoặc URL; Gemini adapter giữ giới hạn kích thước, schema và key failover Q-037. Worker kiểm lease trước/sau gọi mạng; lease mất thì không capture. Chưa có hủy request tức thời hoặc deadline cả key pool.
- Canonical đóng băng tenant/không gian/tài liệu/revision, SHA tệp gốc, frame/polygon, hash ảnh normalize, provider/model và uncertainties. Không gán model hash giả cho API ngoài. Text mô tả/observations tách block VLM khỏi OCR; uncertainties chỉ làm metadata hiển thị, không tự đưa vào text lập chỉ mục.
- UI review hiện ảnh gốc với vùng nguồn, nhãn “Mô tả hình do AI tạo · cần kiểm chứng”, model và các điểm chưa chắc chắn. Người review sửa/loại khối hoặc từ chối tài liệu, đối chiếu cảnh báo, xác nhận rồi duyệt. Bỏ toàn bộ nội dung phải dùng từ chối tài liệu, không duyệt canonical rỗng.
- Dùng revision/hash/policy token/audit/approved index hiện có; chưa đổi splitter hay triển khai T-015. VLM có WARNING bắt đối chiếu, JSON hợp lệ không tự tạo approval. Trước duyệt không search; sau sửa/duyệt chỉ bản hiệu chỉnh được phục vụ. Snapshot máy giữ nguyên.
- Gemini lỗi hoặc thiếu quyền: không có canonical giả/approval/chunks. Job lỗi rõ ràng; input lỗi Gemini/visual/tenant policy được giữ ở quarantine, cả sweep cũng giữ job failed tương ứng, đến khi quản trị xử lý hoặc purge tài liệu theo quy trình có quyền. Chưa có UI retry inference; có thể tải revision mới sau khi sửa nguyên nhân. Durable retry/resume/retention vận hành thuộc T-016/T-017, không âm thầm gọi API lặp.

## Bằng chứng thực tế

1. Biểu đồ giả 448×320: Gemini cấu hình `gemini-3.1-flash-lite` hoàn tất24,359s. Tự đối chiếu đúng title “Sales by team”, đơn vị “Units” và từng nhãn A40/B65/C25. Model nêu thiếu thông tin thời gian/đơn vị cụ thể; vẫn needs_review/verified=false. Đây là mô tả tự do đối chiếu thủ công, chưa là benchmark structured numeric rộng.
2. `python -m unittest tests.unit.test_image_vision tests.unit.test_gemini_vision tests.unit.test_describe_image_cli tests.unit.test_visual_description tests.unit.test_vlm_description_output -q`:23ca đạt. Cơ chế key rotation dùng fixture, không khẳng định đã failover thật.
3. `python -m unittest tests.integration.test_visual_workflow -q`:6ca đạt cuối lượt. API/worker thật, parser/OCR child thật, SQLite/kho bộ nhớ; Gemini MockTransport. Có before/after search/citation, sửa claim sai, approve trước đối chiếu409, tenant khác404, review tắt không gửi, ảnh có chữ giữ cả OCR/VLM, lỗi429 giữ input và không index. Tự rà soát bổ sung ca tắt review trong lúc inference: RED trả unsupported_file thay vì chặn review rõ ràng; sau thêm guard VLM, GREEN trả visual_review_required, không index.
4. `RAG_TEST_REVIEW_VISUAL=1` và `TEST_OPENSSL` trỏ executable sẵn có, chạy `python -m scripts.check_image_ui`: Gemini thật + HTTPS API/kho tạm + Next production build + Edge headless riêng,8nhóm kiểm đạt. Nhãn VLM xuất hiện, ảnh nguồn tải qua kiểm quyền, zoom bằng phím, hiệu chỉnh→đối chiếu cảnh báo→xác nhận→duyệt→worker index, lịch sử và browser upload. Không overflow320/768/1024/1440, không uncaught runtime exception. Thao tác reviewer được script mô phỏng trên dữ liệu giả, chưa phải nghiệm thu người dùng.

Raw chart report chỉ local: `artifacts/T-014/gemini-trial/1798447101404100100-chart-report.json`. Screenshot/browser logs chỉ local: `artifacts/T-014/gemini-ui/`. Không đưa ảnh hoặc output trích xuất thô lên GitHub. Bằng chứng screenshot xem trực tiếp đã xác nhận nhãn model, uncertainties và bố cục review; đây không thay kiểm trợ năng đầy đủ.

Hồi quy backend `python -m unittest discover -s tests -q`:344ca,338đạt/6skip,0lỗi,251,347s (wrapper253,390s), log local `artifacts/T-014/gemini-workflow/backend-regression.log`. Lượt full chạy trước guard/case tắt review giữa inference cuối cùng; sau guard chạy lại cả6ca visual đạt. Không chạy full thêm lần nữa cho guard chỉ chặn nhánh VLM mới. Ruff/Black cho file chạm, scripts.check_repo và plan.py check đạt; plan không tự chứng nhận AC. Next production build/kiểm kiểu đạt qua browser harness. Chưa có CI/review độc lập cho HEAD mới tại checkpoint tài liệu này.

## Chạy lại có chủ đích

```powershell
$env:RAG_TEST_REVIEW_VISUAL='1'
$env:TEST_OPENSSL='D:\APP\GIT\Git\usr\bin\openssl.exe'
.venv\Scripts\python.exe -m scripts.check_image_ui
```

Lệnh trên gửi ảnh giả do harness tạo đến Gemini bằng cấu hình `.env`; không thay model/đọc khóa ra log, không gọi dữ liệu thật. Không chạy chỉ để xem báo cáo vì sẽ phát sinh request và build mới. Khi muốn xem ảnh kiểm đã có, mở screenshot local.

Chưa kiểm PG/S3 cho thay đổi này, corpus/chi phí/token, model local qua worker, VLM vùng PDF/DOCX, multi-frame, tải/cancel/retry bền vững hoặc ngưỡng production. Checkpoint ảnh độc lập đã triển khai theo quyền người dùng; trạng thái toàn T-014 là Bị chặn do T-013 chưa hoàn tất. Không đóng T-013/Master và không bắt đầu T-015.
