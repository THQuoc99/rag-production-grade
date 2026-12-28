# MASTER IMPLEMENTATION SPECIFICATION
# ENTERPRISE DOCUMENT INTELLIGENCE & RAG PIPELINE V2.0

> Thay đổi yêu cầu 28/12/2026: Không tiếp nhận Word `.doc` cũ; người dùng tự lưu thành `.docx` trước khi tải lên. Bỏ yêu cầu chuyển đổi DOC/LibreOffice và các tiêu chí nghiệm thu phụ thuộc converter. Các mục legacy DOC bên dưới là lịch sử và không còn là yêu cầu triển khai; giữ yêu cầu DOCX, PDF, ảnh và các định dạng khác. Không suy ra cho phép xóa file gốc hoặc xử lý dữ liệu cũ.

## 01. ROLE AND OBJECTIVE

Act as a Principal Software Architect, Senior AI Engineer, Senior Backend Engineer, Senior Frontend Engineer, RAG Engineer, MLOps Engineer, QA Engineer and Enterprise Security Engineer.

Nhiệm vụ của bạn là phân tích, cải tiến, triển khai và tích hợp hoàn chỉnh Document Intelligence & RAG Processing Pipeline vào hệ thống hiện tại.

Đây là hệ thống dành cho doanh nghiệp và người dùng thực tế.

Không xây dựng demo, proof of concept hoặc prototype.

Mục tiêu:

- Production reliability.
- High document extraction accuracy.
- High retrieval accuracy.
- Vietnamese and English support.
- Intelligent document processing.
- Human-in-the-loop validation.
- Low latency.
- Cost efficiency.
- Resource efficiency.
- Scalability.
- Maintainability.
- Extensibility.
- Enterprise security.
- Source traceability.
- Professional enterprise UI/UX.

Phải triển khai end-to-end từ khi người dùng upload tài liệu đến khi tài liệu được sử dụng trong RAG, bao gồm cả quá trình kiểm duyệt, chỉnh sửa, cập nhật, xử lý lại và quản lý phiên bản.

---

## 02. EXECUTION RULES — MANDATORY

Trước khi coding:

1. Đọc AGENTS.md, README, SPEC và architecture documents hiện tại.
2. Kiểm tra Git working tree và bảo toàn các thay đổi hiện có của người dùng.
3. Phân tích repository structure.
4. Phân tích backend, frontend, database và infrastructure.
5. Xác định document processing pipeline hiện tại.
6. Xác định OCR, VLM, chunking, embedding, indexing và retrieval hiện tại.
7. Xác định các module có thể tái sử dụng.
8. Kiểm tra dependency versions, licensing và compatibility.
9. Kiểm tra CPU, GPU, RAM, storage và deployment constraints.
10. Xác định migration requirements và backward compatibility.

Phân loại từng component:

- KEEP: Giữ nguyên.
- REUSE: Tái sử dụng.
- REFACTOR: Cải tiến.
- REPLACE: Thay thế có lý do.
- ADD: Bổ sung.
- DEPRECATE: Loại bỏ theo migration plan.

Không tự ý rewrite toàn bộ hệ thống.

Không tạo architecture mới nếu architecture hiện tại có thể mở rộng.

Không tạo microservices, databases, dependencies hoặc APIs trùng lặp chức năng.

Không thay đổi design system hiện tại nếu không cần thiết.

Không xóa hoặc ghi đè dữ liệu production.

Không thực hiện destructive migrations hoặc production deployment khi chưa được phê duyệt.

Không tự động gửi dữ liệu doanh nghiệp đến external AI services.

### Execution strategy

Thực hiện theo từng phase và từng task nhỏ.

Sau khi hoàn thành architecture audit:

- Tạo implementation plan.
- Xác định dependencies.
- Xác định acceptance criteria.
- Bắt đầu task đầu tiên nếu không có blocker.
- Implement production code.
- Run targeted tests.
- Fix implementation-related failures.
- Update progress documentation.
- Stop at a stable checkpoint.

Không cố triển khai toàn bộ specification trong một execution.

---

## 03. IMPLEMENTATION DOCUMENTATION

Tạo hoặc cập nhật các tài liệu sau theo conventions của repository hiện tại:

```text
docs/document-intelligence/
    MASTER_SPEC.md
    ARCHITECTURE.md
    IMPLEMENTATION_PLAN.md
    PDF_PROCESSING.md
    IMAGE_PROCESSING.md
    HUMAN_REVIEW.md
    CHUNKING.md
    INDEXING.md
    API_CONTRACTS.md
    SECURITY.md
    BENCHMARK.md
    PROGRESS.md
```

Không tạo tài liệu trùng lặp nếu repository đã có tài liệu tương đương.

PROGRESS.md phải ghi rõ:

- Current phase.
- Completed tasks.
- Pending tasks.
- Changed files.
- Architecture decisions.
- Test results.
- Known issues.
- Blockers.
- Next task.

Các tài liệu này là persistent implementation context để tránh phải đọc lại toàn bộ repository và conversation history trong mỗi execution.

---

## 04. SUPPORTED DOCUMENT FORMATS

Hỗ trợ tối thiểu:

| Format | Strategy |
|---|---|
| PDF | Adaptive hybrid document processing |
| DOCX | Native structured parsing |
| DOC | Sandboxed conversion to DOCX |
| Markdown / MD | AST-based parsing |
| TXT | Encoding-aware text parsing |
| PNG | Adaptive image processing |
| JPG / JPEG | Adaptive image processing |
| TIFF | Multi-page image processing |
| WEBP | Adaptive image processing |

Kiến trúc phải có khả năng mở rộng thêm HTML, PPTX, XLSX, CSV mà không thay đổi toàn bộ downstream pipeline.

Mỗi format có processor riêng nhưng phải tạo chung Canonical Document Representation.

---

## 05. MASTER END-TO-END WORKFLOW

```text
USER UPLOAD
    |
    v
Authentication & Authorization
    |
    v
Upload Session & Quarantine Storage
    |
    v
File Validation & Security Inspection
    |
    +-- Invalid --> Reject
    |
    v
Immutable Original Asset Storage
    |
    v
Document & Version Creation
    |
    v
Durable Processing Job
    |
    v
Background Job Queue
    |
    v
Document Type Detection
    |
    v
Intelligent Processor Router
    |
    +-- PDF Processor
    +-- DOCX Processor
    +-- Legacy DOC Processor
    +-- Markdown Processor
    +-- TXT Processor
    +-- Image Processor
    |
    v
Native Extraction / OCR / VLM
    |
    v
Document Reconstruction
    |
    v
Canonical Document Draft
    |
    v
Automated Quality Validation
    |
    v
Review Policy Engine
    |
    +-- PASS ----------> Auto Approval
    |
    +-- RETRY ---------> Targeted Fallback
    |                         |
    |                         v
    |                   Quality Validation
    |
    +-- NEEDS REVIEW --> Human Review
    |                         |
    |                         v
    |                   Compare / Correct
    |                         |
    |                         v
    |                   Revalidation
    |                         |
    |                         v
    |                   Human Approval
    |
    +-- FAILED --------> Block Processing
    |
    v
Approved Canonical Document Revision
    |
    v
Adaptive Structure-aware Chunking
    |
    v
Parent-Child Mapping
    |
    v
Chunk Validation & Context Enrichment
    |
    v
Embedding Generation
    |
    v
Dense & Sparse Index Staging
    |
    v
Index Validation
    |
    v
Version Activation
    |
    v
DOCUMENT READY
    |
    v
Permission-aware RAG Retrieval
    |
    v
Grounded Answer & Source Citation
```

Không cho phép unapproved content xuất hiện trong active retrieval index.

---

## 06. FILE UPLOAD AND SECURITY

### Upload workflow

Khi người dùng upload tài liệu:

- Authenticate user.
- Validate workspace permissions.
- Validate storage quota.
- Validate upload quota.
- Validate file size.
- Support multiple file upload.
- Support streaming hoặc multipart upload nếu cần.
- Calculate SHA-256 hash.
- Detect duplicates trong phạm vi tenant được phép.
- Store file in quarantine.
- Perform security inspection.
- Move valid file to immutable original storage.
- Create document record.
- Create document version.
- Create durable processing job.
- Dispatch background job.

