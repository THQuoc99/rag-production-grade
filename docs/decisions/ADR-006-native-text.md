# ADR-006 · parser Markdown AST và TXT đa bảng mã

25/12/2026 · T-009 / DI-02 · Được người dùng duyệt theo Q-022 ngày25/12/2026. Triển khai đúng ba gói đã chốt, không nâng gói khác.

## Nhu cầu và thứ tự P9

Repo đã có registry/canonical/worker bounded/S3/cache/ACL và MD block reader thủ công. Bản MD chưa có AST cho nestedlists/footnotes/frontmatter/math; TXT chỉ nhận UTF8BOM. Không rewrite pipeline hoặc chuyển sang DB/service mới.

Đã kiểm repo→PyPI metadata→GitHub source/docs chính thức, tối đa năm lựa chọn trong vòng này.

| Lựa chọn | Phiên bản/nguồn/license | Đánh đổi | Đề xuất |
|---|---|---|---|
| markdown-it-py + mdit-py-plugins + mdurl | 4.4.0 +0.8.0 +0.1.2, MIT theo classifiers/PyPI pages và upstreamlicense | CommonMark tokens/tree, source line map, table builtin; plugins cho frontmatter/footnote/math. Python>=3.10, plugins yêu cầu markdown-it-py>=3,<5, mdurl~=0.1 nên nhóm chọn tương thích metadata | Chọn cho MD |
| Pythoncodecs/unicodedata sẵn có | Python3.12 hiện có, PSF | Strictdecode có BOM và lựa chọn rõ, không đoán thống kê. Người dùng chọn encoding khi thiếu bằng chứng | Chọn cho TXT |
| charset-normalizer | Chưa chọn phiên bản/cài | Có heuristic nhưng không bảo đảm tiếngViệt hay1258, vẫn phải có explicit selection khi mơ hồ | Chưa cần thêm |
| Bộ MD thủ công đang có | documents-structure-v1 trong repo | Không thêmdep nhưng thiếuAST; không mở rộngregex thành parser mới | Giữ cho revision cũ/rollback, thay luồng nạp MD mới sau kiểm |
| LibreOfficeHeadless cho DOC | Chưa có trên PATH, chưa chọnimage/version | Cần sandboxno-network, macro disabled, tempvolume, derivativeDOCX/hash và timeout, footprint lớn | Tách phầnDOC, không nằm trong lượt cài ba gói nhỏ |

## Nguồn đã kiểm

