"use client";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { X, Search, RefreshCw, Inbox, type LucideIcon } from "lucide-react";
import { api, demo, message } from "@/lib/api";

export function useData<T>(path: string, version = 0, poll?: (v: T) => boolean) {
  const [data, setData] = useState<{ key: string; value?: T; error?: string }>();
  const [tick, retry] = useState(0);
  const key = JSON.stringify([path, version, tick]);
  useEffect(() => {
    if (!path || demo) return;
    const ctl = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function load() {
      try {
        const value = await api<T>(path, { signal: ctl.signal });
        if (ctl.signal.aborted) return;
        setData({ key, value });
        if (poll?.(value)) timer = setTimeout(load, 4000);
      } catch (e) {
        if (!ctl.signal.aborted) setData({ key, error: message(e) });
      }
    }
    void load();
    return () => {
      ctl.abort();
      clearTimeout(timer);
    };
  }, [path, key]);
  return {
    ...(data?.key === key ? data : {}),
    loading: !!path && !demo && data?.key !== key,
    reload: () => retry((t) => t + 1),
  };
}

export function State({
  source,
  empty,
  children,
}: {
  source?: { loading: boolean; error?: string; reload: () => void };
  empty?: string;
  children?: ReactNode;
}) {
  if (source?.loading)
    return (
      <p role="status" className="skeleton">
        Đang tải dữ liệu…
      </p>
    );
  if (source?.error)
    return (
      <div role="alert" className="stack">
        {source.error}
        <button type="button" onClick={source.reload}>
          <RefreshCw />
          Thử lại
        </button>
      </div>
    );
  return empty ? (
    <div className="blank" role="status">
      <Inbox />
      {empty}
      {children}
    </div>
  ) : null;
}
export function Modal({
  title,
  close,
  children,
  busy = false,
}: {
  title: string;
  close: () => void;
  children: ReactNode;
  busy?: boolean;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const el = ref.current!;
    el.showModal();
    return () => el.close();
  }, []);
  return (
    <dialog
      ref={ref}
      className="modal"
      aria-labelledby="dialog-name"
      onCancel={(e) => {
        e.preventDefault();
        if (!busy) close();
      }}
    >
      <div className="spread">
        <h2 id="dialog-name">{title}</h2>
        <button disabled={busy} aria-label="Đóng" className="icon-btn" onClick={close}>
          <X />
        </button>
      </div>
      {children}
    </dialog>
  );
}
export function Heading({ title, sub, children }: { title: string; sub: string; children?: ReactNode }) {
  return (
    <div className="spread heading">
      <div>
        <h1>{title}</h1>
        <p>{sub}</p>
      </div>
      <div className="row wrap">{children}</div>
    </div>
  );
}
export function Metric({
  icon: Icon,
  name,
  value,
  tone = "",
}: {
  icon: LucideIcon;
  name: string;
  value: ReactNode;
  tone?: string;
}) {
  return (
    <div className="card metric">
      <span className={"tile " + tone}>
        <Icon />
      </span>
      <div>
        {name}
        <b>{value}</b>
      </div>
    </div>
  );
}
export function Find({ hint, value, set }: { hint: string; value: string; set: (s: string) => void }) {
  return (
    <div className="find">
      <Search />
      <input
        maxLength={240}
        type="search"
        aria-label={hint}
        placeholder={hint}
        value={value}
        onChange={(e) => set(e.target.value)}
      />
    </div>
  );
}
export function Badge({ state }: { state: string }) {
  const names: Record<string, string> = {
    superseded: "Đã thay thế",
    ready: "Sẵn sàng",
    processing: "Đang xử lý",
    waiting_for_review: "Chờ rà soát",
    running: "Đang xử lý",
    queued: "Chờ xử lý",
    failed: "Có lỗi",
    draft: "Bản nháp",
    active: "Hiệu lực",
    public: "Công khai",
    future: "Sắp áp dụng",
    expired: "Hết hiệu lực",
  };
  return <span className={"badge " + state}>{names[state] || state}</span>;
}
