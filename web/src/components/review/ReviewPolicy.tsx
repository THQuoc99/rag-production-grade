"use client";
import { useState, type FormEvent } from "react";
import { api, message } from "@/lib/api";
import { reviewNames, scopeNames, type ReviewPage } from "@/lib/review";
import { State, useData } from "../ui";
type Policy = { version: number; mode: string; mandatory: boolean };
export function ReviewPolicy({
  doc,
  report,
  csrf,
  changed,
}: {
  doc: string;
  report: ReviewPage;
  csrf?: string;
  changed: () => void;
}) {
  const [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const data = useData<Policy>("review-policies/document/" + doc);
  async function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy || !data.value) return;
    const values = new FormData(e.currentTarget);
    setBusy(true);
    setError("");
    try {
      await api(
        "review-policies/document/" + doc,
        {
          method: "PUT",
          body: JSON.stringify({
            expected_version: data.value.version,
            mode: values.get("mode"),
            mandatory: values.get("mandatory") === "on",
            reason: values.get("reason"),
          }),
        },
        csrf,
      );
      data.reload();
      changed();
    } catch (e) {
      setError(message(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <details className="card stack">
      <summary>Chính sách rà soát</summary>
      <p>
        Chế độ hiệu lực: <strong>{reviewNames[report.review_mode]}</strong>. Quy định bắt buộc ở cấp trên
        luôn được giữ.
      </p>
      <ul>
        {report.policy.map((p) => (
          <li key={p.scope}>
            {scopeNames[p.scope]} · {reviewNames[p.mode]}
            {p.mandatory ? " · Bắt buộc" : ""}
          </li>
        ))}
      </ul>
      {!report.policy.length && <p>Đang dùng chế độ rà soát theo chất lượng mặc định.</p>}
      <State source={data} />
      {error && <p role="alert">{error}</p>}
      {data.value && (
        <form onSubmit={save} className="stack" key={data.value.version}>
          <label>
            Chính sách riêng của tài liệu
            <select name="mode" defaultValue={data.value.mode} disabled={busy}>
              {["smart_review", "mandatory", "automatic"].map((m) => (
                <option key={m} value={m}>
                  {reviewNames[m]}
                </option>
              ))}
            </select>
          </label>
          <label className="row">
            <input
              type="checkbox"
              name="mandatory"
              defaultChecked={!!data.value.mandatory}
              disabled={busy}
            />
            Bắt buộc rà soát
          </label>
          <label>
            Lý do thay đổi
            <input name="reason" minLength={3} maxLength={512} required disabled={busy} />
          </label>
          <small>Thay đổi chính sách có thể yêu cầu duyệt lại nội dung đang phục vụ.</small>
          <button disabled={busy || !csrf} type="submit">
            Lưu chính sách tài liệu
          </button>
        </form>
      )}
    </details>
  );
}
