# PDF processing

## Current · Hybrid-v9 near-white text · development checkpoint

Synthetic DeviceGray, DeviceRGB and DeviceCMYK near-white text still extracted through pypdf while PDFium scale1 rendered blank. Hybrid-v9 distrusts this color range and uses rendered OCR. Visible gray retains native; blank page returns `ocr_no_text` before model load; a visible invoice image passes actual OCR→review→approved citation. [RED/GREEN and backend](../../artifacts/T-013/pdf-near-white/verification.md): targeted17/17, backend without converter305/299pass/6skip with six matching source hashes. API1 native remains unchanged. This heuristic is not full visibility/redaction proof; Docker converter, corpus and production remain open.

## Current · Hybrid-v8 visible page edge · development checkpoint

Glyph bounds can exceed the visible page even when the text origin lies inside
and CropBox equals MediaBox. Hybrid-v8 audits bounded PDFium text-object
bounds on every otherwise trusted OCR-enabled text page, falling back to
rendered OCR for an overrun or unknown geometry. RED→GREEN targeted **38/38**
includes actual OCR and ASGI review→approved citation for a partly visible
canary plus a visible invoice image; see [evidence](../../artifacts/T-013/pdf-edge/verification.md).
Pure native/API 1.0 is unchanged. The extra audit costs time, and a passing
bounds check does not prove all PDF content visible. Backend without converter
passed 293/299 with six declared provider/DSN skips and matching fingerprints;
the full Docker converter, corpus and production acceptance remain open.
Hybrid-v7 below is historical.

## Previous · Hybrid-v7 clipping-path trust · development checkpoint

`W`/`W*` can clip glyphs out of the rendered PDF while pypdf still extracts
their text. Hybrid-v7 treats text shown under an active clipping path as
untrusted, including clipping inherited by Form XObjects and state restored
with `q`/`Q`; it routes the page to rendered OCR. A blank raster returns
`ocr_no_text` before model initialization. RED→GREEN targeted unit/ASGI
**19/19** at the first checkpoint, plus 4/4 no-model routing controls.
The next targeted run passed **36/36**, including real OCR of a visible image
outside the clipped text and ASGI review→approved search/citation; see
[evidence](../../artifacts/T-013/pdf-crop/verification.md).
The full Docker-converter regression remains pending.
Default API 1.0 native mode still extracts such text and must be assessed
against the replacement criteria. The v6 section below is historical.

## Hybrid-v6 · visible CropBox/MediaBox bounds · đang kiểm

PDFium render có thể trắng khi pypdf vẫn extract chữ ngoài CropBox hoặc MediaBox. Reader v6 đã thêm audit vùng nhìn thấy có trần trên trang hybrid: khi CropBox khác MediaBox hoặc gốc text nằm ngoài vùng, so text object bounds PDFium với giao visible page; chữ bị cắt, geometry không rõ hoặc hai parser bất đồng thì bỏ native và dùng rendered OCR. Trang render trắng trả `ocr_no_text` trước khi khởi tạo model; trang có ảnh vẫn dùng OCR. Chữ cùng text/cỡ/gốc vị trí được vẽ lặp sẽ chuyển sang OCR, còn lặp ở vị trí khác vẫn native; tối đa5.001 fragment vị trí được lưu. Ca CropBox/MediaBox/xoay90° và duplicate đạt actual OCR/ASGI33/33; backend không converter290/284đạt/6skip. Full v6 có converter Q-028 chưa chạy do RAM giảm mạnh khi Docker chạy. Không dùng bằng chứng v5 để nghiệm thu v6. [Partial evidence](../../artifacts/T-013/pdf-crop/verification.md). Default native vẫn có giới hạn và chưa là privacy/redaction guard.

## Hybrid-v5 · image/stroke overlap, development only

