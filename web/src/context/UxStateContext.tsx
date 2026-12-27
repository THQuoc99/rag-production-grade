"use client";

import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { usePathname } from "next/navigation";
import { api, ApiError, demo, message, type Session } from "@/lib/api";
import { demoSpaces } from "@/lib/spaces";
import { INITIAL_DOCS, INITIAL_DOMAINS, INITIAL_JOBS, INITIAL_KBS } from "@/lib/fixtures";

import { roles, ROLE_HOME, allowedRoles, type UserRole } from "@/lib/roles";
export { roles, ROLE_HOME, type UserRole };

function useWorkspace() {
  const path = usePathname();
  const [role, setRole] = useState<UserRole>(() =>
    path === "/admin" || path === "/evaluations" ? "Admin" : path === "/chat" ? "Nhân viên" : "IT",
  );
  const [session, setSession] = useState<Session | null>(null);
  const [checking, setChecking] = useState(!demo);
  const [error, setError] = useState("");
  const [jobs, setJobs] = useState(demo ? INITIAL_JOBS : []);
  const [docs, setDocs] = useState(demo ? INITIAL_DOCS : []);
  const [domains, setDomains] = useState(demo ? INITIAL_DOMAINS : []);
  const [unmeasured, setUnmeasured] = useState(false);
  const [emptyDocs, setEmptyDocs] = useState(false);
  const [offline, setOffline] = useState(false);
  const [loadingSkeleton, setLoadingSkeleton] = useState(false);
  const [sessionExpired, setSessionExpired] = useState(false);
  const [chatScenario, setChatScenario] = useState("normal");
  const [generation, setGeneration] = useState(0);
  const [jobId, setJobId] = useState("");
  const [documentId, setDocumentId] = useState("");
  const [chatKB, setChatKB] = useState("");
  const [reportKB, setReportKB] = useState("");
  const [inventoryKB, setInventoryKB] = useState("");
  const [publications, setPublications] = useState<Record<string, boolean>>({});
  const [revisionTarget, setRevisionTarget] = useState("");
  const workspace = process.env.NEXT_PUBLIC_WORKSPACE || (demo ? "May An" : "Knowledge AI");
  const [demoGrants, setDemoGrants] = useState<Record<string, ReturnType<typeof demoSpaces>>>({});
  const kbs = demo ? (demoGrants[role] ?? demoSpaces(role)) : session?.kbs || [];
  const allowed: UserRole[] = demo ? [...roles] : allowedRoles(session);
  const current = allowed.includes(role) ? role : allowed.find((r) => r !== "Khách hàng") || "Khách hàng";

  function reset() {
    setChatKB("");
    setReportKB("");
    setInventoryKB("");
    setPublications({});
    setRevisionTarget("");
    setSession(null);
    setJobs([]);
    setDocumentId("");
    setJobId("");
    setRole("IT");
    setGeneration((g) => g + 1);
  }
  useEffect(() => {
    if (demo) return;
    let active = true;
    const refresh = () =>
      api<Session>("session")
        .then((s) => {
          if (active) {
            setSession(s);
            setError("");
          }
        })
        .catch((e) => {
          if (active) {
            reset();
            setError(e instanceof ApiError && e.status === 401 ? "" : message(e));
          }
        })
        .finally(() => {
          if (active) setChecking(false);
        });
    const expire = () => {
      reset();
      setError("Phiên làm việc đã hết hạn. Vui lòng đăng nhập lại.");
    };
    refresh();
    window.addEventListener("session-ended", expire);
    return () => {
      active = false;
      window.removeEventListener("session-ended", expire);
    };
  }, []);
  async function login(key: string) {
    setError("");
    setChecking(true);
    try {
      const user = await api<Session>("session", {
        method: "POST",
        headers: { "X-Requested-With": "documents" },
        body: JSON.stringify({ credential: key }),
      });
      setSession(user);
      const openingIT = path === "/it" || path.startsWith("/it/review/") || path === "/jobs";
      const manages = user.kbs.some((k) => k.can_manage);
      setRole(
        openingIT && manages
          ? "IT"
          : user.can_manage_access
            ? "IT"
            : user.admin
              ? "Admin"
              : manages
                ? "IT"
                : user.kbs.some((k) => k.can_read)
                  ? "Nhân viên"
                  : "Không quyền",
      );
      setGeneration((g) => g + 1);
    } catch (e) {
      setError(
        e instanceof ApiError && [401, 422].includes(e.status)
          ? "Mã đăng nhập không hợp lệ."
          : message(e),
      );
    } finally {
      setChecking(false);
    }
  }
  async function logout() {
    try {
      await api("session", { method: "DELETE" }, session?.csrf_token);
      reset();
      setError("");
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) reset();
      else setError("Chưa đăng xuất được. Kiểm tra kết nối và thử lại.");
    }
  }
  return {
    demoGrants,
    setDemoGrants,
    chatKB,
    setChatKB,
    reportKB,
    setReportKB,
    inventoryKB,
    setInventoryKB,
    publications,
    setPublications,
    revisionTarget,
    setRevisionTarget,
    role: current,
    setRole,
    allowed,
    workspace,
    session,
    checking,
    error,
    login,
    logout,
    generation,
    kbs,
    jobs,
    setJobs,
    docs,
    setDocs,
    domains,
    setDomains,
    jobId,
    setJobId,
    documentId,
    setDocumentId,
    unmeasured,
    setUnmeasured,
    emptyDocs,
    setEmptyDocs,
    offline,
    setOffline,
    loadingSkeleton,
    setLoadingSkeleton,
    sessionExpired,
    setSessionExpired,
    chatScenario,
    setChatScenario,
  };
}
const UxContext = createContext<ReturnType<typeof useWorkspace> | null>(null);
export function UxStateProvider({ children }: { children: ReactNode }) {
  return <UxContext.Provider value={useWorkspace()}>{children}</UxContext.Provider>;
}
export function useUxState() {
  const state = useContext(UxContext);
  if (!state) throw Error("Missing workspace");
  return state;
}