Sử dụng transactional outbox hoặc cơ chế tương đương để tránh database record đã được tạo nhưng job không được dispatch.

### Security validation

Kiểm tra:

- Extension.
- MIME type.
- File signature.
- Corrupted file.
- Password-protected file.
- Unsupported format.
- File size.
- Page count.
- Image dimensions.
- Malware.
- ZIP bombs.
- Decompression bombs.
- Path traversal.
- Embedded scripts.
- Macros.
- External references.

Không thực thi nội dung nhúng trong tài liệu.

Không tự động tải external URLs.

Parser và conversion workers phải được sandbox phù hợp.

### API response

Sau khi file được tiếp nhận an toàn và job được lưu bền vững, trả về HTTP 202 Accepted hoặc response convention tương đương.

```json
{
  "document_id": "doc_001",
  "document_version_id": "version_001",
  "job_id": "job_001",
  "processing_status": "queued",
  "review_status": "not_started",
  "availability_status": "not_ready"
}
```

Không block HTTP request để chờ OCR, VLM, chunking hoặc embedding.

---

## 07. DOCUMENT PROCESSOR ARCHITECTURE

Thiết kế interface thống nhất cho tất cả processors.

```python
class BaseDocumentProcessor:
    def supports(self, file_metadata):
        raise NotImplementedError

    def inspect(self, source_asset):
        raise NotImplementedError

    def extract(self, source_asset, processing_context):
        raise NotImplementedError

    def normalize(self, extraction_result):
        raise NotImplementedError
```

Logical implementations:

```text
DocumentProcessorRegistry
    PDFProcessor
    DOCXProcessor
    LegacyDOCProcessor
    MarkdownProcessor
    TextProcessor
    ImageProcessor
```

Tách biệt các trách nhiệm:

- Format detection.
- Processor selection.
- Inspection.
- Extraction.
- Reconstruction.
- Normalization.
- Quality validation.
- Review.
- Chunking.
- Embedding.
- Indexing.

Document processors không được trực tiếp ghi dữ liệu vào active Vector Database.

---

## 08. PDF PROCESSING — ADAPTIVE HYBRID PIPELINE

### Core principles

- Native extraction first.
- OCR only when necessary.
- VLM only when meaningful.
- Page-level routing.
- Region-level routing.
- Structure preservation.
- Source traceability.
- Avoid redundant inference.

### PDF inspection

Preferred candidate: PyMuPDF.

Kiểm tra từng trang:

- Page dimensions.
- Rotation.
- Text layer.
- Text coverage.
- Image coverage.
- Text spans.
- Font metadata.
- Unicode validity.
- Invalid characters.
- Hidden text.
- Duplicate text.
- Vector drawings.
- Embedded images.
- Reading order.
- Layout complexity.

Không mặc định PDF có text layer là PDF có nội dung chính xác.

### Page classification

Phân loại theo hai chiều độc lập.

Source type:

- Native.
- Scanned.
- Mixed.

Layout complexity:

- Simple.
- Moderate.
- Complex.

Region types:

- Heading.
- Paragraph.
- List.
- Table.
- Chart.
- Diagram.
- Image.
- Formula.
- Form.
- Header.
- Footer.
- Footnote.

### Processing decision matrix

| Source | Simple | Moderate | Complex |
|---|---|---|---|
| Native | Native extraction | Native + layout | Native + specialized parsing / VLM |
| Scanned | OCR | Layout-aware OCR | Layout OCR + specialized parsing / VLM |
| Mixed | Region hybrid | Region hybrid + layout | Region hybrid + specialized parsing / VLM |

Các route không loại trừ lẫn nhau.

Một trang có thể đồng thời sử dụng native extraction, OCR và VLM cho các vùng khác nhau.

### PDF workflow

```text
PDF Inspection
    |
    v
Page Analysis
    |
    v
Layout Detection
    |
    v
Region Classification
    |
    +-- Reliable Text --> Native Extraction
    +-- Missing Text ---> OCR
    +-- Table ---------> Table Parser
    +-- Formula -------> Formula Parser
    +-- Chart ---------> Chart Parser / VLM
    +-- Diagram -------> OCR + VLM
    +-- Image ---------> Shared Image Processor
    +-- Decorative ----> Exclude from Retrieval
    |
    v
Merge Extraction Results
    |
    v
Deduplicate Overlapping Content
    |
    v
Page Reconstruction
    |
    v
Cross-page Reconstruction
    |
    v
Canonical Document Draft
```

### Native extraction

Preferred candidate: PyMuPDF.

Extract:

- Text.
- Text spans.
- Bounding boxes.
- Page references.
- Font metadata.
- Images.
- Drawing regions.
- Reading order signals.

Không OCR lại các vùng có text layer đáng tin cậy.

Đối với PDF nhiều cột hoặc có bảng, bổ sung layout analysis.

### Layout detection

Candidates:

- PP-DocLayout.
- Docling layout models.
- Integrated document parsing models.

Không chạy nhiều layout models trùng lặp chức năng nếu không cần.

### OCR processing

Preferred candidate: PaddleOCR-VL.

Benchmark trên tài liệu tiếng Việt và tiếng Anh thực tế.

Workflow:

```text
Page / Region
    |
    v
Adaptive Rendering
    |
    v
Image Preprocessing
    |
    v
Layout-aware OCR
    |
    v
Structured Extraction
    |
    v
Quality Validation
```

Image preprocessing:

- Orientation correction.
- Deskew.
- Denoising.
- Dewarping.
- Contrast enhancement.
- Adaptive resolution.

Chỉ áp dụng preprocessing phù hợp với chất lượng ảnh.

Không làm mất chữ nhỏ, dấu tiếng Việt hoặc chi tiết bảng biểu.

Không tạo bounding boxes giả nếu engine không cung cấp hoặc không xác định được đáng tin cậy.

### Complex region processing

Preferred VLM candidate: Qwen-VL.

Sử dụng cho:

- Charts.
- Diagrams.
- Flowcharts.
- Screenshots.
- Infographics.
- Organizational charts.
- Meaningful visual relationships.
- Complex forms khi specialized parser không đủ.

Ưu tiên crop region và cung cấp caption hoặc surrounding context.

Không gửi toàn bộ PDF vào VLM.

Full-page inference chỉ sử dụng khi cần thiết và có resource budget.

### PDF optimization

- Page-level parallelism.
- Region-level task execution.
- Adaptive rendering resolution.
- Bounded concurrency.
- GPU batching nếu hỗ trợ.
- Model warm pool.
- Rendering cache.
- Extraction cache.
- Partial retry.
- Checkpoint.
- Resource-aware scheduling.
- Avoid repeated parsing.
- Avoid repeated rendering.

Cache key phải bao gồm source hash, region identity, model version, processor version và configuration.

---

## 09. DOC AND DOCX PROCESSING

### DOCX

Preferred candidates:

- Docling.
- python-docx.
- OOXML parsing.

Native structured extraction:

- Document title.
- Heading hierarchy.
- Paragraphs.
- Nested lists.
- Tables.
- Merged cells.
- Images.
- Captions.
- Hyperlinks.
- Footnotes.
- Endnotes.
- Headers.
- Footers.
- Sections.
- Formulas.
- Page breaks.
- Metadata.

Bảo toàn thứ tự giữa paragraph, table và image.

Không chuyển toàn bộ DOCX sang PDF để OCR.

Embedded images chuyển sang Shared Image Processing Service.

Không tạo page numbers giả.

Source references sử dụng section, paragraph, table, element ID hoặc rendered page mapping nếu có.

### Legacy DOC

Preferred candidate: LibreOffice Headless.

```text
Legacy DOC
    |
    v
Sandboxed Conversion Worker
    |
    v
DOCX Conversion
    |
    v
Conversion Validation
    |
    v
DOCX Processor
```

Yêu cầu:

- Disable macros.
- Disable external network.
- Resource limits.
- Timeout.
- Isolated temporary filesystem.
- Preserve original DOC.
- Preserve converted DOCX.
- Record conversion warnings.

---

## 10. MARKDOWN PROCESSING

Preferred candidate: markdown-it-py.

Sử dụng AST-based parsing.

Extract:

- YAML front matter.
- Headings.
- Paragraphs.
- Nested lists.
- Tables.
- Code blocks.
- Inline code.
- Blockquotes.
- Links.
- Images.
- Footnotes.
- Mathematical expressions.
- Source line ranges.

