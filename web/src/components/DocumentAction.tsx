"use client";
import { useRef, useState, type FormEvent } from "react";
import { Download, FileText } from "lucide-react";
import { useUxState } from "@/context/UxStateContext";
import { api, API_BASE, demo, message, site, today } from "@/lib/api";
import type { DocRecord, DocVersion, DomainItem } from "@/lib/fixtures";
import { job, type Receipt } from "@/lib/documents";
import { Modal, State, useData } from "./ui";
import { CanonicalExtracted } from "./CanonicalExtracted";
import { TextFileInput } from "./TextFileInput";
import { decodeUpload, type TextEncoding } from "@/lib/textEncoding";

const titles = {
  upload: "Tải tài liệu",
  revise: "Thêm phiên bản",
  folder: "Thêm chủ đề",
  preview: "Xem bản gốc",
  publish: "Duyệt cho khách",
  revoke: "Gỡ công khai",
  delete: "Xóa tài liệu",
};
export type Action = keyof typeof titles;
type Props = {
  kind: Action;
  doc?: DocRecord;
  v?: DocVersion;
  kb: string;
  name: string;
  domains: DomainItem[];
  domain: string;
  close: () => void;
  done: (s: string, id?: string, targetKB?: string) => void;
};
export function DocumentAction({
  kind,
  doc,
  v,
  kb: initialKB,
  name: initialName,
  domains: initialDomains,
  domain,
  close,
  done,
}: Props) {
  const ux = useUxState(),
    csrf = ux.session?.csrf_token;
  const [busy, pending] = useState(false),
    [error, warn] = useState(""),
    [cursor, page] = useState(0);
  const [uploadKB, setUploadKB] = useState(initialKB);
  const [batchFiles, setBatchFiles] = useState<File[]>([]);
  const [batchStatus, setBatchStatus] = useState<{ name: string; status: string }[]>([]);
  const spaces = ux.kbs.filter((k) => k.can_manage);
  const kb = kind === "upload" ? uploadKB : initialKB;
  const name = spaces.find((k) => k.kb_id === kb)?.name || initialName;
  const folders = useData<{ domain_id: string; name: string }[]>(
    kind === "upload" && kb !== initialKB ? "kbs/" + kb + "/domains" : "",
  );
  const domains =
    kb === initialKB
      ? initialDomains
      : demo
        ? ux.domains.filter((d) => d.kbId === kb)
        : folders.value?.map((d) => ({ id: d.domain_id, kbId: kb, name: d.name })) || [];
  const token = useRef("");
  const upload = kind === "upload" || kind === "revise",
    review = kind === "publish" || kind === "preview";
  const capability = useData<{
    formats: { extension: string; mime_type: string }[];
    max_file_bytes: number;
    canonical_schema: string | null;
    text_encodings?: TextEncoding[];
  }>(upload || review ? "document-capabilities" : "");
  const path = "documents/" + doc?.id + "/versions/" + v?.revision;
  const preview = useData<{ items: { body: string }[]; next_cursor: number | null }>(
    review ? path + "/preview?cursor=" + cursor : "",
  );
  const quote = demo ? v?.previewQuote : preview.value?.items.map((i) => i.body).join("\n");
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy) return;
    const data = new FormData(e.currentTarget),
      field = (key: string) => String(data.get(key) || "").trim();
    if (
      kind === "upload" &&
      (!spaces.some((k) => k.kb_id === kb) || !domains.some((d) => d.id === field("domain")))
    ) {
      warn("Chọn không gian và chủ đề được phép tải tài liệu.");
      return;
    }
    const title = field("title"),
      id = field("id");
    pending(true);
    warn("");
    try {
      if (kind === "folder") {
        if (!title || domains.some((d) => d.id === id || d.name.toLowerCase() === title.toLowerCase()))
          return warn("Nhập tên và mã chủ đề chưa sử dụng.");
        if (demo) ux.setDomains((a) => [...a, { id, kbId: kb, name: title }]);
        else
          await api(
            "kbs/" + kb + "/domains",
            { method: "POST", body: JSON.stringify({ domain_id: id, name: title }) },
            csrf,
          );
        done("Đã thêm chủ đề " + title + ".");
        return;
      }
      if (kind === "delete" && doc) {
        let purgeId = "";
        if (field("confirm") !== doc.title) return warn("Tên xác nhận chưa khớp.");
        if (!demo) {
          const r = await api<Pick<Receipt, "job_id" | "state">>(
            "documents/" + doc.id,
            { method: "DELETE" },
            csrf,
          );
          ux.setJobs((a) => [
            job(
              { ...r, document_id: doc.id, revision: doc.versions[0].revision },
              doc.title,
              kb,
              name,
              "",
              true,
            ),
            ...a.filter((j) => j.documentId !== doc.id),
          ]);
          ux.setJobId(r.job_id);
          purgeId = r.job_id;
        } else ux.setDocs((a) => a.filter((d) => d.id !== doc.id));
        done(
          demo
            ? "Đã xóa khỏi không gian minh họa."
            : "Đã ẩn tài liệu và gửi yêu cầu dọn dữ liệu. Mã " + purgeId,
        );
        return;
      }
      if ((kind === "publish" || kind === "revoke") && doc && v) {
        const publish = kind === "publish";
        if (publish && (!title || data.get("confirmed") !== "on")) return warn("Nhập tên công khai.");
        if (demo)
          ux.setDocs((a) =>
            a.map((d) =>
              d.id === doc.id
                ? {
                    ...d,
                    versions: d.versions.map((item) =>
                      item === v ? { ...item, publicApproved: publish, displayTitle: title } : item,
                    ),
                  }
                : d,
            ),
          );
        else
          await api(
            path + "/publications/" + encodeURIComponent(site),
            publish
              ? { method: "PUT", body: JSON.stringify({ display_title: title, confirmed: true }) }
              : { method: "DELETE" },
            csrf,
          );
        if (!demo)
          ux.setPublications((current) => ({ ...current, [doc.id + ":" + v.revision]: publish }));
        done(
          (publish ? "Đã duyệt" : "Đã gỡ công khai") +
            " bản " +
            v.revision +
            " · " +
            doc.title +
            " · " +
            site,
        );
        return;
      }
      if (!upload) return;
      if (!demo && !capability.value)
        return warn("Chưa xác minh khả năng tiếp nhận tài liệu. Hãy thử lại.");
      if (kind === "upload" && !demo && batchFiles.length > 0) {
        const supported = capability.value!.formats.map((f) => f.extension);
        const maxBytes = capability.value?.max_file_bytes || 6 * 1024 * 1024;
        const results: { name: string; status: string }[] = [];
        let lastDoc = "";
        for (const f of batchFiles) {
          const ext = f.name.split(".").at(-1)?.toLowerCase() || "";
          if (!supported.includes(ext) || !f.size || f.size > maxBytes) {
            results.push({ name: f.name, status: "lỗi định dạng/kích thước" });
            setBatchStatus([...results]);
            continue;
          }
          const media: Record<string, string> = {
            txt: "text/plain",
            md: "text/markdown",
            pdf: "application/pdf",
            docx: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            png: "image/png",
            jpg: "image/jpeg",
            jpeg: "image/jpeg",
            tif: "image/tiff",
            tiff: "image/tiff",
            webp: "image/webp",
          };
          const meta = {
            title: f.name.replace(/\.[^.]+$/, "") || title || f.name,
            ...(ext === "txt" ? { text_encoding: field("text_encoding") || "utf-8" } : {}),
            domain_id: field("domain"),
            kind: "guide",
            groups: [],
            valid_from: field("from"),
            valid_to: field("until") || null,
            reason: field("reason") || null,
          };
          const body = new FormData();
          body.set("file", new Blob([f], { type: media[ext] }), f.name);
          body.set("metadata", JSON.stringify(meta));
          try {
            const receipt = await api<Receipt>(
              "kbs/" + kb + "/documents",
              { method: "POST", headers: { "Idempotency-Key": crypto.randomUUID() }, body },
              csrf,
            );
            lastDoc = receipt.document_id;
            ux.setJobs((a) => [
              job(receipt, meta.title, kb, name, f.name),
              ...a.filter((j) => j.jobId !== receipt.job_id),
            ]);
            ux.setJobId(receipt.job_id);
            results.push({ name: f.name, status: "đã tiếp nhận (" + receipt.job_id + ")" });
          } catch (err) {
            results.push({ name: f.name, status: message(err) });
          }
          setBatchStatus([...results]);
        }
        const okCount = results.filter((r) => r.status.startsWith("đã tiếp nhận")).length;
        done(`Đã tải ${okCount}/${batchFiles.length} tệp vào hàng đợi.`, lastDoc || undefined, kb);
        return;
      }
      const file = data.get("file");
      if (!title) return warn("Cần nhập tên tài liệu.");
      const ext = file instanceof File ? file.name.split(".").at(-1)!.toLowerCase() : "";
      if (ext === "doc") return warn("Tệp Word .doc cũ chưa được hỗ trợ. Hãy mở tệp và lưu thành .docx rồi tải lại.");
      const supported = demo ? ["txt", "md", "pdf", "docx"] : capability.value!.formats.map(f => f.extension);
      if (
        !(file instanceof File) ||
        !supported.includes(ext) ||
        !file.size ||
        file.size > (capability.value?.max_file_bytes || 6 * 1024 * 1024)
      )
        return warn("Chọn tệp có nội dung và định dạng được hỗ trợ trong danh sách, tối đa 6 MiB.");
      const media: Record<string, string> = {
        txt: "text/plain",
        md: "text/markdown",
        pdf: "application/pdf",
        docx: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        png: "image/png", jpg: "image/jpeg", jpeg: "image/jpeg",
        tif: "image/tiff", tiff: "image/tiff", webp: "image/webp",
      };
      let text = "";
      if (ext === "txt" || ext === "md") {
        try {
          text = decodeUpload(
            await file.arrayBuffer(),
            ext === "md" ? "utf-8" : ((field("text_encoding") || "utf-8") as TextEncoding),
            ext === "md",
          ).text;
        } catch (error) {
          return warn(error instanceof Error ? error.message : "Không đọc được văn bản.");
        }
      } else if (demo)
        return warn("Bản minh họa không trích xuất PDF/DOCX. Kết nối API Documents để xử lý tệp thật.");
      const meta = {
        title,
        ...(ext === "txt" ? { text_encoding: field("text_encoding") || "utf-8" } : {}),
        domain_id: field("domain"),
        kind: doc?.kind || "guide",
        groups: [],
        valid_from: field("from"),
        valid_to: field("until") || null,
        reason: field("reason") || null,
        base_revision: doc?.versions[0].revision,
      };
      if (meta.valid_to && meta.valid_to <= meta.valid_from)
        return warn("Ngày kết thúc phải sau ngày bắt đầu.");
      const body = new FormData();
      body.set("file", new Blob([file], { type: media[ext] }), file.name);
      body.set("metadata", JSON.stringify(meta));
      token.current ||= crypto.randomUUID();
      const receipt: Receipt = demo
        ? {
            document_id: doc?.id || crypto.randomUUID(),
            revision: (meta.base_revision || 0) + 1,
            job_id: "job_" + token.current.slice(0, 8),
            state: "ready",
          }
        : await api<Receipt>(
            doc ? "documents/" + doc.id + "/versions" : "kbs/" + kb + "/documents",
            { method: "POST", headers: { "Idempotency-Key": token.current }, body },
            csrf,
          );
      if (demo) {
        const item: DocVersion = {
          revision: receipt.revision,
          validFrom: meta.valid_from,
          validTo: meta.valid_to || undefined,
          reason: meta.reason || "",
          job: receipt.job_id,
          filename: file.name,
          original: file,
          previewQuote: text,
          state: "ready",
          publicApproved: false,
        };
        const versions = [
          item,
          ...(doc?.versions || []).map((old) =>
            old.state === "ready" && (!old.validTo || old.validTo > item.validFrom)
              ? { ...old, validTo: item.validFrom }
              : old,
          ),
        ];
        const active = item.validFrom <= today() && (!item.validTo || item.validTo > today());
        const next: DocRecord = {
          id: receipt.document_id,
          kbId: kb,
          title,
          format: ext.toUpperCase() as DocRecord["format"],
          kind: meta.kind,
          domainId: meta.domain_id,
          groups: meta.groups,
          activeRevision: active
            ? item.revision
            : item.validFrom > today()
              ? doc?.activeRevision || null
              : null,
          versions,
        };
        ux.setDocs((a) => [next, ...a.filter((d) => d.id !== next.id)]);
      }
      ux.setJobs((a) => [
        job(receipt, title, kb, name, file.name),
        ...a.filter((j) => j.jobId !== receipt.job_id),
      ]);
      ux.setJobId(receipt.job_id);
      done(
        (demo
          ? "Đã thêm vào không gian minh họa."
          : "Đã tiếp nhận. Xem tiến trình xử lý hoặc tải lại để cập nhật.") +
          " Mã " +
          receipt.job_id,
        receipt.document_id,
        kb,
      );
    } catch (e) {
      warn(message(e));
    } finally {
      pending(false);
    }
  }
  return (
    <Modal title={titles[kind]} close={close} busy={busy}>
      <form
        className="stack"
        onSubmit={submit}
        onChange={() => {
          token.current = "";
          warn("");
        }}
      >
        <p>
          {name}
          {doc ? " · " + doc.title : ""}
          {v ? " · v" + v.revision : ""}
        </p>
        {kind === "folder" && (
          <>
            <label>
              Tên chủ đề
              <input name="title" maxLength={120} required />
            </label>
            <label>
              Mã chủ đề
              <input
                name="id"
                pattern="[a-zA-Z0-9][a-zA-Z0-9_.\-]{0,95}"
                placeholder="doi-tra"
                required
              />
            </label>
          </>
        )}
        {upload && (
          <>
            {kind === "upload" && (
              <label>
                Không gian
                <select
                  name="space"
                  aria-label="Không gian tải tài liệu"
                  value={kb}
                  disabled={busy}
                  onChange={(e) => {
                    setUploadKB(e.target.value);
                    token.current = "";
                    warn("");
                  }}
                >
                  {spaces.map((k) => (
                    <option key={k.kb_id} value={k.kb_id}>
                      {k.name}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <State source={folders} />
            <State source={capability} />
            {kind === "upload" && !folders.loading && !folders.error && !domains.length && (
              <p role="alert">
                Không gian này chưa có chủ đề. Hãy chọn không gian khác hoặc tạo chủ đề trước.
              </p>
            )}
            <TextFileInput
              formats={
                demo
                  ? ["pdf", "docx", "txt", "md"]
                  : capability.value?.formats.map((f) => f.extension) || []
              }
              maxBytes={capability.value?.max_file_bytes || 6 * 1024 ** 2}
              encodings={
                demo
                  ? ["auto", "utf-8", "utf-16le", "utf-16be", "windows-1258"]
                  : capability.value?.text_encodings || ["utf-8"]
              }
              disabled={busy || (!demo && !capability.value)}
              required={batchFiles.length === 0}
            />
            {kind === "upload" && !demo && (
              <label>
                Hoặc chọn nhiều tệp cùng lúc
                <input
                  type="file"
                  multiple
                  disabled={busy || !capability.value}
                  onChange={(e) => {
                    const files = Array.from(e.target.files || []);
                    setBatchFiles(files);
                    setBatchStatus([]);
                  }}
                />
              </label>
            )}
            {batchStatus.length > 0 && (
              <ul aria-label="Tiến độ tải nhiều tệp">
                {batchStatus.map((item) => (
                  <li key={item.name}>
                    {item.name}: {item.status}
                  </li>
                ))}
              </ul>
            )}
            <label>
              Tên tài liệu
              <input name="title" maxLength={240} defaultValue={doc?.title} required={batchFiles.length === 0} />
            </label>
            <label>
              Chủ đề
              <select
                key={kb}
                name="domain"
                defaultValue={doc?.domainId || (kb === initialKB ? domain : "") || domains[0]?.id}
                required
              >
                {domains.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name}
                  </option>
                ))}
              </select>
            </label>
            <div className="row wrap">
              <label>
                Hiệu lực từ
                <input type="date" name="from" required defaultValue={today()} />
              </label>
              <label>
                Kết thúc trước ngày
                <input type="date" name="until" />
              </label>
            </div>
            <label>
              Ghi chú thay đổi
              <input name="reason" maxLength={512} required={!!doc} />
            </label>
          </>
        )}
        {review && v && (
          <>
            <strong className="row">
              <FileText />
              {v.filename}
            </strong>
            {demo && !v.original && <small>Chỉ có trích đoạn minh họa.</small>}
            <State source={preview} />
            {quote &&
              (!demo && capability.value?.canonical_schema ? (
                <details>
                  <summary>Đoạn dùng để tra cứu</summary>
                  <blockquote>{quote}</blockquote>
                </details>
              ) : (
                <blockquote>{quote}</blockquote>
              ))}
            {!demo && capability.value?.canonical_schema && <CanonicalExtracted key={path} path={path} />}
            {!demo && capability.value && !capability.value.canonical_schema && (
              <p>
                Phiên bản này chưa có bản trích xuất có cấu trúc. Bạn vẫn có thể đối chiếu các đoạn và tải
                bản gốc.
              </p>
            )}
            {preview.value && !quote && <p>Chưa có nội dung để duyệt.</p>}
            {v.chunks != null && (
              <small>
                {v.chunks} đoạn · {v.newVectors} vector mới · {v.reusedVectors} tái sử dụng
              </small>
            )}
            <div className="row wrap">
              {cursor > 0 && (
                <button type="button" onClick={() => page(cursor - 50)}>
                  Trước
                </button>
              )}
              {preview.value?.next_cursor != null && (
                <button type="button" onClick={() => page(preview.value!.next_cursor!)}>
                  Tiếp
                </button>
              )}
              {!demo ? (
                <a className="subtle" href={API_BASE + "/v1/" + path + "/file"} download>
                  <Download />
                  Tải bản gốc
                </a>
              ) : (
                v.original && (
                  <button
                    type="button"
                    onClick={() => {
                      const a = document.createElement("a");
                      a.download = v.filename;
                      a.href = URL.createObjectURL(v.original!);
                      a.click();
                      setTimeout(() => URL.revokeObjectURL(a.href), 5000);
                    }}
                  >
                    <Download />
                    Tải bản gốc
                  </button>
                )
              )}
            </div>
          </>
        )}
        {kind === "publish" && (
          <>
            <label>
              Tên khách sẽ thấy
              <input name="title" required defaultValue={doc?.title} maxLength={240} />
            </label>
            <label className="check">
              <input type="checkbox" name="confirmed" required />
              Tôi đã rà soát toàn bộ bản này và đồng ý công bố cho khách trên {site} trong thời gian hiệu
              lực.
            </label>
          </>
        )}
        {kind === "delete" && (
          <label>
            Xóa tất cả phiên bản và nguồn liên quan. Nhập lại tên tài liệu để xác nhận.
            <input name="confirm" autoComplete="off" required />
          </label>
        )}
        {kind === "revoke" && (
          <p>Khách trên {site} sẽ mất quyền tra cứu phiên bản này. Các phiên bản khác vẫn giữ nguyên.</p>
        )}
        {error && <p role="alert">{error}</p>}
        <div className="row end">
          <button type="button" disabled={busy} onClick={close}>
            {kind === "preview" ? "Đóng" : "Hủy"}
          </button>
          {kind !== "preview" && (
            <button
              className={kind === "delete" || kind === "revoke" ? "destructive" : "primary"}
              disabled={
                busy ||
                (kind === "publish" && !quote) ||
                (upload &&
                  (!domains.length || folders.loading || !!folders.error || (!demo && !capability.value)))
              }
            >
              {busy
                ? "Đang gửi…"
                : kind === "publish"
                  ? "Xác nhận công bố"
                  : kind === "revoke"
                    ? "Xác nhận gỡ"
                    : kind === "delete"
                      ? "Xác nhận xóa"
                      : titles[kind]}
            </button>
          )}
        </div>
      </form>
    </Modal>
  );
}
