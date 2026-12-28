# Trạng thái để tiếp tục phiên sau

**28/12 · Gemini VLM chạy thật thành công:** Theo yêu cầu người dùng, gửi đúng ảnh giả N01_product.jpg qua CLI opt-in; model cấu hình gemini-3.1-flash-lite, exit0, tổng29,438s, JSON schema hợp lệ và needs_review/verified=false. Tự đối chiếu ảnh thấy mô tả tổng thể phù hợp nhưng chi tiết lỗ gắn ở cả4góc chưa được ảnh chứng minh đầy đủ; không coi là toàn bộ facts đúng. Báo cáo raw chỉ lưu local `artifacts/T-014/gemini-trial/1798446034628126200-report.json`, không push ảnh/output. Không có telemetry số key thử nên không suy failover thực đã xảy ra. Chưa index, chưa nối worker/UI, chưa benchmark corpus/chi phí/token, T-014/Master vẫn mở. Bước nhỏ nhất tiếp: kiểm chart/số liệu cùng cơ chế review, rồi nối region provenance/policy vào pipeline theo T-014.

**Q-037 · nhiều Gemini key:** Đã thêm danh sách key dự phòng với chuyển khi 401 hoặc reason cấu trúc API_KEY_INVALID/API_KEY_EXPIRED ở400/403; không đổi khi quota/network/safety/output lỗi. Giữ single-key/local, tối đa16 mục, loại trùng, một lần/key/lượt. Đã chuẩn hóa `.env` cục bộ từ danh sách sai định dạng, đọc được5key khác nhau, không in giá trị hoặc gọi API thật. 20 unit adapter/CLI/schema/output đạt; Ruff/Black, scripts.check_repo và plan check đạt. Tự rà soát, chưa review độc lập/CI mới; worker/UI chưa nối, T-014/Master còn mở. Bước nhỏ nhất tiếp: chạy mô tả ảnh giả bằng Gemini với cấu hình tại máy, kiểm chất lượng output và hướng dẫn review. Giữ nguyên thay đổi T-013/artifact raw/skill/tsbuildinfo của phiên khác.

**28/12 · VLM hai backend, ưu tiên Gemini:** Theo Q-036, giữ local và thêm REST adapter/CLI Gemini, không thêm dependency/skill/lockfile. Cần model/key cục bộ và cờ đồng ý gửi ngoài cho từng lượt; chưa gửi ảnh hoặc gọi API thật. Kết quả luôn needs_review/verified=false. 15 test adapter/CLI/schema/output đạt; scripts.check_repo đạt, plan.py check hợp lệ 18 task. vibe.py check bị Permission denied skill-lock.json có sẵn; chưa nối worker/UI/index, T-014/Master còn mở. Xem [phạm vi và cách thử](document-intelligence/gemini-vision-trial.md). Bước tiếp: cấu hình model/key tại máy rồi thử ảnh giả; chưa cho phép tự gửi tài liệu doanh nghiệp. Không stage thay đổi T-013, artifact raw, skill không đọc được hoặc tsbuildinfo của phiên khác.

**CMD mô tả ảnh:** Người dùng chạy description-1798443547125823900 ngoài VS Code: admission RAM~1872MiB, host_memory_floor sau5,937s khi còn~194MiB, draft_created=false. Chưa có mô tả. Bổ sung tùy chọn `--projector-cpu` và `--image-tokens 256` ở harness mô tả, giữ default1024/Job3GiB/host floor; help CLI và7test schema/output đạt. CPU projector chưa được xác nhận chạy thành công; không chạy song song với lệnh CMD của người dùng.

**Chạy lại cấu hình cũ sau đóng Edge:** Người dùng xác nhận đóng Edge, đã kết thúc thêm tiến trình Edge nền. Run chart-smoke-1798441841987749100 dùng3GiB/no-host/64–256image tokens, qua admission nhưng dừng3,109s vì host_memory_floor lúc tải, chưa JSON. Không có model process sót, RAM sau~1623MiB. Không chạy lặp tiếp trong cùng điều kiện; đây không phải kết quả accuracy mới.

**Bàn giao bc4c5a8:** CI run52244118347 xanh frontend/postgres/sqlite3.12/sqlite3.13; commit kiểm soát failed/stale description đã push. Lượt đo gần nhất RAM681.431.040byte, dưới admission VLM hiện hành; không chạy lại cùng điều kiện. VLM1024token và mô tả ảnh thật chưa có output, lặp điểm chặn tài nguyên sau các lượt thử3GiB/no-host và cleanup; cần thêm RAM khả dụng hoặc phương án runtime/model được thẩm định. Không đóng VS Code; không bỏ giới hạn kill hay tự đổi model. T-013/T-014 và Master còn mở, mục tiêu chưa hoàn tất.