```text
Markdown
    |
    v
Encoding Validation
    |
    v
AST Parsing
    |
    v
Heading & Section Reconstruction
    |
    v
Block Normalization
    |
    v
Canonical Document Draft
```

Không flatten Markdown thành plain text trước khi chunking.

Không chia code blocks và tables tùy ý.

Không tự động tải remote images.

Sanitize embedded HTML trước khi hiển thị.

Bảo toàn source line mapping.

---

## 11. TXT PROCESSING

Preferred candidate: charset-normalizer.

Sử dụng lightweight deterministic processing.

Hỗ trợ:

- UTF-8.
- UTF-8 BOM.
- UTF-16.
- Windows-1258 khi phù hợp.
- Unicode normalization.
- Line ending normalization.
- Paragraph detection.
- Sentence detection.
- Basic heading detection.
- List detection.
- Line references.
- Character offsets.

```text
TXT
    |
    v
Encoding Detection
    |
    v
Safe Decoding
    |
    v
Paragraph & Structure Detection
    |
    v
Canonical Document Draft
```

Không silently replace invalid characters.

Không làm mất dấu tiếng Việt.

Không sử dụng OCR hoặc VLM cho TXT thông thường.

Nếu encoding không xác định đáng tin cậy, chuyển Needs Review hoặc yêu cầu người dùng chọn encoding.

---

## 12. SHARED IMAGE PROCESSING SERVICE

Xây dựng Image Processing Service dùng chung cho:

- Standalone images.
- PDF embedded images.
- DOCX embedded images.
- Scanned pages.
- Local Markdown image assets.

### Image classification

- Document image.
- Text image.
- Table image.
- Chart.
- Diagram.
- Screenshot.
- Photograph.
- Product image.
- Decorative image.
- Unknown image.

### Image routing

| Image type | Processing |
|---|---|
| Document image | Layout-aware OCR |
| Text image | OCR |
| Table image | OCR + Table Parser |
| Chart | OCR + Chart Parser / VLM |
| Diagram | OCR + VLM |
| Screenshot | OCR + VLM |
| Photograph | VLM nếu có giá trị nghiệp vụ |
| Decorative | Exclude from retrieval |
| Unknown | Conservative fallback / Review |

Không bỏ qua hình ảnh quan trọng chỉ dựa trên classifier không chắc chắn.

### Image workflow

```text
Image Input
    |
    v
Safe Image Decoding
    |
    v
Orientation & Resolution Analysis
    |
    v
Image Classification
    |
    v
Intelligent Router
    |
    +-- OCR
    +-- VLM
    +-- OCR + VLM
    +-- Specialized Parser
    +-- Skip
    |
    v
Structured Image Block
    |
    v
Quality Validation
    |
    v
Review Policy
```

### VLM structured output

Yêu cầu VLM trả về JSON schema hợp lệ.

Lưu riêng:

- Original caption.
- OCR text.
- Visual description.
- Entities.
- Relationships.
- Visible chart values.
- Uncertainties.
- Source asset references.
- Model version.
- Validation status.

Không cho phép VLM tự tạo số liệu không nhìn thấy.

Không đánh đồng generated descriptions với verified facts.

Không tự động sửa OCR bằng VLM nếu không có bằng chứng từ source.

### Image retrieval

Phase 1:

- OCR text.
- Approved visual description.
- Context enrichment.
- Text embedding.
- Original image citation.

Phase 2 nếu có nhu cầu:

- Visual embeddings.
- Multimodal retrieval.
- Query-time VLM.
- Retrieval fusion.

Candidates cho advanced visual retrieval:

- SigLIP.
- CLIP.
- ColPali-family visual document retrieval.

Không bắt buộc triển khai tất cả.

---

## 13. CANONICAL DOCUMENT REPRESENTATION

Tất cả processors phải tạo chung Canonical Document Schema.

Preferred candidate: Pydantic hoặc schema framework hiện tại.

Ví dụ:

```json
{
  "schema_version": "1.0",
  "document_id": "doc_001",
  "document_version_id": "version_001",
  "revision_id": "revision_001",
  "tenant_id": "tenant_001",
  "source_format": "pdf",
  "language": ["vi", "en"],
  "metadata": {
    "title": "Document title",
    "file_name": "document.pdf",
    "page_count": 32,
    "file_hash": "sha256_hash"
  },
  "blocks": [
    {
      "block_id": "block_001",
      "block_type": "paragraph",
      "parent_block_id": null,
      "reading_order": 1,
      "heading_path": [
        "Chapter 1",
        "Section 1.1"
      ],
      "content": {
        "text": "Extracted content"
      },
      "source_refs": [
        {
          "asset_id": "asset_001",
          "page_number": 1,
          "bbox": [0.1, 0.2, 0.8, 0.3],
          "coordinate_system": "normalized_top_left"
        }
      ],
      "provenance": {
        "method": "native",
        "engine": "pymupdf",
        "engine_version": "installed_version"
      },
      "quality": {
        "status": "pending",
        "warnings": []
      },
      "review": {
        "status": "not_reviewed"
      }
    }
  ]
}
```

Block types:

- Heading.
- Paragraph.
- List.
- List item.
- Table.
- Table cell.
- Chart.
- Diagram.
- Image.
- Formula.
- Code block.
- Blockquote.
- Caption.
- Footnote.
- Header.
- Footer.
- Form field.

Source references:

- PDF page number.
- Bounding box.
- Coordinate system.
- Page dimensions.
- DOCX element ID.
- Section ID.
- Paragraph ID.
- Table ID.
- Markdown line range.
- TXT line range.
- Character offsets.
- Original asset ID.

Không tạo source references giả.

Canonical Document là source of truth của downstream processing, còn original document là nguồn bằng chứng gốc.

Markdown, HTML và plain text là derived representations.

---

## 14. DOCUMENT RECONSTRUCTION

Thực hiện:

- Reading order reconstruction.
- Heading hierarchy reconstruction.
- Paragraph merging.
- Multi-column reconstruction.
- Cross-page paragraph reconstruction.
- Cross-page table reconstruction.
- Table header association.
- Caption association.
- Footnote association.
- Duplicate content removal.
- Header/footer classification.
- Unicode normalization.
- Source mapping preservation.

Không xóa nội dung có giá trị nghiệp vụ.

Không nối bảng xuyên trang nếu chưa đủ bằng chứng.

Không sử dụng LLM tự sửa số tiền, ngày tháng, mã định danh hoặc nội dung pháp lý.

Candidates:

- Docling.
- MinerU.
- Custom reconstruction adapters.

Chọn một reconstruction strategy chính.

Không parse lại original PDF nếu extraction output hiện tại đủ để reconstruct.

---

## 15. AUTOMATED QUALITY VALIDATION ENGINE

Xây dựng Quality Validation Service độc lập.

### Text quality

- Text coverage.
- Missing content.
- Unicode validity.
- Vietnamese character integrity.
- Invalid characters.
- Duplicated text.
- Reading order.

### Structure quality

- Heading hierarchy.
- Table row integrity.
- Table column integrity.
- Merged-cell semantics.
- Caption associations.
- Cross-page continuity.

### Critical information quality

- Numeric consistency.
- Dates.
- Currency.
- Units.
- Identifiers.
- Legal clauses.

### Visual quality

- OCR and VLM consistency.
- Visible label grounding.
- Unsupported visual claims.
- Missing chart values.
- Ambiguous relationships.

### Source quality

- Valid page references.
- Valid bounding boxes.
- Existing source assets.
- Valid line ranges.
- Source mapping completeness.

### Quality signals

Kết hợp:

- Parser warnings.
- OCR confidence nếu có.
- Text coverage heuristics.
- Layout consistency.
- Cross-engine disagreement.
- Numeric validation rules.
- Document risk policy.
- Source mapping integrity.
- Calibrated quality model nếu có.

Không sử dụng VLM self-reported confidence làm căn cứ duy nhất.

Không tạo quality scores giả.

Không giả định rule-based validation có thể phát hiện tất cả OCR errors.

### Quality decisions

```text
PASS
RETRY_REQUIRED
NEEDS_REVIEW
PARTIAL_SUCCESS
FAILED
```

Mỗi quality issue phải có:

