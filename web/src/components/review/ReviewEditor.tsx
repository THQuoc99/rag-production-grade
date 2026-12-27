"use client";
import { useEffect, useState } from "react";
import { OriginalPanel } from "./OriginalPanel";
import type { ReviewBlock, ReviewPage } from "@/lib/review";
type Props = {
  path: string;
  report: ReviewPage;
  block: ReviewBlock;
  busy: boolean;
  dirty: (value: boolean) => void;
  command: (action: string, body: Record<string, unknown>) => Promise<boolean>;
};
export function ReviewEditor({ path, report, block, busy, command, dirty: notifyDirty }: Props) {
  const [text, setText] = useState(block.text),
    [irrelevant, setIrrelevant] = useState(block.irrelevant);
  const [reason, setReason] = useState("");
  const dirty = text !== block.text || irrelevant !== block.irrelevant;
  useEffect(() => {
    notifyDirty(dirty);
    return () => notifyDirty(false);
  }, [dirty, notifyDirty]);
  const disabled = busy || reason.trim().length < 3;
  function move(direction: number) {
    const order = [...report.block_order],
      at = order.indexOf(block.block_id),
      next = at + direction;
    if (next < 0 || next >= order.length) return;
    [order[at], order[next]] = [order[next], order[at]];
    void command("save", { changes: [], order, reason });
  }
  return (
    <>
      <OriginalPanel path={path} report={report} block={block} />
      <section className="card stack review-panel" aria-label="Hiệu chỉnh nội dung">
        <h2>Nội dung hiệu chỉnh</h2>
        <label htmlFor="review-text">Nội dung khối đang chọn</label>
        <textarea
          id="review-text"
          rows={14}
          maxLength={1000000}
          value={text}
          disabled={busy}
          onChange={(e) => setText(e.target.value)}
        />
        <label className="row">
          <input
            type="checkbox"
            checked={irrelevant}
            disabled={busy}
            onChange={(e) => setIrrelevant(e.target.checked)}
          />
          Bỏ khối không liên quan khỏi nội dung phục vụ
        </label>
        <label>
          Lý do hiệu chỉnh
          <input
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            minLength={3}
            maxLength={512}
            disabled={busy}
          />
        </label>
        {dirty && <p role="status">Có thay đổi chưa lưu. Lưu trước khi chuyển khối hoặc rời trang.</p>}
        <div className="row wrap">
          <button
            className="primary"
            disabled={disabled || !dirty}
            onClick={() =>
              void command("save", {
                changes: [
                  {
                    block_id: block.block_id,
                    text, irrelevant,
                    reason,
                  },
                ],
                reason,
              })
            }
          >
            {busy ? "Đang lưu…" : "Lưu hiệu chỉnh"}
          </button>
          <button
            disabled={disabled}
            onClick={() =>
              void command("save", {
                changes: [{ block_id: block.block_id, reset: true, reason }],
                reason,
              })
            }
          >
            Khôi phục bản máy
          </button>
        </div>
        <div className="row wrap">
          <button disabled={disabled || block.reading_order === 0 || dirty} onClick={() => move(-1)}>
            Đọc trước khối liền trước
          </button>
          <button
            disabled={disabled || block.reading_order === report.block_count - 1 || dirty}
            onClick={() => move(1)}
          >
            Đọc sau khối liền sau
          </button>
        </div>
        <small>
          Lưu tạo một bản nội dung mới và yêu cầu đối chiếu lại cảnh báo. Bản đang phục vụ giữ nguyên tới
          khi bản mới được duyệt và lập chỉ mục thành công.
        </small>
      </section>
    </>
  );
}
