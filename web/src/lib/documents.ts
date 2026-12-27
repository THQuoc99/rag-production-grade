import type { DocRecord, DocVersion, JobStatus, JobRecord } from "./fixtures";
export type Receipt = { job_id: string; document_id: string; state: JobStatus; revision: number };
export type RecordRow = Receipt & {
  title: string;
  filename: string;
  valid_from: string;
  valid_to?: string;
  reason?: string;
  domain_id: string;
  groups: string[];
  effective: boolean;
  active_revision?: number | null;
  kind: string;
  review_status?: string;
  availability_status?: string;
};
export function version(d: RecordRow): DocVersion {
  return {
    revision: d.revision,
    validFrom: d.valid_from,
    validTo: d.valid_to,
    reason: d.reason || "",
    state: ["ready", "failed", "waiting_for_review"].includes(d.state)
      ? (d.state as DocVersion["state"])
      : "processing",
    reviewAvailable: !!d.review_status && d.review_status !== "not_started",
    availability: d.availability_status,
    job: d.job_id,
    filename: d.filename,
    previewQuote: "",
  };
}
export function record(d: RecordRow, kbId: string): DocRecord {
  return {
    id: d.document_id,
    kbId,
    title: d.title,
    domainId: d.domain_id,
    kind: d.kind,
    groups: d.groups,
    activeRevision: d.active_revision ?? null,
    format: (d.filename.split(".").at(-1)?.toUpperCase() || "TXT") as DocRecord["format"],
    versions: [version(d)],
  };
}
export function job(
  r: Receipt,
  title: string,
  kbId: string,
  kb: string,
  name: string,
  purge = false,
): JobRecord {
  return {
    kbId,
    documentId: r.document_id,
    jobId: r.job_id,
    docTitle: title,
    filename: name,
    kbName: kb,
    revision: r.revision,
    operation: purge ? "Dọn dữ liệu" : "Lập chỉ mục",
    status: r.state,
    attempts: 0,
    startedAt: "",
    requestId: "",
    steps: [],
  };
}