**VLM draft failure handling:** Harness mô tả nay chỉ nhận output thành công của đúng run ID; host kill/timeout/exit lỗi không tạo draft dù stdout có JSON hợp lệ; JSON sai hoặc model tự chèn verified cũng bị từ chối.11test schema/output/harness đạt. Đây là kiểm cơ chế bằng fixture giả, không phải mô tả thật được kiểm chứng. Chưa nối worker/UI result; chưa chạy lặp model trong điều kiện RAM tương tự lượt kill.

**VLM mô tả ảnh:** Bổ sung schema bản nháp descriptions/observations/uncertainties kèm hash, bắt buộc needs_review/verified=false;3unit test đạt. Harness giả N01 chạy1024token/Job3GiB dừng5,875s khi host memory_floor, chưa có mô tả; không còn model process sau chạy. Không thử lại liên tiếp khi RAM chưa ổn định. Chưa nối worker/index/UI nội dung VLM thật; không gọi schema/test giả là đã hoàn tất tính năng.

**Giữ VLM / kiểm chứng người dùng:** Người dùng xác nhận giữ VLM và thông báo review. Đã bổ sung hướng dẫn đối chiếu AI ở panel review và nội dung xác nhận trước duyệt; không nới điều kiện lỗi chặn. Contract T-014 đòi mô tả chưa xác minh, nguồn ảnh/trang và người review sửa/loại nội dung sai trước index. Chưa có output VLM tích hợp, provenance VLM từng vùng hoặc UI kết quả thực hoàn chỉnh.

**VLM1024token:** Runtime cảnh báo budget256token không phù hợp grounding; harness đổi mặc định min/max1024, vẫn cho256đối chứng. Người dùng đã đồng ý thử. Run1798400511391030100 Job3GiB/no-host bị kill2,812s khi host RAM~224MiB trước JSON, chưa so được độ chính xác. Không có model process sót. Unit harness kiểm flags/report4/4đạt; không suy ảnh token là nguyên nhân duy nhất hoặc đã sửa lỗiA10. Chi tiết trong T-014-runtime-budget.md.

**Sau dọn RAM:** Docker/WSL/Zalo/Edge đã không chạy; đóng Settings thông thường, giữ VS Code. RAM trước VLM~1872MiB. Lượt3GiB/no-host `chart-smoke-1798400258462704300` chạy xong17,687s, peak job commit~2,62GiB, RAM trống thấp nhất~370MiB; có JSON nhưng A10 sai40, B65/C25đúng. Không kill do RAM, không model process sót; RAM sau~2103MiB. Có thể chạy mẫu nhỏ trong cấu hình này, chưa đạt numeric quality hoặc ổn định production.

**Q-035 đã duyệt / VLM có output thật:** Người dùng cho phép thử và kill. Trần3GiB riêng invocation: lượt đầu kill khi host RAM còn163MiB; sau hồi phục, lượt no-host hoàn tất19,078s, peak job commit~2,62GiB/minimum physical~267MiB, JSON title/unit đúng nhưng A=10 sai đáp án40, B65/C25đúng. Benchmark exit1 đúng vì số sai/uncertainties. Không process model sót, không đưa output vào index. Không còn chặn quyền Q-035; chất lượng và tài nguyên chưa đủ nghiệm thu T-014. [Báo cáo](document-intelligence/T-014-runtime-budget.md).

**Bàn giao chờ quyết định:** Mục tiêu toàn bộ chưa đạt. Đã rà không có tiến trình inference/kiểm thử đang chờ trong phiên; CI code e10872c đã xanh. Điểm chặn Q-035 lặp qua nhiều lượt: cần quyết định thử ngân sách mới hoặc môi trường/model được duyệt; không diễn giải continuation tự động thành đồng ý. T-012 có worktree riêng, T-015–018 còn phụ thuộc; Q-032 bộ thật/ngưỡng nghiệm thu vẫn mở, bộ PDF giả không thay thế quyền dữ liệu thật. Giữ phần chưa hoàn tất đúng trạng thái, dừng các lượt inference lặp cùng cấu hình.

