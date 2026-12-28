import type { SourceLocator } from "./citations";
export type ReviewBlock = {
  block_id: string;
  block_type: string;
  provenance?: {
    method: string;
    visual?: { provider: string; model: string; image_sha256: string; uncertainties: string[] };
  };
  machine_text: string;
  text: string;
  irrelevant: boolean;
  source_refs: { asset_id: string; location: Omit<SourceLocator, "start" | "end"> }[];
  heading_path: string[];
  reading_order: number;
};
export type ReviewIssue = {
  issue_id: string;
  block_id: string;
  severity: "INFO" | "WARNING" | "ERROR" | "CRITICAL";
  issue_type: string;
  description: string;
  suggested_action: string;
  resolution_status: "resolved" | "unresolved";
};
export type ReviewPage = {
  filename: string;
  text_encoding?: string | null;
  document_id: string;
  document_version: number;
  content_revision: number;
  revision_id: string;
  policy_token: string;
  policy: { scope: string; scope_id: string; mode: string; mandatory: number; version: number }[];
  review_mode: string;
  mandatory_scopes: string[];
  review_status: string;
  suspended: boolean;
  availability_status: string;
  approved_revision: number | null;
  active_content_revision: number | null;
  indexing_status: string | null;
  indexing_error: string | null;
  blocking_issues: number;
  unresolved_issues: number;
  issue_count: number;
  block_count: number;
  blocks: ReviewBlock[];
  block_order: string[];
  issues: ReviewIssue[];
  next_cursor: number | null;
  issues_next_cursor: number | null;
};
export const reviewNames: Record<string, string> = {
  needs_review: "Cần rà soát",
  in_review: "Đang rà soát",
  human_approved: "Đã duyệt",
  rejected: "Đã từ chối",
  invalidated: "Cần duyệt lại do thay đổi chính sách",
  ready: "Đang phục vụ",
  not_ready: "Chưa phục vụ",
  suspended: "Tạm ngưng",
  automatic: "Tự động khi đạt kiểm định",
  smart_review: "Rà soát theo chất lượng",
  mandatory: "Bắt buộc rà soát",
};
export const scopeNames: Record<string, string> = {
  organization: "Doanh nghiệp",
  workspace: "Workspace",
  kb: "Không gian",
  type: "Loại tài liệu",
  document: "Tài liệu",
};
