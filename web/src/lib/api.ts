export const API_BASE = "/api/documents";

export interface PublicCitation {
  ref: string;
  title: string;
  locator: string;
  quote: string;
}

export interface PublicChatResponse {
  status: "answered" | "partial" | "insufficient_evidence";
  answer: string;
  citations: PublicCitation[];
  follow_up: string | null;
}

export interface AdminOverview {
  daily?: { day: string; guest: number; staff: number }[];
  timezone: string;
  measurement_status: string;
  total_queries: number;
  answered: number;
  partial: number;
  insufficient_evidence: number;
  insufficient_rate: number | null;
  system_errors: number;
  services: {
    database: string;
    storage: string;
  };
}

export interface EvaluationRun {
  run_id: string;
  kb_id: string | null;
  config_name: string;
  group_name: string;
  sample_count: number;
  score: number | null;
  measured_at: number;
}

export interface AdminEvaluationsResponse {
  measurement_status: string;
  items: EvaluationRun[];
}

export const demo = process.env.NEXT_PUBLIC_DOCUMENTS_MODE !== "live";
export const site = process.env.NEXT_PUBLIC_SITE_SLUG || (demo ? "may-an" : "");
export type KB = {
  kb_id: string;
  name: string;
  can_manage: boolean;
  can_read: boolean;
  can_history: boolean;
  groups: string[];
};
export type Session = {
  can_manage_access?: boolean;
  user_id: string;
  admin: boolean;
  csrf_token: string;
  kbs: KB[];
};

export class ApiError extends Error {
  constructor(public status: number) {
    super(
      (
        {
          401: "Phiên đã hết hạn. Hãy đăng nhập lại.",
          403: "Bạn không có quyền thực hiện thao tác này.",
          404: "Không tìm thấy dữ liệu hoặc quyền truy cập đã thay đổi.",
          409: "Dữ liệu đã thay đổi. Tải lại trước khi thử tiếp.",
          413: "Tệp vượt quá giới hạn.",
          415: "Định dạng hoặc nội dung tệp không hợp lệ. Chọn PDF có chữ, DOCX, TXT hoặc Markdown được hỗ trợ.",
          422: "Kiểm tra dữ liệu đã nhập.",
          429: "Bạn đang gửi quá nhanh. Vui lòng chờ một phút.",
        } as Record<number, string>
      )[status] || "Không kết nối được dịch vụ. Hãy thử lại.",
    );
  }
}
export const message = (e: unknown) =>
  e instanceof ApiError ? e.message : "Không tải được dữ liệu. Vui lòng thử lại.";
export async function api<T>(path: string, init: RequestInit = {}, csrf?: string): Promise<T> {
  const headers = new Headers(init.headers);
  if (csrf) headers.set("X-CSRF-Token", csrf);
  if (typeof init.body === "string") headers.set("Content-Type", "application/json");
  const res = await fetch(API_BASE + "/v1/" + path, {
    ...init,
    headers,
    cache: "no-store",
    credentials: path.startsWith("public/") ? "omit" : "same-origin",
  });
  if (!res.ok) {
    if (res.status === 401 && path !== "session" && !path.startsWith("public/"))
      window.dispatchEvent(new Event("session-ended"));
    throw new ApiError(res.status);
  }
  return res.status === 204 ? (undefined as T) : res.json();
}
export const fmt = (n: number) => n.toLocaleString("vi-VN");
export const day = (iso: string) => iso.split("-").reverse().join("/");
export const today = () =>
  demo ? "2026-12-24" : new Date(Date.now() + 7 * 3600000).toISOString().slice(0, 10);