**CI đã xác nhận:** Commit `e10872cac11afb834cc6bf73816cb3f1e0890517`, hai run52159775591/52159781342 đều xanh toàn bộ frontend/postgres/sqlite3.12/sqlite3.13. PR1 vẫn draft, chưa review độc lập/merge. Xác nhận này ghi sau CI, chưa có thay đổi logic mới; không coi base-CI có skip là chứng minh model OCR/VLM production. Q-035 vẫn chờ trả lời để thử VLM ngoài trần2GiB hiện tại, mục tiêu Master chưa đạt.

**CI run52159562730:** Frontend và PostgreSQL xanh; unit test/evaluation Python3.12/3.13 đều qua. Check_repo lỗi liên kết tới sổ Starter ngoài repository ở skill-audit; đã đổi thành tham chiếu vị trí local rõ ràng, giữ nguyên verifier. Check_repo local đạt; chờ lượt CI của commit sửa liên kết để kết luận toàn pipeline xanh. Chưa phê duyệt/merge PR hoặc nới ngân sách Q-035.

**CI Linux sửa tiếp:** Đọc log run52159175320: thiếu Pillow/PDFium ở test tùy chọn và CREATE_NO_WINDOW không có trên Linux. Test phụ thuộc renderer/ảnh nay skip rõ khi thiếu extra; harness dùng creationflags0 ngoài Windows cho bookkeeping, không mở rộng quyền chạy executable. Local54test đạt; mô phỏng thiếu optional dependency và hằng số Windows:61test/32pass/29skip,exit0. Chưa kết luận CI thật xanh cho commit này; Q-035 vẫn chờ.

**CI optional OCR:** Hai module test mới nay nạp được khi thiếu NumPy/Pillow/RapidOCR/PDFium, báo skip rõ thay vì lỗi import; khi có đủ model,6/6test thật đạt. Mô phỏng thiếu dependency thu thập đủ6test và skip6đúng lý do; không gọi đó là proof OCR trên CI. Thêm font DejaVu Sans thay thế Arial cho mẫu test khi có font. Các job GitHub ở lần kiểm đang pending, chưa có kết quả CI xanh. Q-035 chưa có trả lời, giữ trần VLM2GiB.

**T-014 inference thật:** Sau khi RAM tăng đủ admission, đã thử3lượt GPU mặc định/no-host/projector CPU; đều lỗi cấp phát trước JSON. Peak job GPU khoảng2.134GB gần trần2GiB; projector CPU vẫn lỗi. Không tăng trần hoặc đổi model. [Bằng chứng tổng hợp và Q-035](document-intelligence/T-014-runtime-budget.md). Unit harness3/3đạt; test giả không thay kết quả inference. Chờ quyết định ngân sách mới; các hạng mục độc lập vẫn theo kế hoạch, toàn Master chưa xong.

**Hồi quy backend / pending VLM:** Thêm integration test thật qua upload→worker→canonical→review save→approve cho PDF giả có ảnh không chữ. Pending visual còn sau sửa chữ, approve trả409 và doc_chunks=0. `.venv/Scripts/python -m unittest discover -s tests -t . -v` đạt315test/309pass/6skip,221,237s,exit0. Các skip phụ thuộc môi trường không được tính là đã kiểm; chưa PG/S3/browser/VLM thật hay production mới. Test VLM trong suite là giả lập bookkeeping, không phải inference. T-013/T-014 vẫn mở.

**T-013 hybrid-v10 / review:** Nhánh OCR PDF nay đưa trang có native nhưng ảnh không đọc được chữ vào `pending_visual` (waiting_for_vlm); trạng thái đi qua canonical serialization. Quality tạo ERROR theo trang và chặn review tự động; worker từ chối index nếu tenant chưa bật review. Có test thực parser→canonical→quality và test worker không gọi chunking. Targeted10/10 đạt sau cập nhật kỳ vọng reader v10; hồi quy PDF15test trước đó chỉ lỗi 3 subcase kỳ vọng tên v9, ca đó đã chạy lại xanh. Schema canonical đã export và check_repo đạt. Đây chưa phải scheduler hay inference VLM, chưa nối helper vùng ảnh vào worker. Không đóng T-013/T-014.

