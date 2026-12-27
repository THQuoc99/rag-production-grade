"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef, useState, type ReactNode } from "react";
import {
  Activity,
  ArrowRight,
  BarChart3,
  Building2,
  Check,
  ChevronDown,
  ChevronRight,
  ClipboardCheck,
  Files,
  FlaskConical,
  Layers3,
  LogOut,
  Menu,
  MessagesSquare,
  ShieldCheck,
  SlidersHorizontal,
  PanelLeftClose,
  PanelLeftOpen,
  X,
} from "lucide-react";
import { useUxState, ROLE_HOME, type UserRole } from "@/context/UxStateContext";
import { roleLabels } from "@/lib/roles";
import { demo } from "@/lib/api";

const nav = [
  {
    path: "/spaces",
    label: "Không gian & quyền",
    icon: ShieldCheck,
    roles: ["IT"],
  },
  { path: "/it", label: "Tài liệu", icon: Files, roles: ["IT"] },
  { path: "/jobs", label: "Tiến trình xử lý", icon: Activity, roles: ["IT"] },
  { path: "/admin", label: "Tổng quan vận hành", icon: BarChart3, roles: ["Admin"] },
  { path: "/evaluations", label: "Đánh giá chất lượng", icon: ClipboardCheck, roles: ["Admin"] },
  {
    path: "/chat",
    label: "Trợ lý tri thức",
    icon: MessagesSquare,
    roles: ["IT", "Nhân viên", "Khách hàng"],
  },
];
const labels = roleLabels;
const initials: Record<UserRole, string> = {
  IT: "IT",
  Admin: "AD",
  "Nhân viên": "NV",
  "Khách hàng": "KH",
  "Không quyền": "–",
};

