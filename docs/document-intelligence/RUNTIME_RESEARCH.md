# Runtime local · Q-025 · khảo sát, chưa cài

Người dùng chốt chạy tại máy hiện tại và tối ưu. Đo lại sau dọn: ổD trống58.6GiB (trước8.48GiB), C52.2GiB; Windows vẫn thấy5.86GiBRAM/trống~0.50GiB, RTX3050Ti4GiB/trống3977MiB, driver546.30. Không dùng diskfree để suy RAM/VRAM đủ. Mỗi engine phải có admission check, bounded concurrency, lazyload, native/regionfirst và cache/modelversion thật; không giữ mọi model cùng lúc. Khi thiếu tài nguyên phải backpressure/retry/needsreview có lý do, không gọi dịch vụ AI ngoài.

Snapshot mới ngày 26/12 sau T-012: RAM hiển thị 5,996 MiB tổng, 661 MiB trống; ổ D còn 58.4 GiB. `nvidia-smi` báo RTX 3050 Ti 4,096 MiB tổng, 3,977 MiB trống và tải 0%; CIM cũng thấy AMD Radeon(TM) Graphics với AdapterRAM 2 GiB. Đây chỉ là một snapshot, AdapterRAM không phải VRAM trống; OCR candidate chạy CPU và cần admission check RAM ngay trước model load/inference, concurrency 1 làm mặc định ban đầu. Không hỏi lại Q-025 local. Office XSL có sẵn được static-inspect và pin hash trong ADR-009, chưa chạy, chờ Q-027; nhóm OCR vẫn chờ Q-026. Lượt kiểm ngày 26/12 xác nhận `.venv` chưa cài Pillow, RapidOCR, ONNX Runtime hoặc pypdfium2; không cài trong lượt này.

## Vòng khảo sát ban đầu

### Đối chiếu host và Docker sau phần native

Lượt đo tiếp theo: Windows713584KiB trống trên6139972KiB; Docker Desktop Linux được cấp2969767936byte, guest `MemAvailable=2113416KiB`. Đây là hai góc nhìn bộ nhớ cùng máy, **không cộng lại**, cũng không suy toàn bộ guest available thành ngân sách model trên Windows. Guest được đọc bằng image pgvector đã có, container `cat` không mạng/read-only/cap-drop/no-new-privileges/32MiB, tự thoát; không kéo image hoặc nạp model.