**T-013 vùng ảnh PDF:** Thêm `pdf_visual_regions.inspect_regions` dùng ảnh render trang để cắt bounds ảnh tự tìm (không dùng bbox ground truth), trả hash gốc/trang/vùng và trạng thái OCR/VLM. Giới hạn input/object/page/pixel; tọa độ xoay/CropBox chưa hỗ trợ bị từ chối rõ. Sáu test thật đạt; 5 PDF giả cho 8 vùng (6 OCR, 2 waiting_for_vlm). Ảnh minh họa trong mixed vẫn nhận nhầm chữ; chưa tích hợp durable worker, canonical hay inference VLM. Không coi đây là hoàn tất T-013/T-014.

**T-013 adapter dò một lần:** Thêm `app/ingest/visual_routing.py`, tái sử dụng detection/crops và phép đổi tọa độ của RapidOCR 3.10.1. Ba kiểm thử thật đạt (dò một lần/khớp tọa độ, trắng không gọi recognizer, PDF native không OCR). Bộ 29 vùng: 23 ocr_ready, 6 waiting_for_vlm, 106/108 trường khớp; 45,897 s trong lượt này, không so tốc độ với lượt cũ do điều kiện máy thay đổi. Kết quả chi tiết giữ local theo yêu cầu người dùng. Adapter chưa nối vào upload/worker; N05 vẫn nhận nhầm chữ. Harness VLM kiểm artifact và admission thật: RAM 490.360.832 byte, GPU trống3977MiB, chưa inference. T-013/T-014 còn mở.

**Định hướng OCR → VLM:** Theo yêu cầu người dùng, ảnh không phát hiện chữ sẽ chuyển phân tích VLM; ảnh có chữ dùng OCR và có thể thêm VLM khi cần hiểu sơ đồ/biểu đồ. [Hợp đồng và giới hạn](document-intelligence/image-routing-decision.md). Chưa tích hợp: model Q-029 chỉ được duyệt dev dữ liệu giả, inference trước chưa thành công; RAM lần kiểm hiện 806.973.440 byte dưới admission 1 GiB. Không giả lập thành công hoặc hạ giới hạn; T-013/T-014 vẫn mở.

**T-013 PDF người dùng:** Reader hybrid v9 + OCR Việt xử lý thành công 5 PDF giả tại `D:\cun\pdftesst`; các chuỗi đáp án 13 câu có mặt đúng trang, quan hệ bảng và tìm kiếm/citation thực chưa kiểm. Hai trang ảnh minh họa vẫn qua OCR; một ảnh hỗn hợp sinh chữ giả `000`, tiêu đề thẻ sai. [Kết quả từng file](document-intelligence/T-013-user-pdf-results.md). Chưa tích hợp gate, T-013 còn mở.

**T-013 OCR gate · 28/12/2026:** Chạy OCR Việt trên 29 vùng giả do người dùng cung cấp: so khớp chuỗi chính xác 106/108 trường bắt buộc; thiếu mã C01 và nhiệt độ H01. OCR-all 18,334 s; gate + OCR dương ước tính 30,214 s do gọi detector hai lần, không tính decode/render. Bbox PDF lấy từ đáp án, chưa kiểm đủ cấu trúc hoặc luồng thực. [Chi tiết](document-intelligence/T-013-ocr-gate-results.md). Chưa tích hợp gate, T-013 còn mở.

**T-013 dataset · 28/12/2026:** Bộ giả `D:\cun\OCR_Gate_Testset_27` đã chạy detector trên 29 vùng: 22 TP, 5 TN, 2 FP, 0 FN theo nhãn vùng. PDF dùng bbox đáp án để cắt, chưa chứng minh tự định vị; chưa OCR, đo chữ/số hoặc so OCR-all. [Phạm vi và kết quả](document-intelligence/T-013-detector-probe.md). T-013 vẫn mở, chưa áp dụng gate.

**T-013 detector · 28/12/2026:** RapidOCR hiện có hỗ trợ chạy detector riêng, không tải recognizer/classifier. Thử bốn mẫu giả: chữ rõ, chữ nhỏ và PDF scan có phát hiện; ảnh hình học không chữ bị phát hiện nhầm 2 vùng. RAM trống thấp nhất lấy mẫu 478 MiB, working set Python tổng cao nhất 317 MiB. Chưa tích hợp, chưa suy ra độ chính xác trên tài liệu thật; [kết quả và giới hạn](document-intelligence/T-013-detector-probe.md). T-013 vẫn mở.