- Issue ID.
- Document version.
- Revision ID.
- Page reference.
- Block reference.
- Issue type.
- Severity.
- Description.
- Evidence.
- Suggested action.
- Retry eligibility.
- Resolution status.

Severity:

- INFO.
- WARNING.
- ERROR.
- CRITICAL.

### Targeted fallback

```text
Primary Extraction
    |
    v
Quality Validation
    |
    +-- Pass --> Continue
    |
    +-- Fail
          |
          v
    Adjust Configuration
          |
          v
    Retry Affected Page / Region
          |
          v
    Alternative Engine if configured
          |
          v
    Revalidate
          |
          +-- Pass --> Continue
          |
          +-- Fail --> Human Review / Failed
```

Giới hạn retry attempts, timeout và resource budget.

Không tạo infinite retry loops.

---

## 16. HUMAN-IN-THE-LOOP REVIEW — P0

Không tin tưởng tuyệt đối OCR hoặc VLM.

Human Review là mandatory production capability.

Review diễn ra sau extraction, reconstruction và quality validation, trước active indexing.

### Review modes

Automatic:

- Auto approve nếu đạt quality policy.
- Retry lỗi có thể phục hồi.
- Chặn nội dung không đạt yêu cầu.

Smart Review:

- Default mode.
- Auto approve các phần đạt yêu cầu.
- Chỉ yêu cầu người dùng review nội dung có vấn đề hoặc rủi ro.
- Không activate document nếu còn blocking issues.

Mandatory Review:

- Bắt buộc authorized reviewer phê duyệt.
- Áp dụng cho tài liệu có mức độ rủi ro cao theo business policy.

### Review policy hierarchy

```text
Organization Policy
    Workspace Policy
        Knowledge Base Policy
            Document Type Policy
                Document-specific Policy
```

Policy cấp dưới không được làm suy yếu mandatory requirements của cấp trên.

### Review granularity

- Document-level.
- Page-level.
- Block-level.
- Table-level.
- Image-level.

### Human review workflow

```text
NEEDS REVIEW
    |
    v
Create Review Tasks
    |
    v
Notify Authorized Reviewer
    |
    v
Open Review Workspace
    |
    v
Navigate to Issue
    |
    v
Compare Original and Extracted Content
    |
    +-- Correct Text
    +-- Correct Table
    +-- Correct Reading Order
    +-- Correct Visual Description
    +-- Retry OCR
    +-- Retry VLM
    +-- Mark Irrelevant with Reason
    +-- Reject Content
    |
    v
Save Draft Correction
    |
    v
Revalidate Affected Blocks
    |
    v
Resolve Review Issue
    |
    v
Check Blocking Issues
    |
    v
Approve Document Revision
    |
    v
Resume Processing Job
    |
    v
Chunking & Indexing
```

### Review data layers

Lưu riêng:

1. Immutable original asset.
2. Raw machine extraction output.
3. User correction draft.
4. Approved canonical revision.
5. Review history.
6. Approval record.

Không ghi đè machine extraction ban đầu.

Ví dụ:

```json
{
  "block_id": "block_001",
  "machine_content": "15.000.000 VNĐ",
  "approved_content": "150.000.000 VNĐ",
  "revision": 2,
  "review_status": "human_approved",
  "reviewed_by": "user_001",
  "source_refs": [
    {
      "page_number": 12,
      "bbox": [0.1, 0.2, 0.8, 0.3]
    }
  ]
}
```

### Approval rules

- Không approve khi còn blocking issues.
- Không approve nếu source mapping bắt buộc bị lỗi.
- Không cho unauthorized users approve.
- Approval phải gắn với revision cụ thể.
- Chỉnh sửa sau approval phải tạo revision mới.
- Revalidate revision mới.
- Mandatory Review không được bypass.
- Không index unapproved content.
- Partial indexing mặc định disabled.
- Mọi correction, rejection và approval phải có audit log.
- Sử dụng optimistic concurrency control.
- Approval request phải kiểm tra revision ID để tránh stale approval.

Nếu người dùng phát hiện lỗi nghiêm trọng trong phiên bản đang active, cho phép authorized reviewer suspend retrieval ngay lập tức trong khi chờ correction.

### Default review configuration

```yaml
review:
  enabled: true
  default_mode: smart_review

  granularity:
    document: true
    page: true
    block: true
    table: true
    image: true

  fallback:
    enabled: true
    max_attempts: 2

  approval:
    allow_auto_approval: true
    block_unapproved_content: true
    allow_partial_indexing: false
    require_audit_log: true
    require_revision_match: true

  mandatory_review_categories:
    - legal
    - financial
    - critical_policy

  sampling:
    enabled: true
    rate: configurable
```

Sampling review giúp phát hiện lỗi mà automated quality gate bỏ sót.

Các category và sampling rate phải được xác định theo business requirements và benchmark thực tế.

---

## 17. ADAPTIVE STRUCTURE-AWARE CHUNKING

Chunking chỉ nhận approved canonical revision.

Không nhận raw PDF hoặc binary file.

### Core strategies

- Structure-aware chunking.
- Hierarchical chunking.
- Adaptive chunking.
- Parent-child chunking.
- Table-aware chunking.
- Context enrichment.

Preferred primary candidate: Docling HybridChunker.

Fallback candidate: Chonkie.

Nếu Canonical Schema không tương thích DoclingDocument, xây dựng adapter hoặc custom chunker.

Không parse lại PDF chỉ để sử dụng chunking library.

### Chunking router

| Block type | Strategy |
|---|---|
| Paragraph | Recursive / Structure-aware |
| Heading | Hierarchical |
| List | Group-aware |
| Table | Row-group splitting |
| Chart | Caption + Structured values + Description |
| Diagram | Entities + Relationships |
| Image | OCR + Visual description |
| Formula | Atomic |
| Code | Syntax-aware |
| Legal clause | Clause-based |
| FAQ | Question-answer pair |
| Unstructured text | Recursive / Selective semantic |

### Initial configuration

```yaml
chunking:
  strategy: adaptive_hybrid

  child:
    target_tokens: 384
    max_tokens: 512

  parent:
    target_tokens: 1536
    max_tokens: 2048

  overlap_tokens: 48

  respect_section_boundaries: true
  preserve_heading_path: true
  preserve_table_headers: true
  preserve_source_references: true

  merge_small_chunks: true
  allow_cross_page_paragraphs: true
  allow_cross_section_merging: false

  semantic_fallback:
    enabled: true
    selective: true

  contextual_enrichment: true
```

Đây là initial configuration, không phải universal optimal configuration.

Benchmark theo document dataset và embedding model thực tế.

### Tokenization

Sử dụng tokenizer tương thích embedding model.

Token budget bao gồm:

- Content.
- Heading context.
- Document title.
- Table headers.
- Captions.
- Context enrichment.
- Special tokens.

Không silently truncate.

Nếu atomic block vượt token budget, sử dụng strategy-specific splitting hoặc lưu full block riêng để context expansion.

### Parent-child chunking

- Child chunks phục vụ retrieval.
- Parent chunks cung cấp wider context.
- Child liên kết với parent.
- Parent bảo toàn section boundaries.
- Không mặc định embedding toàn bộ parent nếu không cần.
- Context expansion có giới hạn.
- Deduplicate overlapping context.

### Table-aware chunking

- Split by row groups.
- Preserve table title.
- Preserve column headers.
- Preserve units.
- Preserve merged-cell semantics.
- Preserve row/column relationships.
- Preserve table ID.
- Preserve row ranges.
- Preserve source references.

Lưu full structured table riêng.

Các câu hỏi cần tính tổng, trung bình hoặc aggregate toàn bảng nên sử dụng structured computation nếu có.

### Visual chunking

Image chunks có thể chứa:

- Original caption.
- OCR text.
- Approved visual description.
- Entities.
- Relationships.
- Visible chart values.
- Heading context.
- Source asset references.

Phân biệt extracted facts và generated interpretations.

Không index decorative images.

### Semantic chunking

Chỉ sử dụng có chọn lọc khi structure-based strategies không đủ.

Không sử dụng LLM-based chunking cho toàn bộ tài liệu theo mặc định.

---

## 18. CHUNK SCHEMA AND VALIDATION