export function AppShell({ children }: { children: ReactNode }) {
  const ux = useUxState();
  const { role, workspace, allowed, session } = ux;
  const router = useRouter();
  const path = usePathname();
  const guest = role === "Khách hàng" && (demo || path === "/chat" || !!session);
  const current = path === "/" ? ROLE_HOME[role] : path;
  const items = nav.filter(
    (n) =>
      n.roles.includes(role) && (demo || n.path !== "/chat" || guest || ux.kbs.some((k) => k.can_read)),
  );
  const active = items.find(
    (n) => n.path === current || (n.path === "/it" && current.startsWith("/it/review/")),
  );
  const [panel, setPanel] = useState("");
  const [compact, collapse] = useState(false);
  const menu = useRef<HTMLDivElement>(null);
  const navDialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    function outside(e: PointerEvent) {
      if (!menu.current?.contains(e.target as Node)) setPanel("");
    }
    function escape(e: KeyboardEvent) {
      if (e.key === "Escape") {
        setPanel("");
        menu.current?.querySelector<HTMLButtonElement>("[aria-expanded=true]")?.focus();
      }
    }
    document.addEventListener("pointerdown", outside);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("pointerdown", outside);
      document.removeEventListener("keydown", escape);
    };
  }, []);
  useEffect(() => {
    setPanel("");
    navDialog.current?.close();
  }, [path]);
  function choose(r: UserRole) {
    ux.setRole(r);
    setPanel("");
    ux.setChatScenario("normal");
    router.push(ROLE_HOME[r]);
  }
  if (ux.checking)
    return (
      <div className="center" role="status">
        Đang kiểm tra phiên…
      </div>
    );
  if (!demo && !session && path !== "/chat")
    return (
      <div className="center">
        <form
          className="card stack login"
          onSubmit={(e) => {
            e.preventDefault();
            void ux.login(String(new FormData(e.currentTarget).get("code")));
          }}
        >
          <span className="logo">
            <Layers3 />
          </span>
          <h1>Đăng nhập nội bộ</h1>
          <p>Truy cập không gian làm việc của {workspace}.</p>
          <label>
            Mã đăng nhập
            <input name="code" type="password" required autoComplete="current-password" />
          </label>
          {ux.error && <p role="alert">{ux.error}</p>}
          <button className="primary">
            Đăng nhập <ArrowRight />
          </button>
          <Link href="/chat">Mở trợ lý công khai</Link>
        </form>
      </div>
    );
  const controls = (
    <div ref={menu} className="tools">
      {demo && (
        <>
          <span className="demo" title="Dữ liệu mẫu ngày 24/12/2026">
            <FlaskConical />
            Minh họa
          </span>
          <button
            className="icon-btn"
            aria-label="Tình huống minh họa"
            aria-expanded={panel === "test"}
            onClick={() => setPanel(panel === "test" ? "" : "test")}
          >
            <SlidersHorizontal />
          </button>
        </>
      )}
      {demo || session ? (
        <button
          className="account"
          aria-label="Tài khoản và vai trò"
          aria-expanded={panel === "user"}
          onClick={() => setPanel(panel === "user" ? "" : "user")}
        >
          <span className="avatar">{initials[role]}</span>
          <span className="identity">
            {session?.user_id || labels[role]}
            <small>{session ? labels[role] : workspace}</small>
          </span>
          <ChevronDown />
        </button>
      ) : (
        <Link className="subtle" href="/">
          Đăng nhập nội bộ
        </Link>
      )}
      {panel === "user" && (
        <div className="pop">
          <strong>{demo ? "Xem thử theo vai trò" : "Không gian được cấp"}</strong>
          {allowed.map((r) => (
            <button key={r} aria-pressed={r === role} onClick={() => choose(r)}>
              <span className="avatar">{initials[r]}</span>
              {labels[r]}
              {r === role && <Check />}
            </button>
          ))}
          {session && (
            <button
              onClick={() => {
                setPanel("");
                void ux.logout();
              }}
            >
              <LogOut />
              Đăng xuất
            </button>
          )}
        </div>
      )}
      {demo && panel === "test" && (
        <div className="pop stack">
          <strong>Kiểm thử giao diện</strong>
          {(
            [
              ["Mất kết nối", ux.offline, ux.setOffline],
              ["Hết phiên", ux.sessionExpired, ux.setSessionExpired],
              ["Đang tải", ux.loadingSkeleton, ux.setLoadingSkeleton],
              ["Không gian trống", ux.emptyDocs, ux.setEmptyDocs],
              ["Chưa đo", ux.unmeasured, ux.setUnmeasured],
            ] as const
          ).map(([title, value, set]) => (
            <label key={title} className="check">
              <input type="checkbox" checked={value} onChange={() => set(!value)} />
              {title}
            </label>
          ))}
          <label>
            Trạng thái trợ lý
            <select value={ux.chatScenario} onChange={(e) => ux.setChatScenario(e.target.value)}>
              <option value="normal">Bình thường</option>
              <option value="revoked">Nguồn đã thu hồi</option>
              <option value="rate_limit">Quá giới hạn</option>
              <option value="interrupted">Gián đoạn</option>
            </select>
          </label>
        </div>
      )}
    </div>
  );
  const navigation = (
    <>
      <Link className="brand" href={ROLE_HOME[role]}>
        <span className="logo">
          <Layers3 />
        </span>
        <span>Knowledge AI</span>
      </Link>
      <div className="tenant">
        <Building2 />
        <div>
          {workspace}
          <small>Doanh nghiệp</small>
        </div>
      </div>
      <nav aria-label="Điều hướng chính">
        <p>{role === "Admin" ? "Vận hành" : "Quản lý tri thức"}</p>
        {items.map((n) => (
          <Link
            key={n.path}
            href={n.path}
            title={n.label}
            aria-label={n.label}
            aria-current={n === active ? "page" : undefined}
            onClick={() => navDialog.current?.close()}
          >
            <n.icon />
            <span>{n.label}</span>
            {n.path === "/jobs" &&
              ux.jobs.some((j) => j.status === "running" || j.status === "queued") && (
                <span className="count">
                  {ux.jobs.filter((j) => ["running", "queued"].includes(j.status)).length}
                </span>
              )}
          </Link>
        ))}
      </nav>
      <div className="foot">
        <ShieldCheck />
        <span>
          {demo ? "Chế độ minh họa" : "Phiên nội bộ"}
          <small>{demo ? "Dữ liệu đặt lại khi tải trang" : "Quyền theo tài khoản"}</small>
        </span>
      </div>
    </>
  );
  return (
    <div className={"shell " + (guest ? "guest" : compact ? "compact" : "")}>
      <a href="#content" className="skip">
        Đến nội dung
      </a>
      {!guest && (
        <>
          <aside>{navigation}</aside>
          <dialog className="drawer" ref={navDialog} aria-label="Điều hướng">
            <button
              aria-label="Đóng menu"
              className="close-menu"
              onClick={() => navDialog.current?.close()}
            >
              <X />
            </button>
            {navigation}
          </dialog>
        </>
      )}
      <div className="work">
        <header className="topbar">
          <div className="row crumbs">
            {!guest && (
              <button
                className="icon-btn fold"
                aria-label={compact ? "Mở rộng thanh bên" : "Thu gọn thanh bên"}
                onClick={() => collapse(!compact)}
              >
                {compact ? <PanelLeftOpen /> : <PanelLeftClose />}
              </button>
            )}
            {!guest && (
              <button
                className="menu-btn"
                aria-label="Mở menu"
                onClick={() => navDialog.current?.showModal()}
              >
                <Menu />
              </button>
            )}
            {guest ? (
              <b>{workspace}</b>
            ) : (
              <>
                <span>{workspace}</span>
                <ChevronRight />
                <b>{active?.label || "Truy cập"}</b>
              </>
            )}
          </div>
          {controls}
        </header>
        <main id="content" key={role + ux.generation} tabIndex={-1}>
          {ux.error && (session || path === "/chat") && <div role="alert">{ux.error}</div>}
          {ux.sessionExpired || ux.offline ? (
            <div className="card center">
              <h1>{ux.offline ? "Đã mất kết nối" : "Phiên đã hết hạn"}</h1>
              <button
                className="primary"
                onClick={() => {
                  ux.setSessionExpired(false);
                  ux.setOffline(false);
                }}
              >
                Kết nối lại
              </button>
            </div>
          ) : !active ? (
            <div className="card center">
              <h1>Không có quyền truy cập</h1>
              <p>Liên hệ quản trị viên để yêu cầu quyền phù hợp.</p>
              {items.length > 0 && <Link href={items[0].path}>Về {items[0].label}</Link>}
            </div>
          ) : ux.loadingSkeleton ? (
            <div role="status" className="skeleton">
              Đang tải dữ liệu…
            </div>
          ) : (
            children
          )}
        </main>
      </div>
    </div>
  );
}
