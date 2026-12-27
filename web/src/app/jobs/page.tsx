"use client";
import { useState, useEffect } from "react";
import { RefreshCw, Clock3, CheckCircle2, Circle, XCircle, ArrowLeft, ChevronRight } from "lucide-react";
import Link from "next/link";
import { useUxState } from "@/context/UxStateContext";
import { demo } from "@/lib/api";
import type { Receipt } from "@/lib/documents";
import { Heading, Find, Badge, State, useData } from "@/components/ui";
export default function Jobs() {
  const ux = useUxState();
  const [query, find] = useState(""),
    [state, filter] = useState("");
  const rows = demo
    ? ux.jobs.filter(
        (j) =>
          (!state || state === j.status) &&
          [j.docTitle, j.jobId, j.filename].join(" ").toLowerCase().includes(query.toLowerCase().trim()),
      )
    : ux.jobs;
  const id = demo
    ? (rows.find((j) => j.jobId === ux.jobId) || rows[0])?.jobId
    : ux.jobId || rows[0]?.jobId;
  const selected = ux.jobs.find((j) => j.jobId === id);
  const live = useData<
    Receipt & {
      attempts: number;
      operation: string;
      error?: string;
      error_info?: { remediation: string; pages: number[] };
      report?: { source_count: number; chunk_count: number; new_vectors: number; reused_vectors: number };
    }
  >(id ? "jobs/" + encodeURIComponent(id) : "", 0, (r) => ["running", "queued"].includes(r.state));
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
                ux.setJobId(query.trim());
                find("");
                live.reload();
              }}
            >
              <input
                placeholder="Nhập mã xử lý"
                aria-label="Mã xử lý"
                value={query}
                pattern="[a-zA-Z0-9][a-zA-Z0-9_.\-]{0,95}"
                required
                onChange={(e) => find(e.target.value)}
              />
              <button className="primary">Tra cứu</button>
            </form>
          )}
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
          {!rows.length && (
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