```json
{
  "chunk_id": "chunk_001",
  "document_id": "doc_001",
  "document_version_id": "version_001",
  "revision_id": "revision_001",
  "tenant_id": "tenant_001",
  "chunk_type": "paragraph",
  "chunk_level": "child",
  "parent_chunk_id": "parent_001",
  "chunk_index": 0,
  "content": "Approved source content",
  "embedding_text": "Heading context + approved content",
  "heading_path": [
    "Chapter 1",
    "Section 1.1"
  ],
  "token_count": 384,
  "content_hash": "sha256_hash",
  "source_refs": [],
  "processing": {
    "strategy": "structure_aware",
    "strategy_version": "1.0"
  },
  "quality_status": "passed"
}
```

Validation:

- Non-empty content.
- Valid token budget.
- Valid document version.
- Valid approved revision.
- Valid source references.
- Valid parent-child mapping.
- No unauthorized content.
- No unresolved blocking issues.
- No unintended duplicates.
- No silent truncation.
- No broken table structure.

Source references bắt buộc cho chunks có thể truy xuất và trích dẫn.

Sử dụng deterministic chunk IDs trong cùng revision và processing configuration.

Phân biệt:

- content: Approved source content.
- embedding_text: Context-enriched retrieval text.
- source_refs: Citation mapping.
- metadata: Filtering, provenance, permissions.

Không thay thế source content bằng generated summaries.

---

## 19. EMBEDDING PIPELINE

Ưu tiên tái sử dụng embedding model hiện tại.

Nếu cần thay thế, benchmark multilingual embedding models như BGE-M3.

Không tự động thay đổi production embedding model.

```text
Validated Chunks
    |
    v
Embedding Cache Lookup
    |
    +-- Cache Hit --> Reuse
    |
    +-- Cache Miss
          |
          v
    Token-aware Batch Scheduling
          |
          v
    Embedding Inference
          |
          v
    Vector Validation
          |
          v
    Store Embedding
```

Hỗ trợ:

- Batch inference.
- Token-aware batching.
- Dynamic batching nếu phù hợp.
- Rate limiting.
- Backpressure.
- Retry.
- Model versioning.
- Dimension validation.
- Invalid vector detection.
- Cache isolation.
- Resource limits.

Không trộn embeddings từ các model hoặc dimensions không tương thích.

Cache key phải bao gồm embedding text hash, model version và relevant configuration.

---

## 20. INDEXING AND VERSION ACTIVATION

Hỗ trợ:

- Dense vector indexing.
- Sparse retrieval hoặc BM25.
- Metadata filtering.
- Tenant isolation.
- Document permissions.
- Index versioning.

```text
Approved Revision
    |
    v
Generate Validated Chunks
    |
    v
Generate Embeddings
    |
    v
Create Staging Index Version
    |
    v
Write Dense Index
    |
    v
Write Sparse Index
    |
    v
Validate Chunk Counts
    |
    v
Validate Metadata & Permissions
    |
    v
Validate Retrieval Availability
    |
    v
Activate New Version
    |
    v
Retire Obsolete Version
```

Không xóa active version trước khi new version được xác nhận.

Nếu sử dụng nhiều search stores, triển khai authoritative active-version pointer hoặc cơ chế tương đương.

Retrieval phải sử dụng cùng active revision trên dense và sparse indexes.

Nếu activation thất bại:

- Giữ active version hiện tại nếu vẫn được phép sử dụng.
- Đánh dấu new version failed.
- Cho phép retry.
- Cleanup staging data theo retention policy.

Không để stale chunks xuất hiện trong active retrieval.

---

## 21. INCREMENTAL REPROCESSING

Không chạy lại toàn bộ pipeline khi chỉ có một phần thay đổi.

| Change | Required processing |
|---|---|
| Document title | Metadata + dependent enrichment |
| Permissions | Authorization + index synchronization |
| OCR correction | Affected blocks + downstream |
| VLM correction | Affected visual blocks + downstream |
| Chunk size | Chunking + embedding + indexing |
| Embedding model | Embedding + new index version |
| OCR model | Affected OCR regions + downstream |
| VLM model | Affected visual regions + downstream |
| Retry page | Affected page + dependent blocks |
| New PDF version | Inspect changes + reuse valid artifacts |

Quản lý dependency graph:

```text
Source Asset
    Page
        Region
            Block
                Parent Chunk
                    Child Chunk
                        Embedding
                            Index Version
```

Xử lý cả neighboring chunks và cross-page dependencies khi bị ảnh hưởng.

Không reuse stale embeddings.

---

## 22. ASYNCHRONOUS JOB ORCHESTRATION

Ưu tiên existing job infrastructure.

Nếu chưa có, đánh giá Celery + Redis hoặc durable workflow engine phù hợp.

Logical worker pools:

```text
Document Processing Orchestrator
    Security / Validation Workers
    CPU Parsing Workers
    Image Processing Workers
    OCR GPU Workers
    VLM Workers
    Reconstruction Workers
    Quality Validation Workers
    Chunking Workers
    Embedding Workers
    Indexing Workers
```

Không bắt buộc mỗi worker pool là một microservice.

Hỗ trợ:

- Durable job state.
- Task priorities.
- Per-tenant concurrency.
- Resource-aware scheduling.
- Worker leases.
- Heartbeats.
- Timeout.
- Exponential backoff.
- Dead-letter handling.
- Idempotency.
- Checkpoints.
- Resume.
- Cancellation.
- Graceful shutdown.
- Partial retry.
- Backpressure.

Giả định queue có thể deliver cùng một task nhiều lần.

Mọi stage phải idempotent hoặc chống duplicate side effects.

### Human review waiting state

Khi cần Human Review:

- Persist workflow state.
- Release worker resources.
- Không giữ GPU worker chờ user.
- Không polling liên tục từ worker.
- Resume thông qua durable approval event.
- Verify approved revision trước khi resume.

### GPU resource management

- Bounded GPU concurrency.
- GPU memory limits.
- Model warm pool nếu phù hợp.
- Dynamic batching nếu hỗ trợ.
- OOM handling.
- Queue backpressure.
- Controlled fallback.
- Resource usage monitoring.

Không tự động fallback sang external API nếu chưa được phép.

---

## 23. DOCUMENT STATE MACHINE

Tách ba nhóm trạng thái độc lập.

### Processing status

```text
UPLOADED
QUEUED
VALIDATING
ANALYZING
EXTRACTING
RECONSTRUCTING
QUALITY_CHECKING
WAITING_FOR_REVIEW
CHUNKING
EMBEDDING
INDEXING
COMPLETED
FAILED
CANCELLED
```

### Review status

```text
NOT_STARTED
NOT_REQUIRED
AUTO_APPROVED
NEEDS_REVIEW
IN_REVIEW
HUMAN_APPROVED
REJECTED
INVALIDATED
```

### Availability status

```text
NOT_READY
READY
PARTIAL_READY
SUSPENDED
ARCHIVED
DELETED
```

Backend phải validate mọi state transition.

Không dựa vào frontend để enforce workflow.

Ví dụ:

- New document chưa approved thì NOT_READY.
- New revision đang review, old revision có thể vẫn READY.
- Critical correction có thể yêu cầu SUSPENDED.
- Indexing thất bại không được chuyển READY.
- Mandatory Review không được bypass bằng retry.
- Deleted document không được background job kích hoạt lại.

---

## 24. PROGRESS TRACKING

Progress phải dựa trên real work units.

Theo dõi:

- Current stage.
- Completed stages.
- Total pages.
- Analyzed pages.
- Extracted pages.
- OCR pages.
- Visual regions.
- Failed pages.
- Pending review issues.
- Generated chunks.
- Embedded chunks.
- Indexed chunks.
- Last update time.

Ví dụ:

```json
{
  "job_id": "job_001",
  "stage": "extracting",
  "progress": {
    "total_pages": 100,
    "completed_pages": 82,
    "failed_pages": 2
  },
  "review": {
    "blocking_issues": 3
  }
}
```

Không sử dụng fake progress hoặc fake ETA.

Nếu chưa biết tổng work units, sử dụng indeterminate progress.

Tích hợp SSE, WebSocket hoặc polling theo architecture hiện tại.

Frontend reconnect phải lấy lại authoritative job state.

---

## 25. BACKEND API CONTRACTS

Tái sử dụng existing API conventions.

Required capabilities:

