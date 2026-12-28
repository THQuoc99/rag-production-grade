"use client";
import { useEffect, useState } from "react";
import { API_BASE } from "@/lib/api";
import { sourceLabel } from "@/lib/citations";
import type { ReviewBlock, ReviewPage } from "@/lib/review";
import { ImageSource } from "./ImageSource";
export function OriginalPanel({
  path,
  report,
  block,
}: {
  path: string;
  report: ReviewPage;
  block: ReviewBlock;
}) {
  const [raw, setRaw] = useState(""),
    [error, setError] = useState(""),
    [retry, reload] = useState(0);
  const native = /\.(txt|md)$/i.test(report.filename);
  useEffect(() => {
    if (!native) return;
    const ctl = new AbortController();
    setRaw("");
    setError("");
    void (async () => {
      try {
        const response = await fetch(API_BASE + "/v1/" + path + "/file", {
          signal: ctl.signal,
          credentials: "same-origin",
          cache: "no-store",
        });
        if (!response.ok) throw new Error("Không tải được bản gốc. Kiểm tra phiên hoặc quyền truy cập.");
        const bytes = await response.arrayBuffer();
        if (bytes.byteLength > 6 * 1024 ** 2)
          throw new Error("Bản gốc quá lớn để xem tại đây. Hãy tải tệp để đối chiếu.");
        const text = new TextDecoder(report.text_encoding || "utf-8", { fatal: true }).decode(bytes);
        if (!ctl.signal.aborted) setRaw(text);
      } catch (e) {
        if (!ctl.signal.aborted) setError(e instanceof Error ? e.message : "Không đọc được bản gốc.");
      }
    })();
    return () => ctl.abort();
  }, [path, native, report.text_encoding, retry]);
  const location = block.source_refs[0]?.location;
  const label = location
    ? sourceLabel({ ...location, start: 0, end: Array.from(block.machine_text).length })
    : "Nguồn chưa xác định";
  const start = location?.line_start || 1,
    end = location?.line_end || start;
  const excerpt = raw
    .split(/\r\n?|\n/)
    .slice(Math.max(0, start - 1), end)
    .join("\n");
  return (
    <section className="card stack review-panel" aria-label="Đối chiếu bản gốc">
      <h2>Đối chiếu bản gốc</h2>
      {block.provenance?.visual && (
        <div role="note" className="stack">
          <strong>Mô tả hình do AI tạo · cần kiểm chứng</strong>
          <small>{block.provenance.visual.provider} · {block.provenance.visual.model}</small>
          <p>Đối chiếu ảnh gốc. Sửa hoặc bỏ khối có nội dung sai trước khi xác nhận cảnh báo và duyệt.</p>
          {block.provenance.visual.uncertainties.length > 0 && (
            <details open>
              <summary>Điều AI chưa xác định được</summary>
              <ul>{block.provenance.visual.uncertainties.map((item, index) => <li key={index}>{item}</li>)}</ul>
            </details>
          )}
        </div>
      )}
      <small>
        {report.filename} · {label}
      </small>
      {location && ["image_region", "pdf_region", "docx_image_region"].includes(location.kind || "") ? <ImageSource path={path} location={location} sourceId={block.block_id} /> : native ? (
        error ? (
          <div role="alert">
            {error}
            <button onClick={() => reload((n) => n + 1)}>Tải lại bản gốc</button>
          </div>
        ) : raw ? (
          <pre className="review-text">{excerpt || raw.slice(0, 12000)}</pre>
        ) : (
          <p role="status">Đang tải bản gốc…</p>
        )
      ) : (
        <p>
          Tải bản gốc để đối chiếu đúng bố cục, hình ảnh và bảng. Trình xem trực quan đang được bổ sung
          theo kế hoạch xử lý tài liệu.
        </p>
      )}
      <a className="subtle" href={API_BASE + "/v1/" + path + "/file"}>
        Tải tệp gốc để đối chiếu
      </a>
      <details>
        <summary>Bản trích xuất máy · giữ nguyên</summary>
        <pre className="review-text">{block.machine_text}</pre>
      </details>
    </section>
  );
}
