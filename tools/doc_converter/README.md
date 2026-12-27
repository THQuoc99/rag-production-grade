# DOC converter · local sandbox

Q-028 chỉ cho triển khai/kiểm dữ liệu giả. [ADR-011](../../docs/decisions/ADR-011-doc-converter.md), [bằng chứng hiện hành](../../artifacts/T-012/api.documents.doc-converter/verification.md). Chưa bật .doc trong Documents API, chưa cho dữ liệu thật hoặc production.

`packages.lock.json` là inventory APT201gói đã duyệt, khóa toàn file bằng SHA trong build script. Trường nghiên cứu trong lock mô tả thời điểm resolve; installed inventory thực ở build-result/installed-packages.json. Base image được pin riêng trong Dockerfile. Không nâng version/hash hoặc thêm gói chỉ để build xanh.

Từ gốc repo, môi trường đã được Q-028 cho phép:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m scripts.build_doc_converter
.\.venv\Scripts\python.exe -X utf8 -m scripts.check_doc_converter
```

Build script dùng HTTPS tải gói chính thức, kiểm size/SHA rồi offline build. Build context chỉ Dockerfile/bridge/verified debs, không app data/secrets. Cache debs khoảng141MiB ở artifacts/T-012/doc-converter-build, không phải dependency cài trong .venv. Không phân phối image trước review nghĩa vụ thirdparty/source/notices.

Bridge nhận raw DOC trên stdin, xuất JSON có base64DOCX, checksum nguồn/đích, engine/profile/warnings và số đo; không nhận đường dẫn, URL hoặc Docker arguments từ tài liệu. `--fixture` chỉ tạo Word97 giả cố định cho harness, không chạy lệnh từ người dùng. Chỉ launcher kiểm thử đặt sandbox hiện hành; không chạy image trần rồi gọi đó là an toàn. CLI kiểm UID/NoNewPrivs/CapEff, nhưng OS network/filesystem/memory/deadline phải do launcher thực thi. No-network/readonly/capdrop/nonroot/tmpfs/bounds/cleanup nằm trong check script và được inspect thực.

ImageID sau build dùng cho kiểm, không dùng mutable tag làm provenance. Macro/update policy đã cấu hình, chưa thay kiểm fixture có macro/liên kết ngoài. Chưa xử lý canonical source assets hoặc API review pipeline. Không dùng kết quả một mẫu nhỏ làm cam kết fidelity/latency cho mọi DOC.
