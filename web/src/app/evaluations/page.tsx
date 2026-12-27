"use client";

import Link from "next/link";
import { ArrowLeft, ClipboardCheck } from "lucide-react";
import { demo, fmt, type AdminEvaluationsResponse } from "@/lib/api";
import { Heading, State, useData } from "@/components/ui";
import { useUxState } from "@/context/UxStateContext";

export default function Evaluations() {
  const ux = useUxState();
  const { reportKB: kb, setReportKB: choose } = ux;
  const results = useData<AdminEvaluationsResponse>("admin/evaluations" + (kb ? "?kb_id=" + kb : ""));
  const rows = demo
    ? ux.unmeasured || kb === "k03"
      ? []
      : [
          [
            "EVAL-014",
            "Cấu hình E · Hybrid + Rerank",
            "23/12/2026",
            "Bộ kiểm định A",
            "90",
            "Recall 0,93 · MRR 0,87",
            "81/90",
          ],
          [
            "EVAL-013",
            "Cấu hình C · Lexical + Vector",
            "20/12/2026",
            "Bộ kiểm định A",
            "90",
            "Recall 0,88 · MRR 0,81",
            "76/90",
          ],
        ]
    : results.value?.items.map((r) => [
        r.run_id,
        r.config_name,
        new Date(r.measured_at * 1000).toLocaleDateString("vi-VN", { timeZone: "Asia/Ho_Chi_Minh" }),
        r.group_name,
        fmt(r.sample_count),
        r.score === null ? "Chưa đo" : fmt(r.score),
        "",
      ]) || [];
  return (
    <>
      <Heading
        title="Đánh giá chất lượng"
        sub="So sánh các lần kiểm định ngoại tuyến theo cấu hình và nhóm mẫu."
      >
        <select aria-label="Không gian" value={kb} onChange={(e) => choose(e.target.value)}>
          <option value="">Tất cả không gian</option>
          {ux.kbs.map((d) => (
            <option key={d.kb_id} value={d.kb_id}>
              {d.name}
            </option>
          ))}
        </select>
        <Link className="subtle" href="/admin">
          <ArrowLeft />
          Tổng quan
        </Link>
      </Heading>
      <State
        source={results}
        empty={!rows.length ? "Chưa đo · Chưa có lần đánh giá cho phạm vi này." : ""}
      />
      <div className="runs">
        {rows.map(([id, config, date, group, n, score, found], i) => (
          <article className="card pad stack" key={id}>
            <div className="spread">
              <b className="row">
                <ClipboardCheck />
                {id}
                {!i && <span className="badge ready">Mới nhất</span>}
              </b>
              <small>{date}</small>
            </div>
            <h2>{config}</h2>
            <p>
              {group} · {n} mẫu
            </p>
            <div className="eval-score">
              <small>{demo ? "Chỉ số truy xuất" : "Điểm kiểm định"}</small>
              <strong>{score}</strong>
            </div>
            {found && (
              <div className="stack">
                <div className="spread">
                  Câu có căn cứ<b>{found}</b>
                </div>
                <progress
                  max={Number(n)}
                  value={Number(found.split("/")[0])}
                  aria-label="Số câu có căn cứ"
                />
              </div>
            )}
          </article>
        ))}
      </div>
    </>
  );
}