**Đổi yêu cầu 28/12/2026:** Người dùng bỏ tiếp nhận/chuyển đổi `.doc` cũ; yêu cầu người dùng lưu thành `.docx` rồi tải lại. API Documents đã từ chối `.doc`, UI bổ sung thông báo cụ thể. Không còn yêu cầu chạy full converter cho T-012/T-013; OCR/PDF, DOCX, corpus và nghiệm thu còn mở. Giữ code, dữ liệu và bằng chứng converter lịch sử, không tự xóa. Xem override trong Master SPEC.

**T-013 · 28/12/2026:** Branch `feature/T-013-converter-regression` đã tạo từ `dev`; Docker Desktop Linux daemon 28.3.2 đã khởi động và image Q-028 pin có sẵn. RAM trống sau khởi động 344.388–568.276 KiB, chưa chạy full hybrid-v9 với converter vì thiếu ngân sách bộ nhớ. Giữ nguyên bằng chứng non-converter 305/299 pass/6 skip, chưa đóng T-013. Q-032 corpus vẫn mở. `dev` đã push lên `origin/dev`; trạng thái Git cũ trong bảng bên dưới là lịch sử. Các xóa file `.agents/skills/` và sửa `docs/tasks/T-013.md` có trước lượt này được giữ nguyên ngoài commit.

**Quy trình GitHub · 28/12/2026:** `dev` là nhánh tích hợp cho các branch chức năng; PR phát hành mới đi từ `dev` vào `main`. Đã cập nhật PR template và tài liệu CLI. `gh` 2.106.1 có sẵn nhưng credential của `THQuoc99` hết hạn (HTTP 401), nên chưa thể push/tạo PR tự động; cần chạy lại `gh auth login`. Branch protection/ruleset vẫn cần bật thủ công trên GitHub cho cả `dev` và `main`.

**T-012/T-013 · 27/12/2026:** Picture profile DOCX v6 nay giữ thứ tự chữ–ảnh–chữ trong ô bảng, ID duy nhất qua nhiều đoạn và không bỏ ảnh ở ô tiếp nối gộp dọc. Ca API/worker OCR thật và hồi quy PDF hybrid qua review/citation đạt 40/40; T-013 không đổi reader trong lượt này. [Bằng chứng](../artifacts/T-012/docx-table-order/verification.md). T-012/T-013 vẫn Đang làm; full converter/corpus/production còn thiếu, Q-027/Q-031/Q-032 vẫn mở.

**Q-034 · 27/12/2026:** Người dùng đã nghiệm thu riêng checkpoint kỹ thuật T-006 (UI doanh nghiệp) và T-007 (backend upload cơ bản). Hai task chuyển Hoàn tất; [quyết định](questions.md) và [bằng chứng T-006](../artifacts/T-006/web.nextjs.ui/enterprise/verification.md), [T-007](../artifacts/T-007/api.documents.formats/verification.md). Không cấp quyền deploy hoặc xác nhận production-ready; T-012/T-013/Master tiếp tục mở. Các đoạn “chờ duyệt” ở checkpoint lịch sử bên dưới phản ánh thời điểm trước Q-034.

**T-013 · giới hạn PDF OCR, 27/12/2026:** Đã xác nhận cap 8 trang/12 triệu pixel là giới hạn child, không tự nâng khi RAM trống khoảng 429 MiB. Thêm remediation cụ thể cho job lỗi; PDF giả 9 trang qua API/worker failed đúng mã và không tạo canonical. Targeted2/2, module PDF OCR15/15, Black/Ruff đạt. [Bằng chứng](../artifacts/T-013/pdf-ocr-budget/verification.md). T-016 cần page-level checkpoint/retry để hỗ trợ PDF dài; T-013/T-016/Master còn mở. Q-027/Q-031/Q-032 chưa trả lời, không hỏi lại.

**T-013 hybrid-v9 · 27/12/2026:** Near-white PDF text Gray/RGB/CMYK từng được native tin dù PDFium scale1 render trắng; nay fallback raster, ca xám nhìn thấy giữ native. Targeted17/17 gồm OCR thật/ASGI review→approved citation và blank no-model; backend không converter305/299đạt/6skip, 6 SHA khớp, Black/Ruff đạt. [Bằng chứng](../artifacts/T-013/pdf-near-white/verification.md). API 1.0 native không đổi; T-013/Master vẫn mở, Q-027/Q-031/Q-032 chờ. Full converter Q-028 và corpus chưa kiểm trên v9.

