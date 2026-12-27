# Bảng phiên bản Vibecoding

| Thành phần | Phiên bản | Ngày | Nội dung |
|---|---|---|---|
| Playbook PDF gốc | 1.2 | 17/12/2026 | Nguồn 34 trang, giữ nguyên. |
| Bộ khung và tri thức | 1.2.0 | 17/12/2026 | Bản chuyển đổi đầu tiên, 52 file. |
| Bộ khung và tri thức | 1.3.0 | 17/12/2026 | Thêm hai hướng làm rõ, sổ câu hỏi, SPEC, 7 hướng dẫn khởi tạo, intake và mẫu FastAPI. |
| Bộ khung và tri thức | 1.4.0 | 18/12/2026 | 80 file, 17 prompt, tích hợp P9, gợi ý skill, cài có duyệt, kiểm tra và chọn theo task. |
| Bộ khung và tri thức | **1.5.0** | 21/12/2026 | 90 file, 21 prompt, 15 skill lõi, 14 tùy chọn. Phân loại phản hồi, kiểm chéo và phiên có giới hạn. |
| Tài liệu · Prompt 02 | 1.5.0 | 24/12/2026 | Thêm câu gọi nhanh và bản đầy đủ 8 bước để tiếp nhận repo có sẵn. Giữ nguyên thứ tự 21 prompt. |
| Bộ khung và tri thức | **1.6.0** | 24/12/2026 | 25 prompt. P22 lập kế hoạch và chia task khi cần, P23 chọn việc, P24 đồng bộ, P25 điều chỉnh. Hai luồng riêng cho dự án mới và repo có sẵn. |
| Tài liệu · Prompt 26 | 1.6.0 | 24/12/2026 | [26 prompt](playbook/prompts.md). P26 nhận hai đường dẫn, xem trước, tích hợp, đối chiếu file và tự chuyển P02 → P22. Giữ nguyên P01–P25. |
| 15 skill lõi | Theo từng skill | 21/12/2026 | Xem [sổ skill](evals/skills.csv) và trạng thái đo. |
| SPEC ứng dụng | 0.1 nháp | Do dự án điền | Tăng phiên bản khi thay đổi phạm vi trong [SPEC](docs/spec.md). |
| Sản phẩm | Chưa phát hành | Do dự án điền | Bảng riêng tại [docs/versions.md](docs/versions.md). |

Từ 1.3.0, số phiên bản bộ khung được theo dõi độc lập với tài liệu PDF. Phần bổ sung từ yêu cầu của người dùng được đánh dấu trong [chỉ mục nguồn](playbook/sources.md).

## Từ v1.5 lên v1.6

Để AI thực hiện việc tích hợp, dùng **P26** trong [bản Starter sạch](playbook/prompts.md) với hai đường dẫn. Các bước dưới đây cũng dùng được nếu bạn muốn thao tác thủ công.

1. Tạo nhánh làm việc riêng nếu cần. Trong mẫu v1.6 sạch, xem trước `python tools/vibe.py init ../repo-cu --mode existing`, xem danh sách rồi chạy lại với `--apply`. Lệnh giữ file đã tồn tại.
2. Hợp nhất các phần mới của AGENTS.md, playbook/prompts.md (P01, 02, 04, 06, 12, 14, 18 và P22–26), task, setup, hướng dẫn tạo khung, mẫu task và trạng thái. Đối chiếu cấu hình và công cụ, cập nhật kit trong vibe.json lên 1.6.0 và hợp nhất tools/manifest.json. Mã khóa của 15 skill không đổi.
3. Giữ quyết định, lịch sử, ID và việc dở. Ánh xạ phiếu cũ vào backlog, bổ sung mốc khi cần. Không ghi đè nếu repo đã có lộ trình hay công cụ quản lý riêng. Nếu dùng bảng tích hợp, chạy `python tools/plan.py check` và `python tools/plan.py next`. Chạy `python tools/vibe.py check` rồi kiểm ứng dụng bằng lệnh thật của repo.
4. Dùng P02 cho repo mới tiếp nhận. Repo đã tiếp nhận thì P12, sau đó P22 đối chiếu phần thiếu. Không tạo lại toàn bộ danh sách.

## Lịch sử nâng cấp từ 1.2, 1.3 hoặc 1.4 lên 1.5

1. Lưu trạng thái hiện có. Dùng thư mục 1.5 riêng để xem trước `python tools/vibe.py init ../repo-cu --mode existing`. So danh sách file trùng, dùng `--apply` để thêm file chưa có sau khi xem.
2. Hợp nhất thay đổi của AGENTS, README, prompts, setup, roles, sources, status và hồ sơ. Giữ dữ liệu người dùng, quy ước hiện hành và mọi quyết định có nguồn. Tránh thay hồ sơ thật bằng mẫu trắng.
3. Đối chiếu `tools/vibe.py`, `tools/skill_manager.py`, `tools/proof.py`, test, manifest, registry, lockfile, gói ngoại tuyến và thư mục skill của 1.5. So từng file trùng trước khi hợp nhất. Giữ skill đã tùy biến ở phiên bản riêng, rà diff và cập nhật khóa sau khi đã duyệt. Giữ lệnh kiểm tra hiện có, đồng bộ `kit` thành `1.5.0` trong `vibe.json`. Chỉ dùng `init` từ bộ mẫu sạch.
4. Nếu đã có SPEC, dùng hướng A và ghi nguồn vào Q-000. Nếu chưa có, dùng hướng B dựa trên hồ sơ, quyết định và repo cũ. Không tự xác nhận vì repo đã chạy.
5. Dùng Prompt 17 kiểm lại bộ lõi và các skill đã có, sau đó Prompt 15 nếu cần bổ sung. Chạy `check`, `intake` rồi verify hiện có. Kiểm phần thay đổi trước khi merge. Không chạy scaffold vào repo có ứng dụng trùng chức năng.

## Chuyển từ 1.4 mà vẫn giữ cấu hình dự án

- Giữ bản sao riêng. Đối chiếu 3 skill mới `triage-feedback`, `independent-verification` và `bounded-run` với tên hiện có. Hợp nhất 3 tên trong `core` cùng 3 mục tương ứng trong lockfile và CSV. Giữ skill tùy chọn đã cài, tham chiếu phê duyệt và kết quả đo cũ. Mười hai skill lõi giữ mã băm và phiên bản 1.4.0.
- Giữ lệnh verify của dự án, hồ sơ, task và lịch sử. Đồng bộ các sửa đổi playbook, phiên bản kit, mẫu PR và bảng theo dõi. Tránh thay cấu hình thật bằng mẫu sạch.
- Kiểm `skills audit`, `check` và `skills route independent` trên bản hợp nhất. Chạy `python tools/test_proof.py` trên bản phân phối sạch có Git. Không đưa biên nhận thử vào hồ sơ sản phẩm.
- Bản 1.5 tập trung vào bằng chứng và bàn giao. Không tự kích hoạt agent chạy nền, thu thập kênh ngoài, kiểm toán dịch vụ hoặc tự merge. Việc lọc skill theo từ khóa vẫn cần đối chiếu SPEC. Chưa có số đo tiết kiệm token.

## Khi có nguồn hoặc yêu cầu mới

Giữ nguyên bản cũ, ghi nguồn, phạm vi thay đổi, file ảnh hưởng và cách chuyển đổi. Cập nhật bảng phiên bản, [nhật ký](CHANGELOG.md), chỉ mục, lệnh kiểm và ca đánh giá. Đo lại skill thay đổi, thử khởi tạo mới và tích hợp repo cũ, rồi xuất lại bản đọc liền và ZIP từ cùng bộ file.
