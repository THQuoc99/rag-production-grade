"use client";
import { useState } from "react";
import { sourceLabel, type SourceLocator } from "@/lib/citations";
import { State, useData } from "./ui";
import { encodingLabels, type TextEncoding } from "@/lib/textEncoding";
const blockLabels: Record<string, string> = {
  paragraph: "Đoạn văn",
  heading: "Tiêu đề",
  page: "Trang",
  code: "Mã",
  table_row: "Dòng bảng",
  list: "Danh sách",
  blockquote: "Trích dẫn",
  front_matter: "Thông tin đầu tệp",
  footnote: "Chú thích",
  math: "Công thức",
  reference: "Tham chiếu",
  html: "HTML dạng văn bản",
  image: "Tham chiếu hình ảnh",
};

type Block = {
  block_id: string;
  block_type: string;
  reading_order: number;
  text: string;
  heading_path: string[];
  source_refs: { asset_id: string; location: Omit<SourceLocator, "start" | "end"> }[];
  provenance: { engine: string; engine_version: string; reader_version: string };
};
type CanonicalPage = {
  schema_version: string;
  document_id: string;
  document_version: number;
  source_format: string;
  text_encoding?: TextEncoding | null;
  review_status: "not_started";
  blocks: Block[];
  block_count: number;
  next_cursor: number | null;
};
export function CanonicalExtracted({ path }: { path: string }) {
  const [cursor, setCursor] = useState(0);
  const data = useData<CanonicalPage>(path + "/canonical?cursor=" + cursor + "&limit=10");
  return (
    <section aria-label="Nội dung trích xuất" className="stack">
      <strong>Nội dung trích xuất</strong>
      <p>Đối chiếu nội dung tự động với bản gốc trước khi công bố cho khách.</p>
      <State source={data} />
      {data.value && (
        <>
          <small>
            Phiên bản {data.value.document_version} · {data.value.source_format.toUpperCase()} ·{" "}
            {data.value.text_encoding && encodingLabels[data.value.text_encoding] + " · "}
            {data.value.block_count} khối nội dung · Chưa có phê duyệt nội dung độc lập
          </small>
          {data.value.blocks.map((block) => (
            <article className="card stack" key={block.block_id}>
              <strong>
                {blockLabels[block.block_type] || block.block_type} ·{" "}
                {sourceLabel({
                  ...block.source_refs[0].location,
                  section_path: block.heading_path,
                  start: 0,
                  end: Array.from(block.text).length,
                })}
              </strong>
              <pre
                style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere", font: "inherit", margin: 0 }}
              >
                {block.text}
              </pre>
              <details>
                <summary>Thông tin đối chiếu</summary>
                <small>
                  Mã {block.block_id} · {block.provenance.engine} {block.provenance.engine_version}
                  {" · "}Bộ đọc {block.provenance.reader_version}
                </small>
              </details>
            </article>
          ))}
          <div className="row wrap">
            <button
              type="button"
              disabled={cursor === 0 || data.loading}
              onClick={() => setCursor(cursor - 10)}
            >
              Khối trước
            </button>
            <span aria-live="polite">
              {Math.min(cursor + 1, data.value.block_count)}–
              {Math.min(cursor + 10, data.value.block_count)}
              {" / "}
              {data.value.block_count}
            </span>
            <button
              type="button"
              disabled={data.value.next_cursor === null || data.loading}
              onClick={() => setCursor(data.value!.next_cursor!)}
            >
              Khối tiếp
            </button>
          </div>
        </>
      )}
    </section>
  );
}
