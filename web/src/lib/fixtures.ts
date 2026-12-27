export type DocStatus = "ready" | "processing" | "failed" | "waiting_for_review";

export interface DocVersion {
  revision: number;
  validFrom: string;
  validTo?: string;
  reason: string;
  state: DocStatus;
  reviewAvailable?: boolean;
  availability?: string;
  job?: string;
  original?: File;
  publicApproved?: boolean;
  displayTitle?: string;
  chunks?: number;
  newVectors?: number;
  reusedVectors?: number;
  filename: string;
  previewQuote: string;
}

export interface DomainItem {
  id: string;
  kbId: string;
  name: string;
}

export interface DocRecord {
  id: string;
  kbId: string;
  title: string;
  format: "PDF" | "DOCX" | "MD" | "TXT" | "PNG" | "JPG" | "JPEG" | "TIF" | "TIFF" | "WEBP";
  kind: string;
  domainId: string;
  groups: string[];
  activeRevision: number | null;
  versions: DocVersion[];
}

export const INITIAL_KBS = [
  { id: "k02", name: "Kinh doanh & CSKH" },
  { id: "k03", name: "Kỹ thuật & Sản xuất" },
  { id: "k01", name: "Toàn công ty" },
  { id: "k04", name: "Ban điều hành" },
];

export const INITIAL_DOMAINS: DomainItem[] = [
  { id: "general", kbId: "k01", name: "Nội quy & Biểu mẫu" },
  { id: "strategy", kbId: "k04", name: "Chiến lược" },
  { id: "returns", kbId: "k02", name: "Đổi trả" },
  { id: "warranty", kbId: "k02", name: "Bảo hành" },
  { id: "shipping", kbId: "k02", name: "Giao hàng" },
  { id: "embroidery", kbId: "k03", name: "Tiêu chuẩn thêu" },
  { id: "workshop", kbId: "k03", name: "Quy trình xưởng" },
];