**T-012 DOCX web view visibility · 27/12/2026:** `w:webHidden` trực tiếp/style đang dùng nay bị chặn do nguồn khác nhau giữa web và paginated view; style không dùng vẫn hợp lệ. Native v9/pictures v5; targeted55/55, backend không converter303/297đạt/6skip, 6 SHA khớp, Black/Ruff đạt. [Bằng chứng](../artifacts/T-012/docx-web-hidden/verification.md). T-012/T-013/Master vẫn mở. RAM đo lượt này 813 MiB dưới admission VLM 1 GiB, Docker dừng; Q-027/Q-031/Q-032 vẫn chờ. Không dùng dữ liệu thật hoặc shutdown.

**T-012 DOCX hidden text · 27/12/2026:** Guard `w:vanish` trực tiếp/style đang dùng trước canonical, giữ style ẩn không dùng hợp lệ. Reader native v8/pictures v4; targeted 54/54, backend không converter 302 ca (296 đạt, 6 skip), 6 SHA nguồn khớp, Black/Ruff đạt bằng bản global. [Bằng chứng](../artifacts/T-012/docx-hidden-text/verification.md). T-012/Master vẫn mở; Q-027/Q-031/Q-032 vẫn chờ, không tự đóng ứng dụng người dùng hay dùng dữ liệu thật.

**T-013 hybrid-v8 · 27/12/2026:** PDF có gốc chữ trong trang nhưng glyph tràn mép từng bị giữ nguyên toàn chuỗi pypdf. Đã audit PDFium bounds cho mọi trang có chữ trong OCR opt-in, fallback OCR khi vượt mép/không rõ và tăng reader identity v8; targeted **38/38** gồm OCR thật/ASGI review→approved citation. Backend không converter **299/293đạt/6skip**, 0 lỗi và 10 fingerprint khớp; [RED/GREEN và phép đo 100 trang giả](../artifacts/T-013/pdf-edge/verification.md). Docker converter/corpus/production chưa kiểm. Các số v7 bên dưới là checkpoint trước, T-013/Master vẫn mở.

**T-012 checkpoint 27/12/2026:** DOCX `w:contentPart` chưa hỗ trợ từng bị bỏ qua khi tài liệu vẫn có đoạn chữ khác; nay fail-closed trước canonical, reader native v7/pictures v3 tách cache. Unit49/49, ASGI+fidelity8/8, backend không converter **297/291đạt/6skip**, 5 SHA nguồn khớp; [bằng chứng](../artifacts/T-012/docx-content-part/verification.md). T-012 còn mở; snapshot cũ không tự sửa, Docker converter/corpus/production chưa được chứng minh bằng lượt này.

**Cập nhật 27/12/2026 · T-013 hybrid-v7:** đã phát hiện pypdf trích chữ bị clipping path `W`/`W*` che trên raster PDFium. Reader hybrid nay fallback OCR bảo thủ, giữ trạng thái `q`/`Q` và Form; targeted **36/36** gồm OCR thật, ASGI review→approved search/citation và ca trắng không tải model. Hồi quy backend v7 **296 ca: 290 đạt, 6 skip đúng provider/DSN, 0 lỗi**, fingerprint 10 file khớp; [bằng chứng](../artifacts/T-013/pdf-crop/verification.md). Full backend với Docker converter, corpus và production chưa kiểm; API 1.0 native vẫn còn trích được chữ bị clip. T-013/T-014/Master còn mở, nên điều kiện Q-033 shutdown chưa đạt.

