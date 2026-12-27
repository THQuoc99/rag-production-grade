# Benchmark plan và bằng chứng thật

T-01326/12: [hai mẫu synthetic cold child](../../artifacts/T-013/image-workflow/synthetic-benchmark.json), không holdout/acceptance. PNG3.922s/peak Job committed614,047,744byte; mixedPDF5.406s/873,381,888byte. Counter OS gồm launcher+interpreter con, không RSS/VRAM. English0/34, Việt5/37 ký tự sai (CER13.51%); [model alphabet thiếu](../../artifacts/T-013/image-workflow/recognition-alphabet.json), không thể tối ưu dấu bằng preprocessing đơn thuần. Q-030 model khác cần duyệt và benchmark lại, không ghi đè baseline này hoặc coi score engine là accuracy. Không suy p95/throughput/SLO từ hai mẫu.

## Baseline chức năng đã đo

T-007 suite82ca trong34.623giây ở lần chốt trước DI-01, 81pass/1skipDSN. Docker harness9 nhóm HTTPS/PostgreSQL/MinIO,4format byte/source/MIME đúng, reuse97/100, publicPDFtrang, revoke/crossTenant, recreatefilehash và unsigned403. Không suy từ thời gian suite thành p95production hoặc throughput1.000trang.

FeatureHash384 hiện có và fixture tổng hợp không là benchmark semantic retrieval hoặc OCR tiếng Việt. Bản đo mới T-008 lưu artifacts/T-008/api.documents.canonical. Chưa có CER/WER/Recall doanh nghiệp.

## Dataset và protocol cần có

Xin quyền dùng tài liệu đã ẩn danh theo Master33, phân nhóm native/scanned/mixed/multicolumn/table/chart/diagram, Vietnamese/English, legal/finance/policy, DOC/DOCX/MD/TXTencodings/image, lỗi và lớn. Giữ groundtruthtext/numbers/table/readorder/source/citations, splitdevelopment/holdout, không chấm lại dữ liệu tuning.

Đo variants1–6 cùng dataset/hardware/coldwarm/model/profile/cache state. Ghi version/duration/peakCPU/RAM/VRAM và uncertainty/samplecounts. Extraction CER/WER/number exact/table/readorder/missing/source, reviewprecision/missedcritical/correction/duration, retrievalRecall/MRR/nDCG/citation/groundedness, systemp50/p95/p99/throughput/cost/failure recovery.

Ngưỡng phải được duyệt sau baseline theo business risk, không tự tạo con sốaccuracy hoặc autoapproval threshold. Chưa có dữ liệu/ngưỡng thì trạng thái CHƯA ĐO. DI-01 chỉ có test contract và integration chức năng, không đạt gateproduction mục36 bằng benchmark giả.

Checkpoint DI-01 đo lại fullsuite88ca trong89.509giây với87pass/1skip, có tải đồng thời build/DB thử nên không so latency sản phẩm với34.623giây baseline. Docker10nhóm đạt, browser live2format đạt. baseline-eval.json chứa10fixturecâu mỗi chế độ, exact_source_set lexical/dense/hybrid0.9 vàgraph1.0. Đây là kết quả fixture API1 hiện có, không là quality benchmark pipeline DI hoặc OCR.