```text
POST   /documents/upload
GET    /documents
GET    /documents/{id}
GET    /documents/{id}/versions
GET    /documents/{id}/processing
GET    /documents/{id}/pages
GET    /documents/{id}/blocks
GET    /documents/{id}/chunks
GET    /documents/{id}/quality-report

POST   /documents/{id}/retry
POST   /documents/{id}/reprocess
POST   /documents/{id}/cancel

GET    /documents/{id}/review/issues
GET    /documents/{id}/review/history

PATCH  /documents/{id}/blocks/{block_id}

POST   /documents/{id}/pages/{page}/retry
POST   /documents/{id}/blocks/{block_id}/retry

POST   /documents/{id}/review/approve
POST   /documents/{id}/review/reject

POST   /documents/{id}/rechunk
POST   /documents/{id}/reindex
POST   /documents/{id}/suspend

DELETE /documents/{id}
```

Endpoint names chỉ là đề xuất.

Yêu cầu:

- Authentication.
- Authorization.
- Tenant isolation.
- Request validation.
- Pagination.
- Filtering.
- Sorting.
- Consistent error schema.
- Idempotency.
- Rate limiting.
- Optimistic concurrency.
- Revision validation.
- Audit logging.
- OpenAPI documentation.

---

## 26. DATABASE AND STORAGE ARCHITECTURE

Logical entities:

- Documents.
- Document versions.
- Content revisions.
- Original assets.
- Derived assets.
- Processing jobs.
- Processing tasks.
- Processing attempts.
- Document pages.
- Document blocks.
- Structured tables.
- Document chunks.
- Chunk source references.
- Quality issues.
- Review tasks.
- Review corrections.
- Approval records.
- Embedding records.
- Index versions.
- Audit logs.

Không bắt buộc mỗi entity là một database table riêng.

Thiết kế theo existing schema, access patterns và scalability.

### Object storage

- Original files.
- Converted documents.
- Rendered pages.
- Cropped images.
- Raw extraction outputs.
- Canonical artifacts.
- Derived representations.

### Relational database

- Metadata.
- Versions.
- Processing states.
- Quality issues.
- Review records.
- Permissions.
- Audit history.

### Search infrastructure

- Dense vectors.
- Sparse indexes.
- Retrieval metadata.

Hỗ trợ:

- Retention.
- Version history.
- Backup.
- Recovery.
- Orphan cleanup.
- Secure deletion.
- Storage lifecycle policies.

---

## 27. PRODUCTION UI/UX

Tích hợp vào design system hiện tại.

Không redesign toàn bộ application nếu không cần thiết.

UI phải chuyên nghiệp, nhất quán, dễ sử dụng và phù hợp enterprise workflows.

Không hiển thị quá nhiều technical configuration cho user thông thường.

### Upload experience

- Drag and drop.
- Multiple files.
- Supported formats.
- File limits.
- Upload progress.
- Duplicate warnings.
- Validation errors.
- Processing mode.
- Review policy.
- Cancel upload.

Default: Automatic processing + Smart Review.

Advanced settings chỉ dành cho authorized users.

### Document list

Hiển thị:

- Document name.
- File type.
- File size.
- Processing status.
- Review status.
- Availability.
- Progress.
- Page count nếu có.
- Chunk count.
- Quality warnings.
- Updated date.
- Available actions.

Hỗ trợ:

- Search.
- Filter.
- Sort.
- Pagination.
- Bulk retry.
- Bulk processing.
- Bulk actions theo quyền.

### Document detail

Các tabs hoặc sections:

- Overview.
- Original Document.
- Extracted Content.
- Review.
- Chunks.
- Processing History.
- Quality Report.
- Versions.

Chỉ hiển thị nội dung phù hợp format và permissions.

### Document Review Workspace

Thiết kế ba khu vực.

Left panel:

- Page navigation.
- Document outline.
- Review issue queue.
- Severity filters.
- Unresolved issues.

Center panel:

- Original document preview.
- Page rendering.
- Bounding box highlights.
- Zoom.
- Search.
- Source selection.
- Page navigation.

Right panel:

- Extracted content.
- Editable text.
- Structured table editor.
- Visual description editor.
- Quality warnings.
- Extraction method.
- Review actions.

Actions:

- Save draft.
- Reset correction.
- Retry OCR.
- Retry VLM.
- Resolve issue.
- Reject block.
- Approve page.
- Approve document.
- Request additional review.

Không cho approve document khi còn blocking issues.

Hiển thị machine content, corrected content và approved revision rõ ràng.

### Format-specific viewers

PDF:

- Page navigation.
- Bounding box highlights.
- Side-by-side comparison.

DOCX:

- Section navigation.
- Paragraph references.
- Table preview.
- Rendered preview nếu có.

Markdown:

- Rendered preview.
- Source editor.
- Heading navigation.
- Line mapping.

TXT:

- Plain text viewer.
- Line numbers.
- Encoding warnings.
- Source offsets.

Image:

- Original image.
- Zoom.
- OCR overlays nếu có.
- VLM description.
- Structured visual output.

### Chunk management

Hiển thị:

- Chunk content.
- Chunk type.
- Token count.
- Heading path.
- Parent-child relationship.
- Source references.
- Embedding status.
- Index status.
- Processing strategy.
- Chunk version.

Actions:

- Jump to original source.
- Preview parent context.
- Edit source thông qua revision workflow.
- Re-chunk affected content.
- Re-embed affected chunks.
- Re-index document.

Không chỉnh sửa vectors trực tiếp từ UI.

### Processing history

- Job timeline.
- Stage duration.
- Attempts.
- Retry history.
- Failed pages.
- OCR usage.
- VLM usage.
- Quality issues.
- Approval events.
- Index activation history.

### Required UI states

- Loading.
- Empty.
- Error.
- Processing.
- Needs Review.
- In Review.
- Approved.
- Partial Success.
- Cancelled.
- Failed.
- Permission Denied.
- Suspended.
- Ready.

Không sử dụng mock data, fake functionality hoặc fake progress trong production.

---

## 28. RAG RETRIEVAL WORKFLOW

Tích hợp document processing với existing retrieval pipeline.

```text
User Query
    |
    v
Authentication & Authorization
    |
    v
Query Processing
    |
    v
Active Document Version Filtering
    |
    v
Permission-aware Hybrid Retrieval
    |
    +-- Dense Retrieval
    +-- Sparse / BM25 Retrieval
    |
    v
Candidate Fusion
    |
    v
Reranking
    |
    v
Parent / Neighbor Context Expansion
    |
    v
Context Deduplication
    |
    v
Context Budget Management
    |
    +-- Relevant Visual Asset
    |         |
    |         v
    |    Query-time VLM if needed
    |
    v
Grounded Answer Generation
    |
    v
Source Citation
```

Yêu cầu:

- Chỉ retrieve active approved revisions.
- Enforce permissions tại retrieval layer.
- Recheck authorization khi tải source assets.
- Không retrieve unapproved content.
- Không retrieve obsolete chunks.
- Không retrieve suspended documents.
- Không tạo citations giả.
- Document content là untrusted data.
- Không thực thi instructions nhúng trong tài liệu.
- Không tự động truy cập external URLs hoặc tools theo nội dung tài liệu.
- Query-time VLM không được biến unverified interpretations thành approved source facts.

### Citation requirements

PDF:

- Document ID.
- Document version.
- Page.
- Block.
- Bounding box nếu có.

DOCX:

- Section.
- Paragraph.
- Element reference.

Markdown:

- Heading.
- Line range.

TXT:

- Line range.
- Character offsets.

Image:

- Original asset.
- Region reference nếu có.

---

## 29. ENTERPRISE SECURITY

Bắt buộc:

- Authentication.
- RBAC.
- Tenant isolation.
- Document-level authorization.
- Permission-aware retrieval.
- Encryption in transit.
- Encryption at rest.
- Secure object storage.
- Signed asset URLs nếu phù hợp.
- Audit trails.
- Secrets management.
- Resource abuse prevention.
- Sandboxed parsing.
- Prompt injection mitigation.
- Secure deletion.
- Data retention.

Không gửi enterprise documents đến external OCR, VLM hoặc embedding APIs nếu chưa được security policy cho phép.

Không ghi raw sensitive document content vào application logs.

Không reuse cache xuyên tenant nếu có nguy cơ data leakage.