| Trường | Giá trị hiện tại |
|---|---|
| Giai đoạn | T-012 ảnh nhúng DOC/DOCX và T-013 PDF hybrid đã end-to-end dev; T-014 chuẩn bị runtime VLM Q-029. Các task còn mở, Master chưa hoàn tất. |
| SPEC đang dùng | [SPEC đối chiếu0.13](spec.md), [Master](document-intelligence/MASTER_SPEC.md), [Remaining plan](document-intelligence/REMAINING_PLAN.md) |
| Câu chờ trả lời | Q-029/Q-030 đã CHỐT. Q-027 Office XSLT, Q-031 giải phóng RAM và Q-032 corpus/ground truth còn MỞ; không hỏi lại các câu đã gửi. Q-033 chỉ cho phép shutdown sau khi Master hoàn tất và kiểm đủ. |
| [Kế hoạch](roadmap.md) và [backlog](backlog.md) | 18 task; T-001–011 Hoàn tất theo phạm vi checkpoint đã nghiệm thu (T-006/T-007: Q-034); T-012/T-013 Đang làm, T-014–018 Nháp. T-014 có chuẩn bị runtime độc lập. |
| Phạm vi đã duyệt và nguồn xác nhận | Q-001 API1; Q-016/017 vai trò/không gian; Q-021/022 skillUI+3parserdeps; Q-023 nghiệm thuT009; Q-024 triển khai toàn Master còn lại; Q-025 localruntime tối ưu |
| Task hiện tại | T-012 picture v6 sửa thứ tự ảnh trong ô bảng, ID segment duy nhất và giữ ảnh ở ô gộp dọc; hồi quy DOCX/PDF tập trung 40/40. T-013 hybrid-v9 giữ nguyên, ca API/worker→review/preview/citation dùng chung OCR đạt. Full converter Q-028, corpus và production chưa kiểm; T-014 còn Nháp, VLM chưa sinh output. |
| Nhánh hoặc bản mã | Git hiện có tại project root, nhánh `master` chưa commit. `git status` cuối lượt: 5.044 file staged, 8 file có thay đổi working tree và 1 artifact chưa theo dõi; không stage/commit thêm trong lượt này. Trạng thái “không Git” của checkpoint trước là lịch sử và không còn đúng. Chưa có baseline commit để đối chiếu toàn repo. |
| Skill trong repo | frontend-ui-engineering theo Q-021; audit20/20. Lượt này áp dụng các skill implement/tests/verify/code/security/repo và UI đã có; không thêm skill/stack/lockfile. [Nhật ký P17](skill-audit.md). |
| Người phụ trách | Chưa gán người review độc lập |
| Việc tiếp theo | T-013 cần full v9 với converter Q-028 pin khi Docker+OCR có đủ RAM, rồi tiếp corpus/edge/ngưỡng PDF. Benchmark VLM cùng artifact khi RAM vật lý trống≥1GiB và commit trống≥3GiB; harness gắn log/admission/report theo cùng run ID. Chưa coi T-013/T-014 hoặc Master hoàn tất. |
| Trở ngại | Actual OCR v9 đã chạy trên ca near-white+ảnh; Docker Desktop trước giảm RAM trống còn62MiB nên lượt full converter chưa an toàn. PDF v9 chưa chứng minh mọi màu/hiển thị/redaction; default native vẫn trích được chữ bị phủ. Corpus/ngưỡng enterprise/OS sandbox còn thiếu; Q-027 Office XSLT còn MỞ. |
| Kiểm gần nhất và loại review | Picture v6: scoped 40/40 gồm unit DOCX và API/worker OCR DOCX/PDF; Black/Ruff, `scripts.check_repo`, vibe/plan đạt. Chưa chạy full backend sau picture v6 hoặc full converter hybrid v9. Tự review, chưa PG-S3/browser/CI/độc lập/production mới. [Bằng chứng](../artifacts/T-012/docx-table-order/verification.md); các checkpoint hybrid v9 và full v5 ở trên là lịch sử. |
| Bàn giao phiên, hạn mức và lý do dừng | Q-029 đã CHỐT và đúng3artifact đã cài local cho dev; inference chưa đạt admission để tiếp tục. T-013/T-014/Master vẫn mở. Q-033 shutdown có điều kiện chưa đạt. Không thêm package/skill/lockfile, không dữ liệu thật/commit/push/deploy. |
| Lần cập nhật | 27/12/2026 |

## Bằng chứng chuyển giai đoạn

| GĐ | Hồ sơ cần có | Trạng thái | Bằng chứng hoặc lý do chưa đạt |
|---|---|---|---|
| 0 | SPEC, sổ câu hỏi và xác nhận phạm vi | Đã xác nhận hướng | Q-000, Q-001 và Q-002. Kế hoạch 0.2 đã duyệt |
| 1 | Khung, type, format, verify và CI | Chờ | — |
| 2 | Kiểm tra chặn lỗi có chủ ý | Chờ | — |
| 3 | Feature map và 3–5 E2E | Chờ | — |
| 4 | Hướng dẫn, PR và eval cơ sở | Chờ | — |
| 5 | Task nhỏ và tỷ lệ làm lại | Chờ | — |
| 6 | Kiểm chứng và review | Chờ | — |
| 7 | Phát hành và hoàn tác | Chờ | — |
| 8 | Chỉ số ổn định và phân vùng công việc | Chờ | — |

## Nhật ký các phiên trước