export const INITIAL_DOCS: DocRecord[] = [
  ...(["k01", "k04"] as const).map(
    (kbId): DocRecord => ({
      id: "demo_" + kbId,
      kbId,
      title: kbId === "k01" ? "Hướng dẫn nghỉ phép" : "Kế hoạch điều hành mẫu",
      format: "TXT",
      kind: "guide",
      domainId: kbId === "k01" ? "general" : "strategy",
      groups: [kbId === "k01" ? "staff" : "executive"],
      activeRevision: 1,
      versions: [
        {
          revision: 1,
          validFrom: "2026-01-01",
          reason: "Dữ liệu minh họa",
          state: "ready",
          publicApproved: false,
          filename: "huong-dan.txt",
          previewQuote:
            kbId === "k01"
              ? "Nhân viên gửi đề nghị nghỉ phép cho người quản lý trực tiếp."
              : "Kế hoạch điều hành mẫu chỉ dành cho người được cấp quyền.",
        },
      ],
    }),
  ),
  {
    id: "doc_42",
    kbId: "k02",
    title: "Chính sách đổi áo",
    format: "PDF",
    kind: "Chính sách",
    domainId: "returns",
    groups: ["CSKH", "Bán hàng"],
    activeRevision: 2,
    versions: [
      {
        revision: 3,
        validFrom: "2027-01-01",
        reason: "Tăng thời hạn gửi ảnh áo thêu lỗi từ 48 giờ lên 72 giờ",
        state: "ready",
        publicApproved: false,
        chunks: 100,
        newVectors: 3,
        reusedVectors: 97,
        filename: "Chinh-sach-doi-ao-v3.pdf",
        previewQuote: "Khi xưởng thêu sai mẫu, khách gửi ảnh trong 72 giờ kể từ lúc nhận hàng.",
      },
      {
        revision: 2,
        validFrom: "2026-12-01",
        validTo: "2027-01-01",
        reason: "Áp dụng chính sách đổi hàng mùa cuối năm",
        state: "ready",
        publicApproved: true,
        chunks: 98,
        newVectors: 98,
        reusedVectors: 0,
        filename: "Chinh-sach-doi-ao-v2.pdf",
        previewQuote: "Khi xưởng thêu sai mẫu, khách gửi ảnh trong 48 giờ kể từ lúc nhận hàng.",
      },
    ],
  },
  {
    id: "doc_43",
    kbId: "k02",
    title: "Hướng dẫn ngoại lệ",
    format: "DOCX",
    kind: "Quy trình",
    domainId: "returns",
    groups: ["CSKH"],
    activeRevision: 1,
    versions: [
      {
        revision: 1,
        validFrom: "2026-11-15",
        reason: "Bản quy trình duyệt ngoại lệ nội bộ đầu tiên",
        state: "ready",
        publicApproved: false,
        chunks: 34,
        newVectors: 34,
        reusedVectors: 0,
        filename: "Huong-dan-ngoai-le-v1.docx",
        previewQuote: "Trưởng ca nhóm Hỗ trợ xác nhận và duyệt các yêu cầu đổi hàng ngoại lệ.",
      },
    ],
  },
  {
    id: "doc_44",
    kbId: "k02",
    title: "Hỏi đáp đổi hàng",
    format: "MD",
    kind: "Hỏi đáp",
    domainId: "returns",
    groups: ["CSKH", "Bán hàng"],
    activeRevision: 4,
    versions: [
      {
        revision: 4,
        validFrom: "2026-12-10",
        reason: "Bổ sung câu hỏi về phí vận chuyển chiều đổi",
        state: "ready",
        publicApproved: true,
        chunks: 42,
        newVectors: 6,
        reusedVectors: 36,
        filename: "FAQ-doi-hang-v4.md",
        previewQuote: "May An miễn phí vận chuyển hai chiều khi lỗi thuộc về xưởng thêu.",
      },
    ],
  },
  {
    id: "doc_45",
    kbId: "k02",
    title: "Chính sách bảo hành",
    format: "PDF",
    kind: "Chính sách",
    domainId: "warranty",
    groups: ["CSKH", "Bán hàng"],
    activeRevision: 1,
    versions: [
      {
        revision: 2,
        validFrom: "2026-12-25",
        reason: "Cập nhật điều khoản bảo hành chỉ thêu",
        state: "processing",
        publicApproved: false,
        chunks: 60,
        newVectors: 12,
        reusedVectors: 48,
        filename: "Chinh-sach-bao-hanh-v2.pdf",
        previewQuote: "Bảo hành đường thêu trong 90 ngày kể từ ngày giao hàng.",
      },
      {
        revision: 1,
        validFrom: "2026-06-01",
        reason: "Phát hành lần đầu",
        state: "ready",
        publicApproved: true,
        chunks: 55,
        newVectors: 55,
        reusedVectors: 0,
        filename: "Chinh-sach-bao-hanh-v1.pdf",
        previewQuote: "Bảo hành đường chỉ và hình thêu trong 60 ngày.",
      },
    ],
  },
  {
    id: "doc_46",
    kbId: "k02",
    title: "Quy định giao hàng",
    format: "PDF",
    kind: "Chính sách",
    domainId: "shipping",
    groups: ["CSKH"],
    activeRevision: null,
    versions: [
      {
        revision: 1,
        validFrom: "2026-12-24",
        reason: "Tải bản scan quy định giao hàng",
        state: "failed",
        publicApproved: false,
        chunks: 0,
        newVectors: 0,
        reusedVectors: 0,
        filename: "Quy-dinh-giao-hang-scan.pdf",
        previewQuote: "",
      },
    ],
  },
  {
    id: "doc_47",
    kbId: "k03",
    title: "Định mức mật độ mũi thêu",
    format: "TXT",
    kind: "Tiêu chuẩn",
    domainId: "embroidery",
    groups: ["Kỹ thuật"],
    activeRevision: 1,
    versions: [
      {
        revision: 1,
        validFrom: "2026-10-01",
        reason: "Ban hành thông số máy thêu 12 kim",
        state: "ready",
        publicApproved: false,
        chunks: 18,
        newVectors: 18,
        reusedVectors: 0,
        filename: "Mat-do-mui-theu.txt",
        previewQuote: "Mật độ tiêu chuẩn cho vải cotton 2 chiều là 0.40 mm.",
      },
    ],
  },
];

export type JobStatus = "running" | "queued" | "failed" | "ready" | "superseded" | "waiting_for_review";

export interface JobStep {
  label: string;
  state: "done" | "running" | "pending" | "failed";
}

