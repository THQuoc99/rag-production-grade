# T-013 · PDF layer quality · hybrid-v3

26/12/2026. Dữ liệu giả, runtime/model Q-026 hiện có. Không dependency/model/skill/lockfile/migration mới. Đây là tự code/security review, chưa review độc lập/CI/production. Project root không có Git; fingerprint có phạm vi, không là Git diff hoặc baseline toàn repo.

## Lỗi và phạm vi sửa

`red.log`: một test, ba subcase alpha0/white/optional-OFF đều thất bại trước sửa. Cả ba còn chuỗi HIDDEN-CANARY-999 trong native output dù chữ không được nhìn thấy trên trang. Có ảnh hóa đơn riêng để kiểm OCR thực, không dùng mock inference.

Hybrid-v3 tái sử dụng ContentStream inspector/pypdf/PDFium và OCR được duyệt. Helper `pdf_text_trust.py` giữ fill-color/save-restore state có giới hạn128 và fork state khi vào Form. White text tại text-show, Tr khác0, graphics state có alpha/softmask/blend/transfer đáng ngờ, hoặc optional-content khiến cả trang chuyển sang rendered OCR. Không giữ/mask native hoặc suy heading/table từ trang ấy. Native đơn giản, nền trắng rồi khôi phục màu, ExtGState không dùng và alpha1 đã kiểm vẫn đi nhánh native. Resource dictionary gián tiếp được giải trong inspector. Default native không chạy audit này; các budget child/page/pixel và bắt buộc human review giữ nguyên.

Nhánh graphics state ưu tiên bảo thủ: state có alpha/blend/transfer đáng ngờ đã được dùng ở trang vẫn làm fallback dù sau đó restore. Màu trắng trên nền tối cũng được OCR từ render, không khẳng định chữ trắng luôn vô hình. Không triển khai renderer mới hoặc đổi cấu hình PDFium. Profile hybrid-v3 tách cache downstream qua parsed reader; canonical cũ v1/v2 vẫn có thể đọc, không migration hoặc viết lại dữ liệu.

`red-graphics.log` ghi `invalid_pdf` khi transfer function là dictionary hợp lệ; tự rà mã xác định phép membership trong set đòi hash của dictionary. Đã dùng equality với tuple cho enum. Unit kiểm dictionary transfer function và blend array; không lấy unit đó làm proof renderer/inference.

## Kiểm chứng

`python -m scripts.check_pdf_layer_quality`: **21/21,0skip,125.834s,exit0**. Unit PDF/source contract/trust và bốn luồng API→worker→bounded OCR child→canonical→mandatory review→approval→index→search/citation. ASGI, SQLite tạm, in-memory storage; không DB hoặc dữ liệu thật. Kết quả ở green.log/result.json và bốn `*-workflow.json` cùng thư mục.

Mỗi luồng kiểm canary không lọt canonical/review/search/citation, hóa đơn nhìn thấy vẫn có INV-125, actual source preview trắng tại vùng canary, original bytes/hash giữ nguyên và search bị chặn trước duyệt. Unit còn kiểm inherited Form state, không rò fill sang cha, màu DeviceGray/RGB/CMYK, dictionary resources gián tiếp, invalid gs/alpha và graphics stack budget trước OCR. Các kiểm header/permission/source trước giữ nguyên, không giảm assertion.

P9: sửa inspector/adapter sẵn có, không cần dependency hoặc engine mới; không cần vòng registry/GitHub candidate mới. P17 audit khóa skill/model ở checks.log/source-current.json. Q-029/Q-030 vẫn chưa duyệt; không tải/chạy weights mới. Full regression được lưu riêng ở full-suite.log và snapshot full-source.json; không nhầm kết quả targeted với full.

## Giới hạn còn mở

Không chứng minh đầy đủ occlusion/overpaint, duplicate layers, Type3/custom glyph visibility, mọi color space/transfer/soft-mask/optional-content configuration hoặc Unicode mapping sai nhưng hợp lệ. Một số trường hợp fail closed hoặc OCR bảo thủ, không tuyên bố đã kiểm renderer cho mọi biến thể. Reading order nhiều cột/table reconstruction, OCR tiếng Việt/corpus/ngưỡng, VLM, executor/AV/OS egress isolation và production acceptance còn thiếu. Model Q-026 thiếu alphabet Việt; mandatory review không thay nghiệm thu chất lượng. Default native không được mở rộng coverage visibility từ kết quả dev này.

T-013/Master còn mở. Không commit/push/merge/deploy/shutdown, không thay API1, không nới sandbox hoặc tự tải model từ default/cấu hình thư viện.

## Tương thích và môi trường

environment-compatibility.json kiểm8file model/manifest/requirements/lock khai báo không đổi so checkpoint trước; Git status exit128. Canonical v1 (3block) và v2 (2block) từ artifact cũ được schema hiện tại chấp nhận. API envelope có block_count/next_cursor nên probe đầu bị reject extra_forbidden đúng; probe sau chỉ bỏ hai trường transport này sau xác minh đủ trang (next_cursor=null, block_count bằng số block), không sửa hoặc nới schema. Không coi API response envelope là raw canonical file.

## Checkpoint cuối

Full `python -m unittest discover -s tests -v`, converter pin Q-028 được bật: **252test,251pass/1skip PostgreSQL DSN,0fail/0error,440.409s,exit0**. full-suite.log/full-result.json. Chín file trong full-source.json khớp sau chạy, không app change sau kiểm. Targeted21/21,0skip giữ ở green.log/result.json; không nhầm hai phạm vi. Ruff/Black/pip check/check_repo/vibe/skills/plan đạt, lệnh/kết quả thực ở checks.log. Không chạy lại browser/TypeScript vì không sửa web; UI checkpoint trước giữ riêng, không suy là browser v3 mới. Không chạy lại PG/S3 nhánh này hoặc CI/độc lập/production. Docker listing sau full ghi full-result.json; không còn container doc-convert trong snapshot.
