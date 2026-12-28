"use client";
import { useState, useEffect } from "react";
import { RefreshCw, Clock3, CheckCircle2, Circle, XCircle, ArrowLeft, ChevronRight, RotateCcw, Ban } from "lucide-react";
import Link from "next/link";
import { useUxState } from "@/context/UxStateContext";
import { api, demo, message } from "@/lib/api";
import type { Receipt } from "@/lib/documents";
import { Heading, Find, Badge, State, useData } from "@/components/ui";

type LiveJob = Receipt & {
  attempts: number;
  operation: string;
  title?: string;
  filename?: string;
  stage?: string;
  total_units?: number | null;
  completed_units?: number;
  elapsed_seconds?: number;
  cancel_requested?: boolean;
  can_cancel?: boolean;
  can_retry?: boolean;
  pages?: { total: number; completed: number; failed: number; pending: number } | null;
  error?: string;
  error_info?: { remediation: string; pages: number[] };
  report?: { source_count: number; chunk_count: number; new_vectors: number; reused_vectors: number };
};
export default function Jobs() {
  const ux = useUxState();
  const [query, find] = useState(""),
    [lookupId, setLookupId] = useState(""),
    [state, filter] = useState(""),
    [busyAction, setBusyAction] = useState(false),
    [actionNotice, setActionNotice] = useState("");
  const kbId = ux.inventoryKB || ux.kbs.find((k) => k.can_manage)?.kb_id || "";
  const kbList = useData<{ items: LiveJob[] }>(
    !demo && kbId ? `kbs/${kbId}/jobs?limit=50${state ? `&state=${encodeURIComponent(state)}` : ""}` : "",
    0,
  );
  const liveRows = kbList.value?.items || [];
  const rows = demo
    ? ux.jobs.filter(
        (j) =>
          (!state || state === j.status) &&
          [j.docTitle, j.jobId, j.filename].join(" ").toLowerCase().includes(query.toLowerCase().trim()),
      )
    : ux.jobs.filter(
        (j) =>
          !liveRows.some((r) => r.job_id === j.jobId) &&
          (!state || state === j.status),
      );
  const combinedLive = !demo
    ? liveRows.filter((r) =>
        [r.title || "", r.job_id, r.filename || "", r.document_id]
          .join(" ")
          .toLowerCase()
          .includes(query.toLowerCase().trim()),
      )
    : [];
  const id = demo
    ? (rows.find((j) => j.jobId === ux.jobId) || rows[0])?.jobId
    : ux.jobId || combinedLive[0]?.job_id || rows[0]?.jobId;
  const selected = ux.jobs.find((j) => j.jobId === id);
  const live = useData<LiveJob>(id ? "jobs/" + encodeURIComponent(id) : "", 0, (r) =>
    ["running", "queued"].includes(r.state),
  );
  useEffect(() => {
    const r = live.value;
    if (r && selected && r.state !== selected.status)
      ux.setJobs((items) =>
        items.map((j) => (j.jobId === r.job_id ? { ...j, status: r.state, attempts: r.attempts } : j)),
      );
  }, [live.value, selected, ux.setJobs]);
  const doc = ux.docs.find((d) => d.id === selected?.documentId);
  function linkDoc(revise = false) {
    ux.setInventoryKB(doc?.kbId || selected?.kbId || "");
    ux.setDocumentId(selected?.documentId || live.value?.document_id || "");
    ux.setRevisionTarget(revise && selected?.documentId ? selected.documentId : "");
  }
  async function runJobAction(kind: "cancel" | "retry", resume = true) {
    if (!id || busyAction || demo) return;
    setBusyAction(true);
    setActionNotice("");
    try {
      await api(
        `jobs/${encodeURIComponent(id)}/${kind}`,
        {
          method: "POST",
          body: kind === "retry" ? JSON.stringify({ resume }) : undefined,
        },
        ux.session?.csrf_token,
      );
      setActionNotice(kind === "cancel" ? "Đã gửi yêu cầu hủy xử lý." : "Đã đưa tiến trình vào hàng đợi chạy lại.");
      live.reload();
      kbList.reload();
    } catch (err) {
      setActionNotice(message(err));
    } finally {
      setBusyAction(false);
    }
  }
  const record = demo ? selected : live.value;
  const status = live.value?.state || selected?.status;
  return (
    <>
      <Heading
        title="Tiến trình xử lý"
        sub={
          demo
            ? "Theo dõi việc lập chỉ mục và xử lý tệp lỗi."
            : "Tra cứu theo mã hoặc chọn một yêu cầu trong phiên này."
        }
      >
        <Link className="subtle" href="/it">
          <ArrowLeft />
          Tài liệu
        </Link>
      </Heading>
      <div className="card split jobs">
        <section aria-label="Danh sách xử lý">
          {demo ? (
            <div className="filters row">
              <Find value={query} set={find} hint="Tìm tài liệu, mã xử lý…" />
              <select aria-label="Trạng thái" value={state} onChange={(e) => filter(e.target.value)}>
                <option value="">Mọi trạng thái</option>
                <option value="running">Đang xử lý</option>
                <option value="queued">Chờ xử lý</option>
                <option value="failed">Có lỗi</option>
                <option value="ready">Sẵn sàng</option>
              </select>
            </div>
          ) : (
            <form
              className="filters row"
              onSubmit={(e) => {
                e.preventDefault();
                ux.setJobId(lookupId.trim());
                setLookupId("");
                live.reload();
              }}
            >
              <input
                placeholder="Nhập mã xử lý"
                aria-label="Mã xử lý"
                value={lookupId}
                pattern="[a-zA-Z0-9][a-zA-Z0-9_.\-]{0,95}"
                required
                onChange={(e) => setLookupId(e.target.value)}
              />
              <button className="primary">Tra cứu</button>
            </form>
          )}
          {!demo && (
            <div className="filters row">
              <Find value={query} set={find} hint="Tìm tài liệu, mã xử lý…" />
              <select aria-label="Trạng thái" value={state} onChange={(e) => filter(e.target.value)}>
                <option value="">Mọi trạng thái</option>
                <option value="running">Đang xử lý</option>
                <option value="queued">Chờ xử lý</option>
                <option value="waiting_for_review">Chờ rà soát</option>
                <option value="failed">Có lỗi</option>
                <option value="cancelled">Đã hủy</option>
                <option value="ready">Sẵn sàng</option>
              </select>
            </div>
          )}
          {!demo &&
            combinedLive.map((j) => (
              <button
                className="line"
                key={j.job_id}
                aria-pressed={j.job_id === id}
                onClick={() => {
                  ux.setJobId(j.job_id);
                  live.reload();
                  if (window.innerWidth <= 1000)
                    requestAnimationFrame(() => document.getElementById("job-detail")?.focus());
                }}
              >
                <span className="row">
                  <span className="file">
                    <Clock3 />
                  </span>
                  <span>
                    {j.title || j.document_id}
                    <small>
                      {j.operation} · v{j.revision}
                      {j.total_units ? ` · ${j.completed_units || 0}/${j.total_units}` : ""}
                    </small>
                  </span>
                </span>
                <Badge state={j.state} />
                <ChevronRight />
              </button>
            ))}
          {rows.map((j) => (
            <button
              className="line"
              key={j.jobId}
              aria-pressed={j.jobId === id}
              onClick={() => {
                ux.setJobId(j.jobId);
                live.reload();
                if (window.innerWidth <= 1000)
                  requestAnimationFrame(() => document.getElementById("job-detail")?.focus());
              }}
            >
              <span className="row">
                <span className="file">
                  <Clock3 />
                </span>
                <span>
                  {j.docTitle}
                  <small>
                    {j.operation} · v{j.revision} {j.startedAt}
                  </small>
                </span>
              </span>
              {demo ? <Badge state={j.status} /> : <small>{j.jobId.slice(0, 12)}…</small>}
              <ChevronRight />
            </button>
          ))}
          {!rows.length && !combinedLive.length && (
            <State empty={demo ? "Không có tiến trình phù hợp." : "Chưa có yêu cầu trong phiên."} />
          )}
        </section>
        <section className="detail" tabIndex={-1} id="job-detail">
          {!id ? (
            <State empty="Chọn tiến trình để xem chi tiết." />
          ) : (
            <>
              <div className="spread">
                <h2>Chi tiết xử lý</h2>
                {!demo && (
                  <button onClick={live.reload}>
                    <RefreshCw />
                    Cập nhật
                  </button>
                )}
              </div>
              <State source={live} />
              {record && status && (
                <div className="stack">
                  <div className="spread">
                    <strong>
                      {selected?.docTitle || live.value?.document_id} · v{record.revision}
                    </strong>
                    <Badge state={status} />
                  </div>
                  {!demo && ["queued", "running"].includes(status) && (
                    <small role="status">Tự cập nhật sau mỗi 4 giây</small>
                  )}
                  {!demo && live.value?.total_units && live.value.total_units > 0 && (
                    <div className="stack">
                      <div className="spread">
                        <small>
                          Giai đoạn: <strong>{live.value.stage || status}</strong>
                        </small>
                        <small>
                          {live.value.completed_units ?? 0}/{live.value.total_units} đơn vị
                          {typeof live.value.elapsed_seconds === "number"
                            ? ` · ${live.value.elapsed_seconds.toFixed(1)}s`
                            : ""}
                        </small>
                      </div>
                      <progress
                        max={live.value.total_units}
                        value={live.value.completed_units ?? 0}
                        aria-label="Tiến độ xử lý thực tế"
                      />
                    </div>
                  )}
                  {!demo && (live.value?.can_cancel || live.value?.can_retry) && (
                    <div className="row wrap">
                      {live.value?.can_cancel && (
                        <button
                          className="subtle"
                          disabled={busyAction}
                          onClick={() => runJobAction("cancel")}
                        >
                          <Ban />
                          Hủy xử lý
                        </button>
                      )}
                      {live.value?.can_retry && (
                        <button
                          className="primary"
                          disabled={busyAction}
                          onClick={() => runJobAction("retry", true)}
                        >
                          <RotateCcw />
                          Tiếp tục từ checkpoint
                        </button>
                      )}
                    </div>
                  )}
                  {actionNotice && <small role="status">{actionNotice}</small>}
                  {status === "waiting_for_review" && live.value && (
                    <p role="status">
                      Đã trích xuất. Cần Quản trị IT rà soát trước khi lập chỉ mục.
                      <Link
                        className="subtle"
                        href={"/it/review/" + live.value.document_id + "/" + live.value.revision}
                      >
                        Mở rà soát nội dung
                      </Link>
                    </p>
                  )}
                  {selected?.steps.map((step) => {
                    const Icon = {
                      running: Clock3,
                      done: CheckCircle2,
                      pending: Circle,
                      failed: XCircle,
                    }[step.state];
                    return (
                      <div className={"row step " + step.state} key={step.label}>
                        <Icon />
                        {step.label}
                      </div>
                    );
                  })}
                  {status === "failed" && (
                    <div role="alert">
                      {selected?.errorDetail || live.value?.error || "Xử lý thất bại."}{" "}
                      {live.value?.error_info?.remediation} {selected?.remediation}
                    </div>
                  )}
                  {(doc ||
                    (!demo &&
                      selected?.kbId &&
                      live.value?.operation === "index" &&
                      live.value.document_id === selected.documentId)) && (
                    <Link
                      className={status === "failed" ? "subtle tinted" : "link"}
                      href="/it"
                      onClick={() => linkDoc(status === "failed")}
                    >
                      {status === "failed" ? "Tải bản đã sửa" : "Mở tài liệu"}
                      <ChevronRight />
                    </Link>
                  )}
                  <dl>
                    {[
                      ["Mã xử lý", id],
                      [
                        "Thao tác",
                        selected?.operation ||
                          (live.value?.operation === "purge" ? "Dọn dữ liệu" : "Lập chỉ mục"),
                      ],
                      ["Tên tệp", selected?.filename],
                      ["Không gian", selected?.kbName],
                      ["Số lần chạy", String(record.attempts)],
                      ...(!demo && live.value?.report
                        ? [
                            ["Khối nội dung", String(live.value.report.source_count)],
                            ["Đoạn đã lập chỉ mục", String(live.value.report.chunk_count)],
                            ["Vector mới", String(live.value.report.new_vectors)],
                            ["Vector dùng lại", String(live.value.report.reused_vectors)],
                          ]
                        : []),
                      ["Mã yêu cầu", selected?.requestId],
                    ].map(
                      ([k, v]) =>
                        v && (
                          <div className="spread" key={k}>
                            <dt>{k}</dt>
                            <dd>{v}</dd>
                          </div>
                        ),
                    )}
                  </dl>
                </div>
              )}
            </>
          )}
        </section>
      </div>
    </>
  );
}