- [markdown-it-py4.4.0](https://pypi.org/project/markdown-it-py/4.4.0/), [upstream](https://github.com/executablebooks/markdown-it-py).
- [plugins0.8.0](https://pypi.org/project/mdit-py-plugins/0.8.0/), [upstream](https://github.com/executablebooks/mdit-py-plugins).
- [mdurl0.1.2](https://pypi.org/project/mdurl/0.1.2/).
- [Security](https://markdown-it-py.readthedocs.io/en/latest/security.html), [tokens/tree API](https://markdown-it-py.readthedocs.io/en/latest/using.html), [plugins](https://mdit-py-plugins.readthedocs.io/en/latest/), [codecs Python](https://docs.python.org/3.12/library/codecs.html).

MetadataPyPI không liệt kê advisory cho ba version tại lần xem, không thay full dependency vulnerability audit hoặc bảo đảm an toàn. Đã cài đúng ba phiên bản theo Q-022 bằng --no-deps sau khi kiểm resolution; pip check đạt. Benchmark doanh nghiệp và full vulnerability audit chưa thực hiện.

## Phạm vi được đề xuất duyệt

Thêm đúng markdown-it-py==4.4.0, mdit-py-plugins==0.8.0 và mdurl==0.1.2 vào requirements.txt, cài trong .venv hiện có. Nativeparser đang khai báo cùng nhómcore pypdf/python-docx nên tái dùng cách đóng gói đó, CI hiện cài requirements sẽ nhận nhóm mới. Không nâng version các gói hiện có hoặc tự cài thêm nếu resolution có khác biệt ngoài nhóm đã duyệt.

TXT dùng codecs chuẩn, không cần charset-normalizer. Giữ UTF8 làm mặc định, BOM làm bằng chứng UTF16, không cóBOM cần lựa chọn nếu khôngUTF8. Encodinglựa chọn là metadata của revision và fingerprint, không thay byte gốc. Source trích đóng băng sau NFC/line-endingnormalization, locator Unicode tính trên source đó. Reader/cacheprofile mới, không sửa revision/chunk cũ.

## AST và bảo mật

Phân tích một lần ra tokens/tree rồi canonical, không renderHTML để xử lý nguồn. Giữ source line mapping, sourceblock text/ref, bảngrowheadersunits. Frontmatter là dữ liệu, khôngyaml.load hoặc dùng để tự cấp quyền/ghi đè metadata doanh nghiệp. Không tải URL/image, không thực thi code/math/HTML. UI dùng escaped text hiện có; không đưa HTML chưa sanitize vào DOM. Giới hạn file/text/chunks/process hiện có tiếp tục áp dụng, lỗi cấu trúc không công bố một phần.

## Migration / rollback / kiểm

Metadataencoding cần lưu theo revision qua migrationcộng thêm và APIoptional tương thích. Không tự khởi tạo hoặc migrateDB thật. Metadata phải được validate trước envelope để TXTđúngencoding được kiểm mà không nới binarysignature. Parserchild chỉ nhậnngữcảnh encoding cần thiết, không credential.

Rollback giữ tables/sourceoriginal; không giả v1reader biết v2profile. Tạm dừng nhận định dạng mới nếu API/worker không đồng bộ, không truncate. Test AC theo T-009 qua HTTP/canonical/source/download và browser, không dùng skill package làm quyền cài test runner/model. DOC/OCR/VLM và deployment vẫn chờ bước riêng.

## Các bất biến cần bảo toàn khi triển khai

Fingerprint UTF8 cũ cần đối chiếu cách serialize metadata trước khi thêm trường encoding; request cũ không gửi trường mới phải replay đúng job cũ sau upgrade. Không thêm default mới vào fingerprint một cách vô điều kiện làm đổi hash và trả409sai. Encoding khác/byte khác thật với cùng key vẫn phải409. Đây là ca hồi quy bắt buộc.

Canonical/locator mở rộng phải đọc được snapshot1.0 cũ, không sửa offset đã đóng băng. Nếu bổ sung loại block/metadata mới thì ghi rõ contract Documents và khả năng rollback; không giả định binary cũ có extra-forbid đọc được dữ liệu mở rộng. Mọi thay đổi schema chỉ cộng thêm, không rebuild/drop dữ liệu để nới CHECK. Quyết định cụ thể phải được ghi trước code, không né bằng cách giả cờ capability hoặc flatten cấu trúc.

## Contract triển khai T-009

Giữ envelope canonical schema_version=1.0 và các CHECK hiện có; thêm text_encoding tùy chọn và các block_type list/blockquote/front_matter/footnote/math/reference/html/image. Reader v2 phân biệt nội dung mới bằng reader_version; API Documents/canonical và UI được nâng cùng nhau. Đây là mở rộng contract Documents nội bộ trong giai đoạn thử, không đổi API1. Consumer strict của binary cũ có thể không đọc được các trường/enum mới; chưa tuyên bố forward compatibility hoặc hỗ trợ rolling downgrade.

Code mới đọc snapshot1.0 thiếu text_encoding như None và không viết lại snapshot/source cũ. Migration native_text chỉ thêm cột nullable/CHECK và marker quyền SELECT; không backfill, rebuild hoặc drop. Rollback giữ dữ liệu, dừng nhận job mới và giữ bộ đọc mới cho snapshot mới; không chạy binary cũ trên dữ liệu mở rộng nếu chưa có adapter đã kiểm. UTF8 default/explicit/BOM dùng fingerprint cũ, encoding khácUTF8 được thêm vào fingerprint. Original bytes không đổi.

Khối code/table/list/quote/frontmatter/footnote/math lớn hơn giới hạn splitter900 ký tự bị từ chối nguyên job thay vì cắt mất cấu trúc. UI nêu hướng tách tệp/khối khi lỗi, chưa hứa hỗ trợ mọi Markdown hoặc DOC. HTML được tokenize như dữ liệu để giữ nguồn, không render.

[Baseline quan sát](../../artifacts/skill-review/20261225/native-baseline.json) đã tái hiện UTF16upload415invalid_utf8, bảng Markdown có escapedpipe bị422unsupported_table. Thử codecs chuẩn xác nhận cp1258→NFC giữ mẫu tiếngViệt, không phải kiểm tính năng mới đã triển khai. Đã kiểm đúng ba gói/license/runtime trong T-009; benchmark doanh nghiệp và full vulnerability audit còn chưa thực hiện. Kết quả và giới hạn ở artifact T-009.