- Starter v1.6, 19 skill khóa nội dung. T-001 hoàn tất theo Q-003. Giữ địa chỉ và hợp đồng API 1.0.
- T-003 đã nghiệm thu theo Q-008 và hoàn tất kiểm tra Docker PostgreSQL + MinIO qua `scripts.check_txt`. Xem [bằng chứng](../artifacts/T-003/api.documents.txt/20261224/verification.md) và [cách chạy](txt-api.md).
- T-005 đã triển khai và đạt 1/1 ca trong `tests.integration.test_admin` (61 ca toàn bộ: 60 đạt, 1 bỏ qua PG DSN). Xem [bằng chứng](../artifacts/T-005/api.documents.admin/20261224/verification.md).
- Không có dữ liệu thật được chuyển. Chưa chạy CI từ xa, RLS PostgreSQL trực tiếp cho bảng T-004/T-005 hay model thật. Q-010 đã chốt nghiệm thu T-005.
- T-006 kiểm trên Edge với dữ liệu minh họa và FastAPI riêng, SQLite tạm và kho trong bộ nhớ. Đã thử tạo chủ đề, nạp TXT, job, hỏi và mở nguồn ở hai kênh, thống kê, chặn quyền, thu hồi và hỏi lại.
- Để mở bản minh họa khi không còn máy chủ, từ `web/` chạy `npm.cmd run dev` không đặt `DOCUMENTS_API_URL`. Để thử với API riêng, xem cấu hình trong [báo cáo](../artifacts/T-006/web.nextjs.ui/enterprise/verification.md).
- Khung đạt `vibe.py check`, `intake`, `skills audit`. `plan.py check` có sáu task hợp lệ, `next` không có ứng viên. Kiểm trực tiếp `scripts.check_repo` đạt. Không chạy lại toàn bộ kiểm thử backend đã có bằng chứng.
- Q-014 tiếp tục T-006, bổ sung /spaces, đổi tên Kho và ẩn trường loại tài liệu. Thêm phân quyền minh họa theo bốn không gian. Phiên thật vẫn dùng quyền API. Chưa có thao tác cấp hoặc thu hồi thành viên qua UI.
- Kiểm Q-014 đạt build 10/10, TypeScript, 4/4 test web, khung và kiểm repo. [Bằng chứng không gian](../artifacts/T-006/web.nextjs.ui/enterprise/spaces-verification.md). Bản minh họa mới chạy ở http://127.0.0.1:3000/spaces. Cấp/thu hồi thành viên thật chưa triển khai vì thiếu API.
- Q-015 đã triển khai API/UI Thành viên với quyền quản trị riêng, CSRF, cách ly tenant, nhật ký và thu hồi tại lần gọi tiếp theo. Admin vận hành không có mục Không gian & quyền. Không chạy bootstrap trên DB thật. Chưa kiểm migration PostgreSQL mới trực tiếp, chưa có review độc lập.
- Q-015 bản build mới đạt 10/10 trang tĩnh, TypeScript và 4/4 test web. Backend đã kiểm 63 ca trước khi thêm ca chat cuối (một bỏ qua PG), sau đó 3/3 ca membership đạt. Bản minh họa mới phục vụ trên cổng 3000. Chọn vai trò Quản lý truy cập để thao tác Thành viên, không chọn Quản trị vận hành.
- Q-016 thay cách chọn vai trò Q-015. Đã bỏ vai trò riêng Quản lý truy cập và Ban điều hành, đưa tài liệu và Thành viên về IT doanh nghiệp. Kiểm build, TypeScript, 7/7 web, 9 backend và một ca PG bỏ qua, UI cấp/thu hồi và menu năm vai trò đều đạt. Không chạy bootstrap lên dữ liệu thật.
- Q-017 đã bỏ lớp nhóm đọc và checkbox chat/lịch sử, chỉ còn checkbox Quản lý tài liệu. Thành viên có quyền cơ bản ngay khi thêm, bỏ quản lý vẫn giữ thành viên. Build, TypeScript, 7/7 web và 63/64 backend đạt (một PG bỏ qua), thử UI tải TXT không nhóm và chat/thu hồi đạt. Không đổi dữ liệu thật hoặc lockfile.
- Q-018 hoàn tất hai đường Khách hàng/Nhân viên, overview.daily và select không gian trong modal tải mới. TypeScript/build, 9 ca API/TXT, 7 ca web, desktop/mobile và bàn phím đạt. Bản minh họa mới chạy trên cổng 3000. Chưa deploy, chưa kiểm lại upload proxy với backend thật trong lượt này.