DOC converter đang thẩm định LibreOffice headless trong sandbox Linux. [Debian Writer no-GUI](https://packages.debian.org/trixie/libreoffice-writer-nogui) và [python3-uno](https://packages.debian.org/trixie/python3-uno) hiện liệt kê cùng bản `4:26.8.3.1-0+deb13u1`. [LibreOffice security](https://www.libreoffice.org/security/) ghi bản26.8.3 xử lý các advisory mới; chỉ xem version này chưa đủ chứng minh toàn dependency an toàn. Chưa pin base digest/closure/license toàn nhóm, chưa kéo/build/cài hoặc chạy converter.

Checkpoint tiếp theo đã pin base/closure theo [ADR-011](../decisions/ADR-011-doc-converter.md), mở Q-028 cho build/kiểm dữ liệu giả:201deb,138source,141MiB nén/463MiB installed từ empty status. Đã thu mọi notice/tracker record;4copyright404 được đọc tĩnh từ deb có size/SHA khớp. Không fetch/install binary toàn nhóm; chưa pull/build image. Distro tracker có249dòng trên35source chưa clear callpath; không dùng số này làm249exploit áp dụng hoặc tuyên bố an toàn. Production/security/license distribution vẫn chưa được duyệt.

APT HTTPS lúc đầu lỗi certificate trong image nghiên cứu đã có. Đã dùng **public CA bundle certifi hiện có** mount read-only và chỉ định CaInfo, giữ TLS verification lẫn GPG InRelease; không tắt kiểm chứng hoặc thêm rootCA lạ. apt-get -s chạy từ metadata chỉ Debian chính thức, tmpfs/read-only/cap-drop/no-new-privileges/CPU1/256MiB; không cài hoặc chạy LibreOffice. Log ban đầu và log đạt được giữ riêng trong artifacts.

UNO load cần các hằng tên [`MacroExecMode.NEVER_EXECUTE`](https://api.libreoffice.org/docs/idl/ref/namespacecom_1_1sun_1_1star_1_1document_1_1MacroExecMode.html) và [`UpdateDocMode.NO_UPDATE`](https://api.libreoffice.org/docs/idl/ref/namespacecom_1_1sun_1_1star_1_1document_1_1UpdateDocMode.html), cùng OS network/resource/filesystem isolation. Không xem `--headless --convert-to` đơn lẻ là đã bảo đảm mọi yêu cầu. Khi phương án nhóm cụ thể đủ để duyệt mới mở câu dependency riêng; Q-026/Q-027 hiện vẫn chờ.

- [LibreOffice](https://www.libreoffice.org/download/) là ứng viên converterDOC theo Master9. Chưa cài, chưa chọn build/containerdigest; cần macrodisabled/no-network/temporaryFS/resource/time/malware policy và kiểm local tương thích.
- [Pillow13.0.0](https://pypi.org/project/pillow/13.0.0/) wheelCPython3.12Windows, Python>=3.11, MIT-CMU và license phụ thuộc kèm wheel. Base không cần dependency runtime Python khác. Chưa cài.
- [pypdfium2 5.16.0](https://pypi.org/project/pypdfium2/5.16.0/) wheelWindows, wrapperBSD-3/Apache-2 và PDFium/thirdpartynotices. Không cần Python runtime dep bắt buộc, có thể dùng Pillow khi đã được duyệt. Không chọn strong-copyleft parser chỉ từ tên preferred candidate. Không bật V8/XFA tùy chọn.
- [PaddleOCR-VL](https://huggingface.co/PaddlePaddle/PaddleOCR-VL) và [Qwen3-VL-2B](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct) là ứng viên OCR/VLM, không phải yêu cầu cài đồng thời. Phải kiểm từngmodelrevision/license/serving/CUDA/VRAM/CPU/vietnamese benchmark trước chọn. Không tải weights chỉ từ modelcard quảng cáo.

Wheel Pillow/pypdfium được đọc vào memory từ URL PyPI metadata, SHA256 khớp; ghi metadata/license bytes và hash tại artifacts/document-intelligence/20261225/image-dependency-review.json. Chưa cài vào .venv hoặc sửa requirements. Đã lưu đầy đủ notices; chưa hoàn tất review pháp lý phân phối mọi thirdparty license, không suy từ wrapperlicense là toànbinary chỉ có1license. Một notice FreeType dùng Latin1, đã decode tường minh và giữ hashbyte, không errors=replace.

## Phát hiện cần xử lý trước cài

MetadataPyPI Pillow13.0.0 có advisory GHSA-rr9w-vmjp-9cg9 (CVE-2026-137940), fixed_in chưa liệt kê. Advisory mô tả lỗi integer divide/modulo trong ImageMath với modeI, không phải bằng chứng mọi thao tác decode bị khai thác. Không chạyPoC hoặc dùng ImageMath. Trước chọn phải kiểm releasepatch hoặc đánh giá callpath/loại trừ ImageMath và modeI trong sandbox. Không tự bỏ advisory chỉ để cài latest; không coi advisorylisttrống là full CVE audit. pypdfium2 metadata hiện chưa liệt kê advisory, nativebinary vẫn phải sandbox/resourcebounded.

P15/P17 yêu cầu đề xuất đúng engine/version/hash/quyền/đánh đổi sau thẩm định, rồi cài nhóm được phép; chưa có Q riêng duyệt nhóm mới nên chưa cài. Q-025 chốt **đích local**, không tự biến thành quyền tải mọi model/dependency. Còn có thể thực hiện quality/review/API/UI bằng stack có sẵn trong lúc hoàn thiện phương án runtime.

Các vòng tiếp theo cần so giải pháp nhẹ trên CPU với model GGUF/quantized tương thích CUDA/CPU nếu runtime hỗ trợ: chỉ chọn theo nguồn chính thức và benchmark thực. Đây là nghiên cứu tiếp do điều kiện local vừa chốt, không hạ mục tiêu Master thành OCR chất lượng thấp hoặc API adapter không có engine chạy.
