"use client";
import { useState } from "react";
import type { ReviewPage } from "@/lib/review";
type Props = {
  report: ReviewPage;
  busy: boolean;
  cursor: number;
  page: (n: number) => void;
  select: (id: string) => void;
  command: (action: string, body: Record<string, unknown>) => Promise<boolean>;
};
const severity = { INFO: "Thông tin", WARNING: "Cảnh báo", ERROR: "Lỗi", CRITICAL: "Lỗi nghiêm trọng" };
export function ReviewIssues({ report, busy, cursor, page, select, command }: Props) {
  const [checked, setChecked] = useState<string[]>([]),
    [reason, setReason] = useState(""),
    [confirmed, confirm] = useState(false);
  const canApprove =
    !report.blocking_issues && !report.unresolved_issues && confirmed && reason.trim().length >= 3;
  return (
    <section className="card stack review-panel" aria-label="Cảnh báo và phê duyệt">
      <h2>Cảnh báo và phê duyệt</h2>
      <div role="note" aria-label="Đối chiếu nội dung AI">
        <strong>Đối chiếu với tài liệu gốc trước khi duyệt.</strong>
        <p>
          Chữ OCR và mô tả ảnh do AI tạo có thể sai hoặc thiếu, kể cả khi AI khẳng định chắc chắn.
          Nếu tài liệu có nội dung này, hãy mở trang hoặc ảnh gốc để kiểm tra mô tả,
          số liệu, đơn vị và mã định danh; sửa hoặc loại nội dung sai trước khi duyệt.
        </p>
        <p>Nội dung đang chờ phân tích hình ảnh chưa được coi là đã kiểm chứng.</p>
      </div>
      <p>
        {report.unresolved_issues} cảnh báo cần đối chiếu · {report.blocking_issues} lỗi chặn duyệt.
      </p>
      {!report.issues.length && <p>Không có cảnh báo ở trang này.</p>}
      {report.issues.map((issue) => (
        <article className="review-issue" key={issue.issue_id}>
          <strong>
            {severity[issue.severity]} ·{" "}
            {issue.resolution_status === "resolved" ? "Đã đối chiếu" : "Chưa đối chiếu"}
          </strong>
          <p>{issue.description}</p>
          <small>{issue.suggested_action}</small>
          <button disabled={busy} onClick={() => select(issue.block_id)}>
            Mở khối liên quan
          </button>
          {issue.resolution_status !== "resolved" && !["ERROR", "CRITICAL"].includes(issue.severity) && (
            <label className="row">
              <input
                type="checkbox"
                checked={checked.includes(issue.issue_id)}
                disabled={busy}
                onChange={(e) =>
                  setChecked((ids) =>
                    e.target.checked
                      ? [...ids, issue.issue_id]
                      : ids.filter((id) => id !== issue.issue_id),
                  )
                }
              />
              Tôi đã đối chiếu cảnh báo này với bản gốc
            </label>
          )}
        </article>
      ))}
      <div className="row wrap">
        <button disabled={busy || !cursor} onClick={() => page(Math.max(0, cursor - 10))}>
          Cảnh báo trước
        </button>
        <button
          disabled={busy || report.issues_next_cursor == null}
          onClick={() => page(report.issues_next_cursor!)}
        >
          Cảnh báo tiếp
        </button>
      </div>
      <label>
        Lý do / kết quả đối chiếu
        <textarea
          rows={3}
          value={reason}
          disabled={busy}
          maxLength={512}
          onChange={(e) => setReason(e.target.value)}
        />
      </label>
      <button
        disabled={busy || !checked.length || reason.trim().length < 3}
        onClick={() => void command("resolve", { issue_ids: checked, reason })}
      >
        Ghi nhận cảnh báo đã đối chiếu ({checked.length})
      </button>
      <label className="row">
        <input
          type="checkbox"
          checked={confirmed}
          disabled={busy}
          onChange={(e) => confirm(e.target.checked)}
        />
        Tôi đã đối chiếu bản gốc, nội dung hiệu chỉnh và toàn bộ cảnh báo,
        bao gồm mô tả ảnh và số liệu do AI tạo nếu có
      </label>
      {report.indexing_status === "failed" && (
        <button
          disabled={busy || reason.trim().length < 3}
          onClick={() => void command("retry", { reason })}
        >
          Thử lập chỉ mục lại
        </button>
      )}
      <button
        className="primary"
        disabled={busy || !canApprove || report.review_status === "rejected"}
        onClick={() =>
          void command("approve", { policy_token: report.policy_token, confirmed: true, reason })
        }
      >
        Duyệt nội dung và lập chỉ mục
      </button>
      {report.review_status === "rejected" && (
        <small>Cần lưu hiệu chỉnh mới trước khi duyệt lại bản đã từ chối.</small>
      )}
      <div className="row wrap">
        <button
          className="danger"
          disabled={busy || reason.trim().length < 3}
          onClick={() => void command("reject", { reason })}
        >
          Từ chối bản này
        </button>
        <button
          disabled={busy || reason.trim().length < 3}
          onClick={() => void command("suspend", { reason, suspended: !report.suspended })}
        >
          {report.suspended ? "Cho phép phục vụ lại" : "Tạm ngưng tài liệu"}
        </button>
      </div>
      <small>Tạm ngưng áp dụng cho toàn bộ tài liệu, bao gồm các bản cũ và kênh công khai.</small>
    </section>
  );
}