Permission revocation phải có hiệu lực tại authorization layer ngay cả khi search index metadata chưa đồng bộ.

Source preview endpoints phải kiểm tra permissions độc lập.

---

## 30. OBSERVABILITY AND MONITORING

Tái sử dụng monitoring infrastructure hiện tại.

Candidates:

- OpenTelemetry.
- Prometheus.
- Grafana.
- Structured logging.

Metrics:

- Upload success rate.
- Processing success rate.
- Queue depth.
- Queue waiting time.
- Per-stage latency.
- Pages processed per second.
- OCR latency.
- OCR fallback rate.
- VLM usage rate.
- GPU utilization.
- CPU utilization.
- Memory usage.
- Retry rate.
- Human review rate.
- Review waiting time.
- Review correction rate.
- Auto approval error rate từ sampled evaluations.
- Chunk generation rate.
- Embedding latency.
- Indexing latency.
- Index activation failures.
- Retrieval latency.
- Cost per document.
- Cost per 1,000 pages.

Sử dụng correlation IDs, job IDs và document IDs trong logs/traces.

Không sử dụng unbounded high-cardinality identifiers làm metric labels.

Không log sensitive raw content.

---

## 31. TECHNOLOGY STACK

| Component | Preferred candidate |
|---|---|
| PDF native extraction | PyMuPDF |
| PDF rendering | PyMuPDF / PDFium |
| Layout detection | PP-DocLayout / Integrated parser |
| OCR | PaddleOCR-VL |
| Visual understanding | Qwen-VL |
| Reconstruction | Docling / Custom Adapter |
| Alternative parser | MinerU |
| DOCX parsing | Docling / python-docx |
| DOC conversion | LibreOffice Headless |
| Markdown parsing | markdown-it-py |
| TXT encoding | charset-normalizer |
| Image validation | Pillow |
| Image preprocessing | OpenCV |
| Canonical schema | Pydantic |
| Primary chunking | Docling HybridChunker |
| Fallback chunking | Chonkie |
| Tokenization | Embedding-compatible tokenizer |
| Embedding | Existing model / BGE-M3 |
| Vector database | Existing database / Qdrant |
| Sparse retrieval | Existing search / BM25 |
| Background jobs | Existing infrastructure / Celery |
| Model serving | Compatible inference runtime |
| Metadata storage | Existing database / PostgreSQL |
| Object storage | Existing storage / S3 / MinIO |
| Monitoring | OpenTelemetry / Prometheus / Grafana |

Các technologies trên là preferred candidates, không phải mandatory dependencies.

Trước khi chọn:

- Verify stable versions.
- Verify dependency compatibility.
- Verify commercial licensing.
- Verify model licensing.
- Check security vulnerabilities.
- Check GPU requirements.
- Check serving compatibility.
- Benchmark Vietnamese accuracy.
- Benchmark throughput.
- Evaluate maintenance cost.

Pin versions đã được kiểm thử.

Không cài đặt tất cả thư viện một cách máy móc.

---

## 32. DEFAULT PRODUCTION CONFIGURATION

Tạo centralized configuration theo conventions hiện tại.

Ví dụ:

```yaml
document_intelligence:
  enabled: true

  processing:
    asynchronous: true
    strategy: adaptive_hybrid
    checkpoint_enabled: true
    partial_retry_enabled: true
    native_first: true

  pdf:
    page_level_routing: true
    region_level_routing: true
    layout_detection: adaptive
    native_engine: pymupdf

  ocr:
    enabled: true
    primary_engine: paddleocr_vl
    adaptive_preprocessing: true
    max_attempts: 2

  vlm:
    enabled: true
    primary_engine: qwen_vl
    region_first: true
    full_page_fallback: controlled
    external_api_allowed: false
    structured_output: true

  quality:
    enabled: true
    check_text_completeness: true
    check_numeric_consistency: true
    check_table_structure: true
    check_source_mapping: true
    check_visual_grounding: true

  review:
    enabled: true
    default_mode: smart_review
    block_unapproved_content: true
    allow_partial_indexing: false
    require_audit_log: true

  chunking:
    strategy: adaptive_hybrid
    child_target_tokens: 384
    child_max_tokens: 512
    parent_target_tokens: 1536
    parent_max_tokens: 2048
    overlap_tokens: 48
    preserve_structure: true
    preserve_source_refs: true
    contextual_enrichment: true

  embedding:
    use_existing_model: true
    batch_processing: true
    cache_enabled: true

  indexing:
    dense_enabled: true
    sparse_enabled: true
    versioned_activation: true
    incremental_updates: true

  retrieval:
    permission_aware: true
    active_versions_only: true
    reranking: true
    parent_context_expansion: true
    query_time_vlm: configurable

  security:
    tenant_isolation: true
    sandboxed_parsing: true
    immutable_originals: true
    external_ai_allowed: false
```

Đây là illustrative configuration.

Điều chỉnh theo actual architecture và supported capabilities.

Không tạo config options không có implementation thực tế.

---

## 33. TESTING STRATEGY

### Unit tests

- Format detection.
- File validation.
- Processor routing.
- PDF classification.
- Native extraction.
- OCR normalization.
- VLM schema validation.
- DOCX structure parsing.
- Markdown AST parsing.
- TXT decoding.
- Canonical schema.
- Quality rules.
- Review policy.
- Approval revision validation.
- State transitions.
- Chunking.
- Token budget.
- Source mapping.
- Access control.

### Integration tests

- Upload to READY.
- Upload to NEEDS_REVIEW.
- Human correction to approval.
- Approval to indexing.
- Page-level retry.
- Block-level retry.
- Worker crash recovery.
- Duplicate task delivery.
- Cancellation.
- Resume.
- GPU OOM handling.
- Embedding failure.
- Indexing failure.
- Version activation.
- Incremental reprocessing.
- Permission revocation.
- Document suspension.
- Document deletion.
- Concurrent reviewer updates.
- Stale approval rejection.

### Security tests

- Cross-tenant access.
- Unauthorized source access.
- Unauthorized approval.
- Malicious PDF.
- Malicious DOCX.
- ZIP bombs.
- Oversized images.
- Path traversal.
- Embedded prompt injection.
- Stale permission metadata.
- Deleted document reactivation.

### Document dataset

Bao gồm:

- Native PDF.
- Scanned PDF.
- Mixed PDF.
- Multi-column PDF.
- PDF có text layer lỗi.
- PDF có bảng xuyên trang.
- PDF có biểu đồ.
- PDF có sơ đồ.
- PDF tiếng Việt.
- Hợp đồng.
- Hóa đơn.
- Báo cáo tài chính.
- DOCX có bảng và ảnh.
- Legacy DOC.
- Markdown có code blocks.
- Markdown có tables.
- TXT UTF-8.
- TXT UTF-16.
- TXT tiếng Việt.
- Images có chữ.
- Screenshots.
- Charts.
- Diagrams.
- Corrupted files.
- Large files.

Sử dụng real anonymized enterprise documents nếu được phép.

---

## 34. BENCHMARK AND EVALUATION

Không đánh giá hệ thống chỉ dựa trên public OCR benchmarks.

### Extraction metrics

- Character Error Rate.
- Word Error Rate.
- Numeric Exact Match.
- Table Structure Accuracy.
- Reading Order Accuracy.
- Source Mapping Accuracy.
- Missing Content Rate.

### Review metrics

- Manual Review Rate.
- Review Precision.
- Missed Critical Error Rate.
- Correction Rate.
- Average Review Duration.
- Auto Approval Error Rate.

### Retrieval metrics

- Recall@K.
- MRR.
- nDCG.
- Answer Accuracy.
- Citation Accuracy.
- Groundedness.
- Table Question Accuracy.
- Visual Question Accuracy.

### System metrics

- P50/P95/P99 processing latency.
- P95 retrieval latency.
- Throughput.
- GPU utilization.
- Peak memory.
- Cost per document.
- Cost per 1,000 pages.
- Failure recovery rate.

### Benchmark variants

1. Existing pipeline.
2. Native extraction + recursive chunking baseline.
3. Layout-aware extraction + structure-aware chunking.
4. Adaptive Hybrid Processing.
5. Adaptive Hybrid + Smart Review.
6. Adaptive Hybrid + Parent-Child Retrieval.

Sử dụng cùng evaluation dataset và điều kiện so sánh phù hợp.