export interface JobRecord {
  documentId?: string;
  kbId?: string;
  jobId: string;
  docTitle: string;
  filename: string;
  kbName: string;
  revision: number;
  operation: "Lập chỉ mục" | "Dọn dữ liệu";
  status: JobStatus;
  attempts: number;
  startedAt: string;
  requestId: string;
  errorCode?: string;
  errorDetail?: string;
  remediation?: string;
  steps: JobStep[];
}

export const INITIAL_JOBS: JobRecord[] = [
  {
    documentId: "doc_42",
    jobId: "job_019a8f",
    docTitle: "Chính sách đổi áo",
    filename: "Chinh-sach-doi-ao-v3.pdf",
    kbName: "Kinh doanh & CSKH",
    revision: 3,
    operation: "Lập chỉ mục",
    status: "ready",
    attempts: 1,
    startedAt: "15:42 · Hôm nay",
    requestId: "req_019a8f",
    steps: [
      { label: "Tiếp nhận tệp", state: "done" },
      { label: "Kiểm tra an toàn và định dạng", state: "done" },
      { label: "Trích xuất nội dung", state: "done" },
      { label: "Chia đoạn tài liệu", state: "done" },
      { label: "Tạo và tái sử dụng embedding", state: "done" },
      { label: "Kiểm tra chỉ mục", state: "done" },
      { label: "Sẵn sàng phục vụ", state: "done" },
    ],
  },
  {
    documentId: "doc_45",
    jobId: "job_019a7c",
    docTitle: "Chính sách bảo hành",
    filename: "Chinh-sach-bao-hanh-v2.pdf",
    kbName: "Kinh doanh & CSKH",
    revision: 2,
    operation: "Lập chỉ mục",
    status: "running",
    attempts: 1,
    startedAt: "15:40 · Hôm nay",
    requestId: "req_019a7c",
    steps: [
      { label: "Tiếp nhận tệp", state: "done" },
      { label: "Kiểm tra an toàn và định dạng", state: "running" },
      { label: "Trích xuất nội dung", state: "pending" },
      { label: "Chia đoạn tài liệu", state: "pending" },
      { label: "Tạo và tái sử dụng embedding", state: "pending" },
      { label: "Kiểm tra chỉ mục", state: "pending" },
      { label: "Sẵn sàng phục vụ", state: "pending" },
    ],
  },
  {
    documentId: "doc_46",
    jobId: "job_019a41",
    docTitle: "Quy định giao hàng",
    filename: "Quy-dinh-giao-hang-scan.pdf",
    kbName: "Kinh doanh & CSKH",
    revision: 1,
    operation: "Lập chỉ mục",
    status: "failed",
    attempts: 1,
    startedAt: "14:15 · Hôm nay",
    requestId: "req_demo_028",
    errorCode: "OCR_REQUIRED",
    errorDetail: "Tài liệu có nội dung dạng ảnh tại trang 4 và trang 7. Hệ thống hiện chưa hỗ trợ OCR.",
    remediation:
      "Trích xuất nội dung thành TXT mã hóa UTF-8 rồi tải bản đã sửa. Tài liệu chưa được đưa vào không gian tri thức.",
    steps: [
      { label: "Tiếp nhận tệp", state: "done" },
      { label: "Kiểm tra an toàn và định dạng", state: "done" },
      { label: "Trích xuất nội dung", state: "failed" },
      { label: "Chia đoạn tài liệu", state: "pending" },
      { label: "Tạo và tái sử dụng embedding", state: "pending" },
      { label: "Kiểm tra chỉ mục", state: "pending" },
      { label: "Sẵn sàng phục vụ", state: "pending" },
    ],
  },
  {
    documentId: "doc_44",
    jobId: "job_0199e0",
    docTitle: "Hỏi đáp đổi hàng",
    filename: "FAQ-doi-hang-v4.md",
    kbName: "Kinh doanh & CSKH",
    revision: 4,
    operation: "Lập chỉ mục",
    status: "ready",
    attempts: 1,
    startedAt: "10:12 · Hôm nay",
    requestId: "req_0199e0",
    steps: [
      { label: "Tiếp nhận tệp", state: "done" },
      { label: "Kiểm tra an toàn và định dạng", state: "done" },
      { label: "Trích xuất nội dung", state: "done" },
      { label: "Chia đoạn tài liệu", state: "done" },
      { label: "Tạo và tái sử dụng embedding", state: "done" },
      { label: "Kiểm tra chỉ mục", state: "done" },
      { label: "Sẵn sàng phục vụ", state: "done" },
    ],
  },
];
