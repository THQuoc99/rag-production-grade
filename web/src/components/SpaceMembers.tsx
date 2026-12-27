"use client";
import { useState } from "react";
import { api, demo, message, type KB } from "@/lib/api";
import { INITIAL_KBS } from "@/lib/fixtures";
import { demoSpaces } from "@/lib/spaces";
import { useUxState, type UserRole } from "@/context/UxStateContext";
import { State, useData, Modal } from "./ui";
type Grant = {
  user_id: string;
  can_read: boolean;
  can_manage: boolean;
  can_history: boolean;
  groups: string[];
};
const users = [
  { user_id: "employee", role: "Nhân viên" },
  { user_id: "technical", role: "IT" },
] as const;
export function SpaceMembers() {
  const ux = useUxState();
  const [kb, pick] = useState(""),
    [tick, refresh] = useState(0);
  const [edit, setEdit] = useState<Grant | null>(),
    [remove, setRemove] = useState<Grant>(),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [notice, setNotice] = useState("");
  const inventory = useData<{
    spaces: { kb_id: string; name: string }[];
    members: { user_id: string }[];
  }>("access", tick);
  const spaces = demo
    ? INITIAL_KBS.map((k) => ({ kb_id: k.id, name: k.name }))
    : inventory.value?.spaces || [];
  const current = spaces.find((k) => k.kb_id === kb) || spaces[0];
  const listing = useData<Grant[]>(current ? "kbs/" + current.kb_id + "/members" : "", tick);
  const members = demo ? users : inventory.value?.members || [];
  const rows: Grant[] = demo
    ? users.flatMap((u) => {
        const k = (ux.demoGrants[u.role] ?? demoSpaces(u.role)).find((k) => k.kb_id === current?.kb_id);
        return k ? [{ user_id: u.user_id, ...k }] : [];
      })
    : listing.value?.map((r) => ({
        ...r,
        can_read: !!r.can_read,
        can_manage: !!r.can_manage,
        can_history: !!r.can_history,
      })) || [];
  function changeKB(id: string) {
    pick(id);
    setEdit(undefined);
    setRemove(undefined);
    setError("");
    setNotice("");
  }
  async function save(form: HTMLFormElement | null, revoke = false) {
    const data = form ? new FormData(form) : null;
    const target = revoke ? remove : (edit ?? { user_id: String(data?.get("user") || "") });
    if (!target?.user_id || !current || busy) return;
    const body = { can_manage: !!data?.get("manage") };
    setBusy(true);
    setError("");
    try {
      if (demo) {
        const user = users.find((u) => u.user_id === target.user_id)!;
        const remaining = (ux.demoGrants[user.role] ?? demoSpaces(user.role)).filter(
          (k) => k.kb_id !== current.kb_id,
        );
        const next: KB[] = [
          ...remaining,
          ...(!revoke
            ? [
                {
                  kb_id: current.kb_id,
                  name: current.name,
                  can_read: true,
                  can_history: true,
                  groups: [],
                  ...body,
                },
              ]
            : []),
        ];
        ux.setDemoGrants((v) => ({ ...v, [user.role]: next }));
      } else {
        await api(
          "kbs/" + current.kb_id + "/members/" + encodeURIComponent(target.user_id),
          revoke ? { method: "DELETE" } : { method: "PUT", body: JSON.stringify(body) },
          ux.session?.csrf_token,
        );
      }
      setNotice(
        (revoke ? "Đã thu hồi quyền của " : "Đã cập nhật quyền của ") +
          target.user_id +
          " trong " +
          current.name +
          (demo ? " · Minh họa" : ""),
      );
      setEdit(undefined);
      setRemove(undefined);
      refresh((n) => n + 1);
    } catch (e) {
      setError(message(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <section id="members" className="card pad stack space-intro" aria-label="Thành viên">
      <div className="spread">
        <div>
          <h2>Thành viên</h2>
          <p>Cấp quyền theo tài khoản và từng không gian.</p>
        </div>
        <select
          aria-label="Không gian quản lý thành viên"
          value={current?.kb_id || ""}
          onChange={(e) => changeKB(e.target.value)}
        >
          {spaces.map((k) => (
            <option key={k.kb_id} value={k.kb_id}>
              {k.name}
            </option>
          ))}
        </select>
      </div>
      <State source={inventory} />
      <State source={listing} />
      {notice && <p role="status">{notice}</p>}
      <button
        className="primary"
        disabled={!current || inventory.loading || !!inventory.error}
        onClick={() => {
          setError("");
          setEdit(null);
        }}
      >
        Thêm thành viên
      </button>
      {!listing.loading && !listing.error && rows.length === 0 && (
        <p>Chưa có thành viên trong không gian này.</p>
      )}
      <div className="stack">
        {rows.map((r) => (
          <div className="card pad spread" key={r.user_id}>
            <div>
              <strong>{r.user_id}</strong>
              <p>{r.can_manage ? "Thành viên · Quản lý tài liệu" : "Thành viên"}</p>
            </div>
            <div className="row wrap">
              <button
                disabled={busy || r.user_id === ux.session?.user_id}
                onClick={() => {
                  setError("");
                  setEdit(r);
                }}
              >
                Sửa quyền
              </button>
              <button
                className="danger"
                disabled={busy || r.user_id === ux.session?.user_id}
                onClick={() => {
                  setError("");
                  setRemove(r);
                }}
              >
                Thu hồi
              </button>
            </div>
          </div>
        ))}
      </div>
      {edit !== undefined && (
        <Modal
          title={edit ? "Sửa quyền thành viên" : "Thêm thành viên"}
          busy={busy}
          close={() => setEdit(undefined)}
        >
          <form
            className="stack"
            onSubmit={(e) => {
              e.preventDefault();
              const f = e.currentTarget;
              void save(f);
            }}
          >
            <p>{current?.name}</p>
            {!edit ? (
              <label>
                Tài khoản
                <select name="user" required>
                  {members
                    .filter(
                      (u) =>
                        u.user_id !== ux.session?.user_id && !rows.some((r) => r.user_id === u.user_id),
                    )
                    .map((u) => (
                      <option key={u.user_id}>{u.user_id}</option>
                    ))}
                </select>
              </label>
            ) : (
              <strong>{edit.user_id}</strong>
            )}
            <label className="check">
              <input type="checkbox" name="manage" defaultChecked={edit?.can_manage} />
              Quản lý tài liệu
            </label>
            <p>Thành viên mặc định được chat và xem lịch sử trong không gian này.</p>
            {error && <p role="alert">{error}</p>}
            <button className="primary" disabled={busy || !members.length}>
              {busy ? "Đang lưu…" : "Xác nhận lưu quyền"}
            </button>
          </form>
        </Modal>
      )}
      {remove && (
        <Modal title="Thu hồi quyền" busy={busy} close={() => setRemove(undefined)}>
          <p>
            Thu hồi toàn bộ quyền của {remove.user_id} trong {current?.name}? Những lần tra cứu tiếp theo
            sẽ áp dụng quyền mới.
          </p>
          {error && <p role="alert">{error}</p>}
          <button className="destructive" disabled={busy} onClick={() => void save(null, true)}>
            Xác nhận thu hồi
          </button>
        </Modal>
      )}
    </section>
  );
}