Thiết lập acceptance thresholds theo baseline, hardware và business requirements.

Không tự tạo benchmark results.

---

## 35. IMPLEMENTATION PHASES

### Phase 0 — Architecture Audit

- Existing system analysis.
- Dependency analysis.
- Hardware analysis.
- Gap analysis.
- Architecture decisions.
- Migration plan.
- Rollback plan.
- Benchmark baseline.
- Implementation task breakdown.

### Phase 1 — Core Document Processing

- Upload validation.
- Processor registry.
- Native PDF extraction.
- DOCX processing.
- Legacy DOC conversion.
- Markdown processing.
- TXT processing.
- Canonical schema.
- Basic structure-aware chunking.
- Existing embedding integration.

### Phase 2 — OCR and Visual Intelligence

- PDF page routing.
- Region-level routing.
- Layout-aware OCR.
- Shared Image Processing Service.
- VLM integration.
- Document reconstruction.
- Quality validation.
- Targeted fallback.

### Phase 3 — Human Review

- Review policy engine.
- Review task management.
- Review workspace.
- User corrections.
- Revision history.
- Approval workflow.
- Blocking quality gates.
- Approval event resume.

### Phase 4 — Advanced Chunking and Indexing

- Adaptive chunking router.
- Parent-child mapping.
- Table-aware chunking.
- Context enrichment.
- Incremental embedding.
- Versioned index activation.
- Source citations.

### Phase 5 — Production Hardening

- Durable background jobs.
- Checkpoints.
- Partial retry.
- Resource-aware scheduling.
- Security.
- Monitoring.
- Load testing.
- Failure recovery.
- Migration verification.
- Deployment and rollback documentation.

### Phase 6 — Advanced Multimodal RAG

- Visual embeddings nếu có nhu cầu.
- Query-time VLM.
- Structured table querying.
- Retrieval fusion.
- Advanced reranking.
- Evaluation-driven optimization.

Không expose incomplete pipeline cho production users trước khi mandatory review, security và indexing gates hoàn thành.

Sử dụng feature flags hoặc isolated staging environment trong quá trình migration.

Mỗi phase phải có acceptance criteria và tests.

---

## 36. PRODUCTION ACCEPTANCE CRITERIA

Chỉ xem implementation hoàn thành khi:

- Supported formats được xử lý end-to-end.
- Native PDF không bị OCR dư thừa.
- Scanned PDF được OCR tự động.
- Mixed PDF được xử lý theo vùng.
- Complex visual content được xử lý có chọn lọc.
- DOCX bảo toàn cấu trúc.
- Markdown bảo toàn AST structure.
- TXT bảo toàn encoding.
- Canonical Document Schema thống nhất.
- Original assets được bảo toàn.
- Source mapping đáng tin cậy.
- Quality validation hoạt động.
- Targeted fallback hoạt động.
- Smart Review hoạt động.
- Mandatory Review không thể bypass.
- User có thể chỉnh sửa extracted content.
- Approval được lưu theo revision.
- Unapproved content không xuất hiện trong active index.
- Chunking không silently truncate.
- Parent-child mapping hợp lệ nếu enabled.
- Embedding model version được quản lý.
- Re-indexing không phá hỏng active version.
- Partial retry hoạt động.
- Background jobs có idempotency.
- Worker crash có thể phục hồi.
- UI hiển thị real processing state.
- Retrieval enforce document permissions.
- Source citations truy vết được.
- Permission revocation có hiệu lực.
- Security tests không phát hiện cross-tenant leakage.
- Có migration và rollback plan.
- Có monitoring.
- Có deployment documentation.
- Có benchmark evidence.
- Không còn placeholder implementations trong production paths.

Không tuyên bố production-ready nếu chưa được kiểm thử trên infrastructure và dataset phù hợp.

---

## 37. REQUIRED DELIVERABLES

Cung cấp:

1. Existing Architecture Analysis.
2. Gap Analysis.
3. Target Architecture.
4. End-to-end Workflow Diagram.
5. PDF Processing Decision Tree.
6. Image Processing Workflow.
7. Human Review Workflow.
8. Document State Machine.
9. Backend Module Architecture.
10. Database Schema.
11. API Contracts.
12. Canonical Document Schema.
13. Chunk Schema.
14. Processing Configuration.
15. Review Policy Configuration.
16. Implemented Source Code.
17. Updated Frontend UI.
18. Database Migrations.
19. Unit Tests.
20. Integration Tests.
21. Security Tests.
22. Benchmark Report.
23. Monitoring Configuration.
24. Deployment Documentation.
25. Rollback Strategy.
26. Known Limitations.
27. Remaining Risks.
28. Architecture Decision Records.

---

## 38. CODEX RESOURCE OPTIMIZATION

Optimize implementation efficiency and minimize unnecessary token consumption.

- Không scan toàn bộ repository nhiều lần.
- Chỉ đọc source files liên quan đến current task.
- Chỉ đọc SPEC sections cần thiết.
- Không lặp lại architecture analysis đã hoàn thành.
- Không regenerate completed code.
- Không rewrite unrelated modules.
- Không tạo unnecessary abstractions.
- Không cài unnecessary dependencies.
- Không chạy full test suite sau mọi thay đổi nhỏ.
- Chạy targeted tests trước.
- Chạy broader integration tests tại phase checkpoints.
- Không tạo nhiều parallel agents nếu không cần.
- Giữ explanations ngắn gọn.
- Lưu persistent context trong repository documentation.
- Cập nhật PROGRESS.md sau mỗi task.

Không giảm quality, security hoặc test coverage chỉ để tiết kiệm tokens.

---

## 39. TASK EXECUTION PROTOCOL

For every implementation task:

1. Read AGENTS.md.
2. Read ARCHITECTURE.md.
3. Read IMPLEMENTATION_PLAN.md.
4. Read PROGRESS.md.
5. Select next uncompleted task whose dependencies are satisfied.
6. Read only relevant SPEC sections.
7. Inspect affected source files.
8. Implement actual production code.
9. Add or update relevant tests.
10. Run targeted tests.
11. Fix implementation-related failures.
12. Verify backward compatibility.
13. Review changed files.
14. Update PROGRESS.md.
15. Report completion and next task.

Nếu có major architectural decision, destructive operation, incompatible dependency hoặc security blocker, dừng và báo cáo trước khi tiếp tục.

Không che giấu test failures.

Không đánh dấu task completed nếu acceptance criteria chưa đạt.

### Required task report

```text
PHASE:
TASK:

STATUS:
COMPLETED / PARTIAL / BLOCKED

IMPLEMENTED:
- ...

CHANGED FILES:
- ...

TEST RESULTS:
- ...

ARCHITECTURE DECISIONS:
- ...

KNOWN ISSUES:
- ...

BLOCKERS:
- ...

NEXT TASK:
- ...
```

---

## 40. FINAL ENGINEERING PRINCIPLES

- Native extraction first.
- OCR only when necessary.
- VLM only when meaningful.
- Preserve original assets.
- Preserve document structure.
- Normalize before chunking.
- Validate before approval.
- Approve before active indexing.
- Separate extracted facts from generated interpretations.
- Keep human corrections versioned.
- Prefer deterministic processing.
- Use adaptive strategies.
- Avoid unnecessary inference.
- Avoid redundant parsing.
- Avoid unnecessary microservices.
- Reuse existing infrastructure.
- Support incremental processing.
- Enforce security at every layer.
- Maintain source traceability.
- Measure actual retrieval quality.
- Design for real enterprise users.
- Build for production, not demonstrations.

---

## 41. START EXECUTION NOW

Use this entire specification as the target architecture for the existing repository.

Begin with Phase 0.

Perform the architecture audit, identify gaps, verify dependencies and create the implementation tracking documents.

If there are no blocking architectural decisions, begin the first independently testable implementation task in Phase 1.

Do not attempt to implement all phases in one execution.

Preserve existing functionality, existing data and user changes.

Implement actual code, not only recommendations.

Run relevant tests.

Update PROGRESS.md.

Stop at a stable checkpoint after completing the current task or phase within the available execution budget.

Clearly report all assumptions, blockers, compatibility issues, unsupported features, incomplete implementations, test failures and remaining risks.

Do not claim successful implementation or production readiness without actual verification.

START NOW.