Sau một lệnh vẽ chữ, image hoặc stroke chỉ chuyển toàn trang sang OCR nếu PDFium trả object bounds giao với text object đã vẽ trước; Form được duyệt theo thứ tự và tọa độ trang. Nếu hai parser không khớp, bounds không hợp lệ hoặc vượt trần10.000object/5.000text/200.000so sánh, dùng OCR bảo thủ. Ảnh/nét vẽ nằm riêng và image vẽ trước chữ giữ native. Đây là thêm phép kiểm geometry cho hai loại paint, không thay fallback filled-path v4 hoặc default native. Reader mới `documents-pdf-hybrid-v5`/`-vi1` tách identity. [PDFium object API](https://pypdfium2.readthedocs.io/en/stable/python_api.html#pypdfium2.PdfPage.get_objects) và [bounds API](https://pypdfium2.readthedocs.io/en/stable/python_api.html#pypdfium2.PdfObject.get_bounds) được đối chiếu với runtime pin5.16.0.

RED có hai ca image/stroke phủ chữ trong khi positive control image/stroke tách biệt giữ native. Targeted22/22 không skip sau sửa, gồm OCR thật và API→review→approved citation cho raster phủ canary; full278/277pass/1skip PostgreSQL DSN,238.25s,exit0 với converter Q-028 pin và 11file source khớp. [Bằng chứng](../../artifacts/T-013/pdf-geometry/verification.md). Chưa chứng minh geometry của mọi PDF tùy biến, clipping/transparency/annotation hoặc khả năng redaction; default native vẫn giữ nguyên và có rủi ro đã ghi ở v4.

## Hybrid-v4 · late paint / occlusion, development only

Q-030 profile Việt giữ nguyên. Kiểm thứ tự paint dùng history chung giữa Form và caller, không reset bởi q/Q: filled path hoặc shading sau text đánh dấu `paint_after_text`, bỏ native của cả trang và OCR pixels render; không mask chuỗi đã bị che. Risk chỉ là lý do không tin native, không là phép chứng minh hình học. Filled background trước text vẫn giữ native; filled shape sau text dù không giao nhau có thể làm OCR thêm. Giới hạn trang/pixel/memory/timeout giữ nguyên.

Ca đỏ actual thường/Form lồng đưa HIDDEN-CANARY-999 vào nguồn; targeted30/30 sau sửa có actual Việt OCR, preview top trắng, original giữ byte, mandatory review→approved index/search/citation không có canary. [Bằng chứng](../../artifacts/T-013/pdf-occlusion/verification.md). Reader hybrid-v4 và hybrid-v4-vi1 tách cache/identity; canonical cũ vẫn đọc được.

**Phạm vi:** default native không đổi và vẫn có thể trích text bị che bằng paint (`native-default-limit.json`); không dùng kết quả này làm clearance xử lý redaction/bảo mật production. Chưa bao phủ mọi image/stroke overlay, occlusion geometry, custom glyph/color-space, annotation hoặc layouts. T-013/T-017/T-018 còn các gate tương ứng. Những checkpoint bên dưới là lịch sử.


## Hybrid-v3 · chất lượng lớp chữ, dev opt-in

Audit `pdf_text_trust.py` mở rộng kiểm Tr bằng fill-color/save-restore/Form inheritance có giới hạn, transparency/blend/transfer của used ExtGState và optional content. Trang đáng ngờ chuyển rendered OCR, không giữ hoặc mask native; nguồn là polygon/transform thực và bắt buộc review. Nền trắng rồi restore, alpha1 và state không dùng có ca giữ native, không OCR thừa. White text trên nền tối cũng ưu tiên OCR bảo thủ. Default native không chạy audit, pure native thông thường giữ reader cũ; hybrid-v3 tách profile/cache. Targeted21/21,0skip. [Bằng chứng và giới hạn](../../artifacts/T-013/pdf-layer-quality/verification.md). Hybrid-v2 dưới đây là checkpoint trước, không phải coverage mới nhất.

## T-013 · Hybrid dev opt-in

Worker được tạo với `ocr_development=True` mới dùng reader hybrid. Mặc định giữ reader native bên dưới. PDF native thuần giữ nguyên payload/profile và không nạp model OCR. Trang có ảnh hoặc nội dung quét được render PDFium trong child; chữ native có text layer khớp hai reader được giữ và che theo rectangle thật trước OCR. Text layer chứa ký tự thay thế/NUL không được phục vụ như native, chuyển OCR từ ảnh render. Khi bounds/layer không xác minh được thì lỗi có mã, không bịa bbox hoặc âm thầm ghép kết quả.

Ngân sách dev: tối đa 8 trang cần OCR, 12M pixel render tổng, cạnh dài 1600, scale tối đa2, tối đa3000 block/1M ký tự; không chạy song song nhiều model trong một child. Nguồn OCR `pdf_region` lưu page, polygon theo `pdf_render_pixels`, kích thước và ba điểm affine bitmap→PDF do PDFium cung cấp, gồm rotation/CropBox. Preview trang render cùng profile; original không thay đổi. Đã thử mixed/native/scanned/rotation90/text layer Unicode lỗi và page budget; review/index/citation và viewer PDF có bằng chứng. [Verification](../../artifacts/T-013/image-workflow/verification.md).

Chưa có layout nhiều cột/bảng xuyên trang, targeted complex VLM, cache/page retry hoặc OS egress isolation. Thứ tự hybrid hiện nhóm native trước vùng OCR trong mỗi trang, chưa chứng minh reading order tài liệu phức tạp; T-014 tiếp reconstruction. Không bật rộng hay coi mẫu Việt/Anh là nghiệm thu doanh nghiệp.

## Mặc định native T-007/T-008

Registry chọn pypdf6.21.4 native, không OCR hoặc VLM. Kiểm chữ ký, password/actions, số trang, XObject/Form lồng và ảnh. Giới hạn process1GiB/CPU30s/wall40s. Trang trắng chỉ bỏ khi không có paint operators. Ảnh/mixed trả ocr_required kèm trang, không ready phần còn lại. Bảng chỉ nhận cột ổn định, lặp header/đơn vị, không bỏ multiline không xác định được. Nguồn theo trang vật lý, không tạo bbox.

## Decision tree đích Phase2

```mermaid
flowchart TD
 P[Inspect page/region] --> T{Text đáng tin và đủ?}
 T -->|Có| N[Native extraction]
 T -->|Thiếu| O[OCR vùng thiếu]
 P --> L{Bố cục có cấu trúc?}
 L -->|Bảng hoặc nhiều cột| D[Layout/specialized parser]
 P --> I{Hình có ý nghĩa?}
 I -->|Có| V[OCR và VLM vùng khi được phép]
 I -->|Trang trí xác minh được| X[Exclude có lý do]
 N --> M[Merge và dedup có source refs]
 O --> M
 D --> M
 V --> M
 M --> Q[Quality rồi review]
```

Các route OCR/layout/VLM trong sơ đồ chưa triển khai. Không thay pypdf bằng PyMuPDF trước kiểm thương mại/giấy phép, footprint, serving và benchmark tiếng Việt. Không tái OCR text đáng tin; không tự gửi nguyên PDF ra dịch vụ ngoài.

## Nghiệm thu mở rộng

Native/scanned/mixed, unicode lỗi, multicolumn, tables xuyên trang, charts/diagram và tiếng Việt; CER/WER, numeric exact/source mapping và missing rate theo dataset thật ẩn danh. Tái dùng canonical sau extraction, không parse lại chỉ để đổi chunker. Không nối bảng qua trang nếu cột/đơn vị chưa khớp. Chưa có bằng chứng accuracy các bố cục phức tạp.

## Hybrid-v2 · lớp chữ ẩn

Development audit Tr qua painted Form bằng bounded inspector. Mode khác0 chuyển cả trang sang ảnh render/OCR, không phục vụ native/heading/table hoặc mask lớp chữ đó. Mode3/7 có ca đỏ, nested Form và invisible-only có hồi quy; API review→index→citation đạt11/11 cùng source contract tests. Native thuần thông thường không nạp model; default native không đổi. Đây là fallback bảo thủ, chưa đủ visibility analysis: alpha/white text/occlusion/OCG/duplicate còn thiếu. [Bằng chứng](../../artifacts/T-013/pdf-layer-trust/verification.md).
