"use client";
import { useEffect, useRef, useState } from "react";
export type QueryDay = { date: string; guest: number; staff: number };
export function QueryTrend({ days }: { days: QueryDay[] }) {
  const container = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(560),
    [selected, select] = useState<number>();
  useEffect(() => {
    const el = container.current!;
    const observer = new ResizeObserver((entries) =>
      setWidth(Math.max(240, entries[0].contentRect.width)),
    );
    observer.observe(el);
    return () => observer.disconnect();
  }, []);
  const left = 35,
    right = 16,
    top = 16,
    bottom = 210;
  const peak = Math.max(4, Math.ceil(Math.max(...days.flatMap((d) => [d.guest, d.staff]), 0) / 40) * 40);
  const x = (i: number) =>
    days.length === 1
      ? (left + width - right) / 2
      : left + (i * (width - left - right)) / Math.max(1, days.length - 1);
  const y = (n: number) => bottom - (n / peak) * (bottom - top);
  const active = selected !== undefined ? days[selected] : undefined;
  return (
    <div ref={container} className="query-trend">
      <svg
        viewBox={"0 0 " + width + " 240"}
        width="100%"
        height="240"
        role="group"
        aria-label="Lượt hỏi theo ngày, hai đường Khách hàng và Nhân viên"
        onMouseLeave={() => select(undefined)}
      >
        {Array.from({ length: 5 }, (_, i) => {
          const n = (peak * i) / 4;
          return (
            <g key={i}>
              <line x1={left} x2={width - right} y1={y(n)} y2={y(n)} className="trend-grid" />
              <text x={left - 9} y={y(n) + 4} textAnchor="end">
                {n.toLocaleString("vi-VN")}
              </text>
            </g>
          );
        })}
        {(["guest", "staff"] as const).map((key, i) => (
          <polyline
            key={key}
            data-series={key}
            points={days.map((d, n) => x(n) + "," + y(d[key])).join(" ")}
            fill="none"
            stroke={i ? "#6784d6" : "#087969"}
            strokeWidth="2.8"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        ))}
        {active && (
          <line x1={x(selected!)} x2={x(selected!)} y1={top} y2={bottom} className="trend-guide" />
        )}
        {days.map((d, i) => (
          <g
            key={d.date}
            data-point
            tabIndex={0}
            role="group"
            aria-label={d.date + ", Khách hàng " + d.guest + ", Nhân viên " + d.staff}
            onFocus={() => select(i)}
            onBlur={() => select(undefined)}
            onMouseEnter={() => select(i)}
            onKeyDown={(e) => {
              if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
                e.preventDefault();
                const next = Math.max(
                  0,
                  Math.min(days.length - 1, i + (e.key === "ArrowRight" ? 1 : -1)),
                );
                container.current?.querySelectorAll<SVGGElement>("[data-point]")[next]?.focus();
              }
            }}
          >
            <rect
              x={x(i) - Math.min(15, (width - left - right) / Math.max(1, days.length) / 2)}
              y={top}
              width={Math.min(30, (width - left - right) / Math.max(1, days.length))}
              height={bottom - top}
              fill="transparent"
            />
            {(["guest", "staff"] as const).map((key, n) => (
              <circle
                key={key}
                cx={x(i)}
                cy={y(d[key])}
                r={selected === i ? 5 : 3.5}
                fill="white"
                stroke={n ? "#6784d6" : "#087969"}
                strokeWidth="2"
              />
            ))}
            {(days.length <= 8 || i === 0 || i === days.length - 1 || i % 5 === 0) && (
              <text x={x(i)} y={232} textAnchor="middle">
                {d.date}
              </text>
            )}
          </g>
        ))}
      </svg>
      <div className="trend-readout" role="status">
        {active ? (
          <>
            <b>{active.date}</b>
            <span>
              Khách hàng <strong>{active.guest.toLocaleString("vi-VN")}</strong>
            </span>
            <span>
              Nhân viên <strong>{active.staff.toLocaleString("vi-VN")}</strong>
            </span>
          </>
        ) : (
          <span>Chọn điểm để xem số lượt hỏi từng ngày</span>
        )}
      </div>
    </div>
  );
}
