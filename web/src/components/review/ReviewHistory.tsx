"use client";
import { State, useData } from "../ui";
import { useState } from "react";
type Entry = {
  event_id: string;
  content_revision: number | null;
  actor: string;
  action: string;
  reason: string;
  created: number;
};
const names: Record<string, string> = {
  extraction: "Trích xuất máy",
  correction: "Sửa nội dung",
  resolve: "Đối chiếu cảnh báo",
  approve: "Duyệt",
  reject: "Từ chối",
  suspend: "Tạm ngưng",
  resume: "Tiếp tục",
  index_activation: "Kích hoạt chỉ mục",
  retry_index: "Thử lập chỉ mục lại",
};
export function ReviewHistory({ path, tick }: { path: string; tick: number }) {
  const [cursor, page] = useState(0);
  const data = useData<{ items: Entry[]; next_cursor: number | null }>(
    path + "/review/history?limit=10&cursor=" + cursor,
    tick,
  );
  return (
    <details className="card stack">
      <summary>Lịch sử rà soát</summary>
      <State source={data} />
      <ol>
        {data.value?.items.map((e) => (
          <li key={e.event_id}>
            <strong>{names[e.action] || e.action}</strong> · {e.actor}
            <small>
              {new Date(e.created * 1000).toLocaleString("vi-VN")} · Bản nội dung{" "}
              {e.content_revision ?? "—"}
            </small>
            <p>{e.reason}</p>
          </li>
        ))}
      </ol>
      <div className="row wrap">
        <button disabled={!cursor} onClick={() => page(Math.max(0, cursor - 10))}>
          Lịch sử trước
        </button>
        <button disabled={data.value?.next_cursor == null} onClick={() => page(data.value!.next_cursor!)}>
          Lịch sử tiếp
        </button>
      </div>
    </details>
  );
}
