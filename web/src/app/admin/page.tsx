"use client";
import { QueryTrend } from "@/components/QueryTrend";
import { useState } from "react";
import Link from "next/link";
import {
  ArrowUpRight,
  Database,
  HardDrive,
  ClipboardCheck,
  MessagesSquare,
  CheckCircle2,
  CircleHelp,
  TriangleAlert,
  RefreshCw,
} from "lucide-react";
import { demo, day, today, fmt, type AdminOverview, type AdminEvaluationsResponse } from "@/lib/api";
import { Heading, Metric, State, useData } from "@/components/ui";
import { useUxState } from "@/context/UxStateContext";

function offset(n: number) {
  return new Date(Date.parse(today()) - n * 86400000).toISOString().slice(0, 10);
}
export default function Admin() {
  const ux = useUxState();
  const { reportKB: kb, setReportKB: k } = ux,
    [channel, c] = useState(""),
    [period, p] = useState(7),
    [tick, refresh] = useState(0);
  const params = new URLSearchParams({ from_date: offset(period - 1), to_date: today() });
  if (kb) params.set("kb_id", kb);
  if (channel) params.set("channel", channel);
  const result = useData<AdminOverview>("admin/overview?" + params, tick);
  const tests = useData<AdminEvaluationsResponse>("admin/evaluations" + (kb ? "?kb_id=" + kb : ""), tick);
  const series = [142, 175, 126, 214, 187, 241, 206]
    .map((a, i) => {
      const scale = ux.unmeasured ? 0 : kb === "k02" ? 0.7 : kb ? 0.3 : 1;
      const b = [48, 38, 62, 57, 73, 98, 66][i];
      return {
        date: day(offset(6 - i)).slice(0, 5),
        guest: channel === "internal" ? 0 : Math.round(a * scale),
        staff: channel === "public" ? 0 : Math.round(b * scale),
      };
    })
    .slice(-period);
  const total = series.reduce((n, d) => n + d.guest + d.staff, 0),
    ins = Math.round(total * 0.057),
    partial = Math.round(total * 0.112);
  const m = demo
    ? {
        total_queries: total,
        insufficient_evidence: ins,
        partial,
        answered: total - ins - partial,
        insufficient_rate: total ? ins / total : null,
        system_errors: Math.floor(total * 0.003),
        services: { database: "ok", storage: "ok" },
      }
    : result.value;
  const trend = demo
    ? series
    : result.value?.daily
      ? Array.from({ length: period }, (_, i) => {
          const date = offset(period - 1 - i);
          const point = result.value!.daily!.find((d) => d.day === date);
          return { date: day(date).slice(0, 5), guest: point?.guest || 0, staff: point?.staff || 0 };
        })
      : undefined;
  const recent = tests.value?.items[0];
  const buckets: [string, number][] = m
    ? [
        ["Đủ căn cứ", m.answered],
        ["Một phần", m.partial],
        ["Thiếu căn cứ", m.insufficient_evidence],
      ]
    : [];
  const measured = demo ? !ux.unmeasured && kb !== "k03" : !!recent;
  return (
    <>
      <Heading
        title="Tổng quan vận hành"
        sub={"Từ " + day(offset(period - 1)) + " đến " + day(today()) + " · UTC+7"}
      >
        <select aria-label="Không gian" value={kb} onChange={(e) => k(e.target.value)}>
          <option value="">Tất cả không gian</option>
          {ux.kbs.map((d) => (
            <option key={d.kb_id} value={d.kb_id}>
              {d.name}
            </option>
          ))}
        </select>
        <select aria-label="Kênh" value={channel} onChange={(e) => c(e.target.value)}>
          <option value="">Mọi kênh</option>
          <option value="public">Khách hàng</option>
          <option value="internal">Nhân viên</option>
        </select>
        <select aria-label="Khoảng thời gian" value={period} onChange={(e) => p(+e.target.value)}>
          <option value={7}>7 ngày qua</option>
          <option value={1}>Hôm nay</option>
          {!demo && <option value={30}>30 ngày qua</option>}
        </select>
        {!demo && (
          <button aria-label="Cập nhật" onClick={() => refresh((t) => t + 1)}>
            <RefreshCw />
          </button>
        )}
      </Heading>
      <State source={result} />
      {m && (
        <>
          <div className="metrics">
            <Metric icon={MessagesSquare} tone="blue" name="Lượt hỏi" value={fmt(m.total_queries)} />
            <Metric icon={CheckCircle2} name="Đủ căn cứ" value={fmt(m.answered)} />
            <Metric
              icon={CircleHelp}
              tone="amber"
              name="Tỷ lệ thiếu căn cứ"
              value={
                m.insufficient_rate == null
                  ? "Chưa đo"
                  : fmt(Math.round(m.insufficient_rate * 1000) / 10) + "%"
              }
            />
            <Metric icon={TriangleAlert} tone="red" name="Lỗi hệ thống" value={fmt(m.system_errors)} />
          </div>
          <div className="analytics overview">
            <section className="card pad">
              <div className="spread">
                <h2>{trend ? "Lượt hỏi theo ngày" : "Kết quả trong kỳ"}</h2>
                {trend && (
                  <div className="row key">
                    <span>Khách hàng</span>
                    <span>Nhân viên</span>
                  </div>
                )}
              </div>
              {!m.total_queries ? (
                <State empty="Chưa đo · Không có lượt hỏi trong kỳ." />
              ) : trend ? (
                <QueryTrend days={trend} />
              ) : (
                <div className="breakdown">
                  {buckets.map(([title, n]) => (
                    <div key={title}>
                      <div className="spread">
                        {title}
                        <b>{fmt(n)}</b>
                      </div>
                      <progress value={n} max={m.total_queries} aria-label={title} />
                    </div>
                  ))}
                </div>
              )}
            </section>
            <section className="card pad">
              <h2>{demo ? "Cơ cấu kết quả" : "Dịch vụ"}</h2>
              {demo ? (
                m.total_queries ? (
                  <div className="composition">
                    <div
                      className="ring"
                      style={{
                        background:
                          "conic-gradient(#087969 0 " +
                          (100 * m.answered) / m.total_queries +
                          "%,#6389d1 0 " +
                          (100 * (m.answered + m.partial)) / m.total_queries +
                          "%,#e6a539 0)",
                      }}
                    >
                      <div>
                        <b>{fmt(m.total_queries)}</b>
                        <small>Lượt hỏi</small>
                      </div>
                    </div>
                    <dl>
                      {buckets.map(([title, n]) => (
                        <div key={title} className="spread">
                          <dt>{title}</dt>
                          <dd>
                            {fmt(n)} <small>{fmt(Math.round((n * 1000) / m.total_queries) / 10)}%</small>
                          </dd>
                        </div>
                      ))}
                    </dl>
                  </div>
                ) : (
                  <State empty="Chưa có dữ liệu phân loại." />
                )
              ) : (
                <Services info={m.services} />
              )}
            </section>
          </div>
        </>
      )}
      <div className="analytics bottom">
        <Link href="/evaluations" className="night pad">
          <div className="spread">
            <h2 className="row">
              <ClipboardCheck />
              Đánh giá ngoại tuyến
            </h2>
            <ArrowUpRight />
          </div>
          <p>
            {tests.loading
              ? "Đang tải…"
              : tests.error ||
                (!measured
                  ? "Chưa đo"
                  : demo
                    ? "EVAL-014 · Cấu hình E · 90 câu"
                    : recent!.run_id +
                      " · " +
                      recent!.config_name +
                      " · " +
                      recent!.sample_count +
                      " mẫu")}
          </p>
          <strong>Xem các lần đánh giá</strong>
        </Link>
        {demo && m ? (
          <section className="card pad">
            <h2>Dịch vụ</h2>
            <Services info={m.services} />
          </section>
        ) : (
          <section className="card pad">
            <h2>Phạm vi số liệu</h2>
            <p>
              Lượt hỏi gồm ba nhóm kết quả. Lỗi hệ thống được tính riêng. Đánh giá ngoại tuyến theo không
              gian, độc lập với kỳ và kênh.
            </p>
          </section>
        )}
      </div>
    </>
  );
}
function Services({ info }: { info: AdminOverview["services"] }) {
  return (
    <dl>
      {[
        ["Cơ sở dữ liệu", info.database],
        ["Kho lưu trữ", info.storage],
      ].map(([k, v], i) => (
        <div className="spread" key={k}>
          <dt className="row">
            {i ? <HardDrive /> : <Database />}
            {k}
          </dt>
          <dd className={"badge " + (v === "ok" ? "ready" : "failed")}>
            {v === "ok" ? (i ? "Đã cấu hình" : "Hoạt động") : v === "disabled" ? "Chưa bật" : v}
          </dd>
        </div>
      ))}
    </dl>
  );
}
