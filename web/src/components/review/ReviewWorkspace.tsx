"use client";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { useUxState } from "@/context/UxStateContext";
import { api, API_BASE, demo, message } from "@/lib/api";
import { reviewNames, type ReviewPage } from "@/lib/review";
import { Heading, State, useData } from "../ui";
import { ReviewEditor } from "./ReviewEditor";
import { ReviewIssues } from "./ReviewIssues";
import { ReviewHistory } from "./ReviewHistory";
import { ReviewPolicy } from "./ReviewPolicy";
import "./review.css";

export function ReviewWorkspace({ doc, revision }: { doc: string; revision: number }) {
  const ux = useUxState(),
    csrf = ux.session?.csrf_token;
  const [cursor, setCursor] = useState(0),
    [issueCursor, setIssueCursor] = useState(0),
    [tick, refresh] = useState(0);
  const [dirty, setDirty] = useState(false);
  const [selected, select] = useState(""),
    [busy, pending] = useState(false),
    [error, warn] = useState(""),
    [notice, notify] = useState("");
  const request = useRef({ signature: "", key: "" });
  const path = "documents/" + doc + "/versions/" + revision;
  const data = useData<ReviewPage>(path + "/review?limit=10&cursor=" + cursor, tick);
  const issues = useData<ReviewPage>(path + "/review?limit=10&cursor=" + issueCursor, tick);
  const report = data.value;
  useEffect(() => {
    if (!dirty) return;
    const guard = (e: BeforeUnloadEvent) => {
      e.preventDefault();
      e.returnValue = "";
    };
    window.addEventListener("beforeunload", guard);
    return () => window.removeEventListener("beforeunload", guard);
  }, [dirty]);
  const block = report?.blocks.find((b) => b.block_id === selected) || report?.blocks[0];
  useEffect(() => {
    if (report && ["queued", "running"].includes(report.indexing_status || "") && !busy) {
      const timer = setTimeout(() => refresh((n) => n + 1), 4000);
      return () => clearTimeout(timer);
    }
  }, [report, busy]);
  async function command(action: string, body: Record<string, unknown>) {
    if (busy || !report) return false;
    const payload = { expected_revision: report.content_revision, ...body },
      signature = JSON.stringify([action, payload]);
    if (request.current.signature !== signature)
      request.current = { signature, key: crypto.randomUUID() };
    pending(true);
    warn("");
    notify("");
    try {
      await api(
        path + "/review" + (action === "save" ? "" : "/" + action),
        {
          method: action === "save" ? "PATCH" : "POST",
          headers: { "Idempotency-Key": request.current.key },
          body: JSON.stringify(payload),
        },
        csrf,
      );
      request.current = { signature: "", key: "" };
      setDirty(false);
      refresh((n) => n + 1);
      notify(
        action === "approve" ? "Đã duyệt. Tiến trình lập chỉ mục sẽ tiếp tục." : "Đã ghi nhận thay đổi.",
      );
      return true;
    } catch (e) {
      warn(message(e));
      return false;
    } finally {
      pending(false);
    }
  }
  function choose(id: string) {
    if (!report) return;
    const index = report.block_order.indexOf(id);
    if (index < 0) return;
    setCursor(Math.floor(index / 10) * 10);
    select(id);
  }
  if (demo) return <State empty="Rà soát nội dung cần kết nối API và đăng nhập tài khoản Quản trị IT." />;
  return (
    <div className="stack review-workspace">
      <Heading
        title="Rà soát nội dung"
        sub={"Phiên bản tệp " + revision + " · Đối chiếu bản gốc trước khi đưa vào tra cứu"}
      >
        <Link
          href="/it"
          onClick={(e) => {
            if (dirty && !window.confirm("Bỏ các thay đổi chưa lưu?")) e.preventDefault();
          }}
          className="subtle"
        >
          Về tài liệu
        </Link>
        <a href={API_BASE + "/v1/" + path + "/file"} className="subtle">
          Tải bản gốc
        </a>
        <button
          disabled={busy || dirty}
          onClick={() => {
            data.reload();
            issues.reload();
          }}
        >
          Tải lại
        </button>
      </Heading>
      <State source={data} />
      {error && (
        <p role="alert">
          {error} Nội dung chưa lưu vẫn còn trên màn hình. Tải lại để nhận bản mới nếu có xung đột.
        </p>
      )}
      {notice && <p role="status">{notice}</p>}
      {report && (
        <>
          {report.indexing_status === "failed" && (
            <p role="alert">
              Lập chỉ mục chưa thành công. Bản đang phục vụ được giữ nguyên. Mã lỗi:{" "}
              {report.indexing_error}. Kiểm tra tiến trình trước khi thử lại.
            </p>
          )}
          <div className="card row wrap" aria-live="polite">
            <strong>{reviewNames[report.review_status] || report.review_status}</strong>
            <span>{reviewNames[report.availability_status]}</span>
            <span>Bản nội dung {report.content_revision}</span>
            <span>Đang phục vụ: {report.active_content_revision ?? "chưa có"}</span>
          </div>
          <div className="row wrap">
            <label>
              Khối nội dung
              <select
                disabled={busy || dirty}
                value={block?.block_id || ""}
                onChange={(e) => select(e.target.value)}
              >
                {report.blocks.map((b) => (
                  <option key={b.block_id} value={b.block_id}>
                    {b.reading_order + 1}. {b.text.slice(0, 70)}
                  </option>
                ))}
              </select>
            </label>
            <button
              disabled={busy || dirty || !cursor}
              onClick={() => {
                setCursor((n) => Math.max(0, n - 10));
                select("");
              }}
            >
              Khối trước
            </button>
            <button
              disabled={busy || dirty || report.next_cursor == null}
              onClick={() => {
                setCursor(report.next_cursor!);
                select("");
              }}
            >
              Khối tiếp
            </button>
            <small>{report.block_count} khối · Hiển thị tối đa 10 khối mỗi trang</small>
          </div>
          <div className="review-grid" aria-busy={busy}>
            {block && (
              <ReviewEditor
                key={block.block_id + ":" + report.content_revision}
                path={path}
                report={report}
                block={block}
                busy={busy}
                dirty={setDirty}
                command={command}
              />
            )}
            <div>
              <State source={issues} />
              {issues.value && (
                <ReviewIssues
                  key={issues.value.content_revision + ":" + issueCursor}
                  report={issues.value}
                  busy={busy || dirty || issues.value.content_revision !== report.content_revision}
                  cursor={issueCursor}
                  page={setIssueCursor}
                  select={choose}
                  command={command}
                />
              )}
            </div>
          </div>
          {!block && <State empty="Không có khối nội dung để rà soát." />}
          <fieldset className="review-policy-fieldset" disabled={busy || dirty}>
            <ReviewPolicy doc={doc} report={report} csrf={csrf} changed={() => refresh((n) => n + 1)} />
          </fieldset>
          <ReviewHistory path={path} tick={tick} />
        </>
      )}
    </div>
  );
}
