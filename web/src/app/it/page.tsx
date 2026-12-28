"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import {
  Files,
  FileCheck2,
  TriangleAlert,
  Clock3,
  ArrowLeft,
  Plus,
  RefreshCw,
  Upload,
  FileText,
  Globe2,
  ArrowUpRight,
  Trash2,
  Eye,
  History,
  ChevronRight,
  FolderOpen,
  Check,
  X,
} from "lucide-react";
import { useUxState } from "@/context/UxStateContext";
import { demo, day, today, site } from "@/lib/api";
import { job, record, version, type RecordRow } from "@/lib/documents";
import { type DocVersion, type DocRecord } from "@/lib/fixtures";
import { Heading, Find, State, Badge, useData } from "@/components/ui";
import { DocumentAction, type Action } from "@/components/DocumentAction";

export default function Library() {
  const ux = useUxState();
  const stores = ux.kbs.filter((k) => k.can_manage);
  const store = ux.inventoryKB || ux.docs.find((d) => d.id === ux.documentId)?.kbId;
  const kb = stores.find((k) => k.kb_id === store) || stores[0];
  if (!kb) return <State empty="Chưa có không gian được cấp quyền quản lý." />;
  return (
    <Inventory
      key={kb.kb_id}
      kb={kb.kb_id}
      name={kb.name}
      picker={
        <select
          aria-label="Không gian tri thức"
          value={kb.kb_id}
          onChange={(e) => {
            ux.setInventoryKB(e.target.value);
            ux.setDocumentId("");
            ux.setRevisionTarget("");
          }}
        >
          {stores.map((k) => (
            <option key={k.kb_id} value={k.kb_id}>
              {k.name}
            </option>
          ))}
        </select>
      }
    />
  );
}
function Inventory({ kb, name, picker }: { kb: string; name: string; picker: React.ReactNode }) {
  const ux = useUxState();
  const [domain, filter] = useState(""),
    [status, state] = useState(""),
    [query, find] = useState("");
  const [tab, setTab] = useState("Phiên bản");
  const [action, open] = useState<{ kind: Action; doc?: DocRecord; v?: DocVersion }>();
  const [notice, notify] = useState("");
  const [tick, refresh] = useState(0),
    [pages, setPages] = useState<string[]>([]);
  const [term, search] = useState("");
  const [mobileDetail, expand] = useState(!!ux.documentId);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [bulkBusy, setBulkBusy] = useState(false);
  useEffect(() => {
    const id = setTimeout(() => search(query.trim()), 250);
    return () => clearTimeout(id);
  }, [query]);
  const cursor = pages.at(-1);
  const params = new URLSearchParams({ limit: "30" });
  if (domain) params.set("domain", domain);
  if (term) params.set("q", term);
  if (status) params.set("state", status);
  if (cursor) params.set("cursor", cursor);
  const list = useData<{ items: RecordRow[]; next_cursor: string | null }>(
    "kbs/" + kb + "/documents?" + params,
    tick,
  );
  const folders = useData<{ domain_id: string; name: string }[]>("kbs/" + kb + "/domains", tick);
  const quotas = useData<{
    limits: { max_active_jobs: number; max_documents: number; max_total_bytes: number };
    usage: { active_jobs: number; documents: number; total_bytes: number };
  }>(!demo ? "kbs/" + kb + "/quotas" : "", tick);
  const domains = demo
    ? ux.domains.filter((d) => d.kbId === kb)
    : folders.value?.map((d) => ({ id: d.domain_id, kbId: kb, name: d.name })) || [];
  const all = demo
    ? ux.emptyDocs
      ? []
      : ux.docs.filter((d) => d.kbId === kb)
    : list.value?.items.map((d) => record(d, kb)) || [];
  const label = (id: string) => domains.find((d) => d.id === id)?.name || id;
  const filtered = !demo
    ? all
    : all.filter(
        (d) =>
          (!domain || domain === d.domainId) &&
          (!status || status === d.versions[0].state) &&
          [d.title, d.versions[0].filename, d.kind, label(d.domainId)]
            .join(" ")
            .toLowerCase()
            .includes(query.trim().toLowerCase()),
      );
  const match = filtered.find((d) => d.id === ux.documentId);
  const pinned = !demo && !match && !query && !term && !status && !domain && !cursor && ux.documentId;
  const target = pinned || match?.id || filtered[0]?.id;
  const history = useData<RecordRow[]>(target ? "documents/" + target + "/versions" : "", tick);
  const head = history.value?.[0];
  const selected = pinned
    ? head
      ? record({ ...head, active_revision: history.value?.find((r) => r.effective)?.revision }, kb)
      : undefined
    : match || filtered[0];
  const versions = demo
    ? selected?.versions
    : history.value?.map((row) => ({
        ...version(row),
        publicApproved: ux.publications[row.document_id + ":" + row.revision],
      }));
  useEffect(() => {
    if (ux.revisionTarget && selected?.id === ux.revisionTarget && versions?.length) {
      open({ kind: "revise", doc: { ...selected, versions } });
      ux.setRevisionTarget("");
    }
  }, [ux.revisionTarget, selected, versions, ux.setRevisionTarget]);
  function selectDoc(id: string) {
    ux.setDocumentId(id);
    setTab("Phiên bản");
    expand(true);
    if (window.matchMedia("(max-width: 1000px)").matches)
      requestAnimationFrame(() => document.getElementById("detail")?.focus());
  }
  function changeStatus(value: string) {
    state(value);
    setPages([]);
    expand(false);
  }
  function changeDomain(value: string) {
    filter(value);
    setPages([]);
    expand(false);
  }
  const count = (state: string) => all.filter((d) => d.versions[0].state === state).length;
  const loaded = demo || !!list.value;
  function reset() {
    filter("");
    state("");
    find("");
    search("");
    setPages([]);
    expand(false);
  }
  function toggleSelect(docId: string) {
    setSelectedIds((prev) =>
      prev.includes(docId) ? prev.filter((id) => id !== docId) : [...prev, docId],
    );
  }
  async function runBulk(bulkAction: "retry" | "cancel" | "delete") {
    if (!selectedIds.length || bulkBusy || demo) return;
    setBulkBusy(true);
    try {
      const { api, message } = await import("@/lib/api");
      const res = await api<{
        results: { document_id: string; status: string; code?: string }[];
      }>(
        "kbs/" + kb + "/documents/bulk",
        {
          method: "POST",
          body: JSON.stringify({ action: bulkAction, document_ids: selectedIds }),
        },
        ux.session?.csrf_token,
      );
      const okCount = res.results.filter((r) => r.status === "ok").length;
      const errCount = res.results.length - okCount;
      notify(
        `Thao tác hàng loạt (${bulkAction}): ${okCount} thành công` +
          (errCount ? `, ${errCount} lỗi.` : "."),
      );
      setSelectedIds([]);
      refresh((t) => t + 1);
    } catch (err) {
      const { message } = await import("@/lib/api");
      notify(message(err));
    } finally {
      setBulkBusy(false);
    }
  }
  function done(text: string, id?: string, targetKB?: string) {
    open(undefined);
    notify(text);
    refresh((t) => t + 1);
    if (action?.kind === "delete") {
      ux.setDocumentId("");
      expand(false);
    }
    if (id) {
      if (targetKB) ux.setInventoryKB(targetKB);
      ux.setDocumentId(id);
      reset();
      expand(true);
      setTab("Phiên bản");
      ux.setEmptyDocs(false);
    }
  }
  function viewJob(doc: DocRecord, v: DocVersion) {
    const id = v.job || ux.jobs.find((j) => j.documentId === doc.id && j.revision === v.revision)?.jobId;
    return id ? (
      <Link
        className="link"
        href="/jobs"
        onClick={() => {
          ux.setJobId(id);
          if (!demo)
            ux.setJobs((a) =>
              a.some((j) => j.jobId === id)
                ? a
                : [
                    job(
                      {
                        document_id: doc.id,
                        revision: v.revision,
                        job_id: id,
                        state: v.state === "processing" ? "running" : v.state,
                      },
                      doc.title,
                      kb,
                      name,
                      v.filename,
                    ),
                    ...a,
                  ],
            );
        }}
      >
        Tiến trình <ArrowUpRight />
      </Link>
    ) : null;
  }
  return (
    <>
      <Heading title="Tài liệu" sub="Không gian tri thức → Chủ đề → Tài liệu">
        {picker}
        <button className="primary" disabled={!loaded} onClick={() => open({ kind: "upload" })}>
          <Upload />
          Tải tài liệu
        </button>
      </Heading>
      {notice && (
        <div role="status" className="notice spread">
          <span>
            <Check />
            {notice}
          </span>
          {ux.jobId && notice.includes(ux.jobId) && (
            <Link className="link" href="/jobs">
              Xem tiến trình
              <ArrowUpRight />
            </Link>
          )}
          <button aria-label="Ẩn thông báo" onClick={() => notify("")}>
            <X />
          </button>
        </div>
      )}
      <State source={folders} />
      {!site && <div className="notice">Chưa cấu hình kênh khách. Chức năng công bố tạm tắt.</div>}
      {!folders.loading && !folders.error && !domains.length && (
        <div className="notice">Hãy thêm chủ đề đầu tiên để tải tài liệu.</div>
      )}
      {demo && (
        <div className="inventory-summary" aria-label="Lọc nhanh theo trạng thái">
          {(
            [
              ["", "Tổng tài liệu", Files, "blue"],
              ["ready", "Sẵn sàng", FileCheck2, ""],
              ["processing", "Đang xử lý", Clock3, "purple"],
              ["failed", "Cần kiểm tra", TriangleAlert, "amber"],
            ] as const
          ).map(([value, title, Icon, tone]) => (
            <button
              key={value}
              className="metric"
              aria-pressed={status === value}
              onClick={() => {
                reset();
                changeStatus(status === value ? "" : value);
              }}
            >
              <span className={"tile " + tone}>
                <Icon />
              </span>
              <span>
                {title}
                <b>{value ? count(value) : all.length}</b>
              </span>
            </button>
          ))}
        </div>
      )}
      <div className={"card library" + (mobileDetail && selected ? " showing-detail" : "")}>
        <div className="spread domains">
          <div className="row wrap">
            {[{ id: "", name: "Tất cả" }, ...domains].map((d) => (
              <button key={d.id} aria-pressed={domain === d.id} onClick={() => changeDomain(d.id)}>
                {d.name}
                {demo && <span>{all.filter((a) => !d.id || d.id === a.domainId).length}</span>}
              </button>
            ))}
          </div>
          <button className="link" onClick={() => open({ kind: "folder" })}>
            <Plus />
            Thêm chủ đề
          </button>
        </div>
        <div className="split">
          <section aria-label="Danh sách tài liệu">
            <div className="row filters">
              <Find
                hint={demo ? "Tìm tài liệu, tệp…" : "Tìm tên tài liệu…"}
                value={query}
                set={(v) => {
                  find(v);
                  setPages([]);
                }}
              />
              <select
                value={status}
                onChange={(e) => changeStatus(e.target.value)}
                aria-label="Trạng thái"
              >
                <option value="">Mọi trạng thái</option>
                <option value="ready">Sẵn sàng</option>
                {!demo && (
                  <>
                    <option value="queued">Chờ xử lý</option>
                    <option value="waiting_for_review">Chờ rà soát</option>
                  </>
                )}
                <option value={demo ? "processing" : "running"}>Đang xử lý</option>
                <option value="failed">Có lỗi</option>
              </select>
              <button aria-label="Tải lại" onClick={() => refresh((t) => t + 1)}>
                <RefreshCw />
              </button>
            </div>
            <div className="line legend">
              <span>Tài liệu</span>
              <span>Bản mới</span>
              <span>Trạng thái</span>
            </div>
            {!demo && quotas.value && (
              <div className="spread">
                <small>
                  Hạn mức: {quotas.value.usage.documents}/{quotas.value.limits.max_documents} tài liệu ·{" "}
                  {quotas.value.usage.active_jobs}/{quotas.value.limits.max_active_jobs} tiến trình chạy ·{" "}
                  {(quotas.value.usage.total_bytes / (1024 * 1024)).toFixed(1)}/
                  {(quotas.value.limits.max_total_bytes / (1024 * 1024)).toFixed(0)} MiB
                </small>
              </div>
            )}
            {!demo && selectedIds.length > 0 && (
              <div className="row wrap notice" role="region" aria-label="Thao tác hàng loạt">
                <small>Đã chọn {selectedIds.length} tài liệu</small>
                <button disabled={bulkBusy} onClick={() => runBulk("retry")}>
                  Thử lại
                </button>
                <button disabled={bulkBusy} onClick={() => runBulk("cancel")}>
                  Hủy chạy
                </button>
                <button disabled={bulkBusy} onClick={() => runBulk("delete")}>
                  Xóa
                </button>
                <button disabled={bulkBusy} onClick={() => setSelectedIds([])}>
                  Bỏ chọn
                </button>
              </div>
            )}
            {filtered.map((d) => (
              <div className="row" key={d.id}>
                {!demo && (
                  <input
                    type="checkbox"
                    aria-label={"Chọn " + d.title}
                    checked={selectedIds.includes(d.id)}
                    onChange={() => toggleSelect(d.id)}
                  />
                )}
                <button
                  className="line"
                  aria-pressed={d === selected}
                  onClick={() => selectDoc(d.id)}
                >
                  <span className="row">
                    <span className={"file " + d.format}>
                      <FileText />
                    </span>
                    <span>
                      {d.title}
                      <small>
                        {d.format} · {label(d.domainId)}
                      </small>
                    </span>
                  </span>
                  <span className="rev">v{d.versions[0].revision}</span>
                  <Badge state={d.versions[0].state} />
                  <ChevronRight />
                </button>
              </div>
            ))}
            <State
              source={list}
              empty={
                !filtered.length
                  ? all.length || domain || query || status
                    ? "Không có tài liệu phù hợp."
                    : "Không gian này chưa có tài liệu."
                  : ""
              }
            >
              {(domain || query || status) && <button onClick={reset}>Xóa bộ lọc</button>}
            </State>
            {loaded && (!!all.length || !!pages.length) && (
              <div className="spread results">
                <span>
                  {demo
                    ? "Hiển thị " + filtered.length + " / " + all.length + " tài liệu"
                    : "Trang " + (pages.length + 1) + " · " + filtered.length + " tài liệu"}
                </span>
                {!!pages.length && (
                  <button onClick={() => setPages(pages.slice(0, -1))}>Trang trước</button>
                )}
                {list.value?.next_cursor && (
                  <button onClick={() => setPages([...pages, list.value!.next_cursor!])}>
                    Trang sau
                  </button>
                )}
              </div>
            )}
          </section>
          <section id="detail" tabIndex={-1} className="detail" aria-label="Chi tiết tài liệu">
            {selected ? (
              <>
                <button
                  className="back-list link"
                  onClick={() => {
                    expand(false);
                    requestAnimationFrame(() =>
                      document.querySelector<HTMLButtonElement>(".line[aria-pressed=true]")?.focus(),
                    );
                  }}
                >
                  <ArrowLeft />
                  Danh sách tài liệu
                </button>
                <div className="spread detail-title">
                  <div>
                    <h2>{selected.title}</h2>
                    <div className="eyebrow">
                      <FolderOpen />
                      {label(selected.domainId)} · {selected.format} · {versions?.length ?? "…"} phiên bản
                    </div>
                  </div>
                  <button
                    disabled={!versions?.length}
                    onClick={() => open({ kind: "revise", doc: { ...selected, versions: versions! } })}
                  >
                    <Plus />
                    Bản mới
                  </button>
                </div>
                <div className="tabs">
                  {["Phiên bản", "Thông tin"].map((t) => (
                    <button key={t} aria-pressed={tab === t} onClick={() => setTab(t)}>
                      {t === "Phiên bản" && <History />}
                      {t}
                    </button>
                  ))}
                </div>
                {tab === "Thông tin" ? (
                  <div className="stack">
                    <dl>
                      {[
                        ["Mã tài liệu", selected.id],
                        ["Không gian", name],
                        ["Loại", selected.kind],
                        [
                          "Bản hiệu lực",
                          selected.activeRevision ? "v" + selected.activeRevision : "Chưa có",
                        ],
                      ].map(([k, v]) => (
                        <div className="spread" key={k}>
                          <dt>{k}</dt>
                          <dd>{v}</dd>
                        </div>
                      ))}
                    </dl>
                    <button className="danger" onClick={() => open({ kind: "delete", doc: selected })}>
                      <Trash2 />
                      Xóa tài liệu
                    </button>
                  </div>
                ) : (
                  <>
                    <State source={history} />
                    {!demo && site && versions?.some((v) => v.publicApproved !== undefined) && (
                      <small>Công bố trên {site} theo thao tác gần nhất trong phiên này.</small>
                    )}
                    {versions?.map((v) => (
                      <article
                        key={v.revision}
                        className={
                          "version" + (v.revision === selected.activeRevision ? " effective" : "")
                        }
                      >
                        <div className="row wrap">
                          <b>Phiên bản {v.revision}</b>
                          <Badge
                            state={
                              v.state !== "ready"
                                ? v.state
                                : selected.activeRevision === v.revision
                                  ? "active"
                                  : v.validFrom > today()
                                    ? "future"
                                    : v.validTo && v.validTo <= today()
                                      ? "expired"
                                      : "ready"
                            }
                          />
                          {v.publicApproved && <Badge state="public" />}
                        </div>
                        <small>
                          Từ {day(v.validFrom)}
                          {v.validTo ? " đến trước " + day(v.validTo) : ""}
                        </small>
                        <p>{v.reason || v.filename}</p>
                        {v.state === "failed" && (
                          <p role="alert">Xử lý thất bại. Kiểm tra tiến trình trước khi tải bản mới.</p>
                        )}
                        <div className="row wrap actions">
                          {!demo && v.reviewAvailable && (
                            <Link
                              className="subtle"
                              href={"/it/review/" + selected.id + "/" + v.revision}
                            >
                              Rà soát nội dung
                            </Link>
                          )}
                          {v.state === "ready" && (
                            <>
                              <button onClick={() => open({ kind: "preview", doc: selected, v })}>
                                <Eye />
                                Xem bản gốc
                              </button>
                              {site && v.publicApproved === undefined && (
                                <small className="unknown">Chưa rõ trạng thái công bố trên {site}.</small>
                              )}
                              {site && !v.publicApproved && (
                                <button
                                  className="tinted"
                                  onClick={() => open({ kind: "publish", doc: selected, v })}
                                >
                                  <Globe2 />
                                  {v.publicApproved === undefined
                                    ? "Duyệt / cập nhật"
                                    : "Duyệt cho khách"}
                                </button>
                              )}
                              {site && v.publicApproved !== false && (
                                <button
                                  className="danger"
                                  onClick={() => open({ kind: "revoke", doc: selected, v })}
                                >
                                  Gỡ công khai
                                </button>
                              )}
                            </>
                          )}
                          {viewJob(selected, v)}
                        </div>
                      </article>
                    ))}
                  </>
                )}
              </>
            ) : (
              <State source={history} empty="Chọn tài liệu để xem chi tiết." />
            )}
          </section>
        </div>
      </div>
      {action && (
        <DocumentAction
          {...action}
          kb={kb}
          name={name}
          domains={domains}
          domain={domain}
          close={() => open(undefined)}
          done={done}
        />
      )}
    </>
  );
}
