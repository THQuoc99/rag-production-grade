import type { Session } from "./api";
export const roles = ["Admin", "IT", "Khách hàng", "Nhân viên", "Không quyền"] as const;
export type UserRole = (typeof roles)[number];
export const ROLE_HOME: Record<UserRole, string> = {
  Admin: "/admin",
  IT: "/it",
  "Khách hàng": "/chat",
  "Nhân viên": "/chat",
  "Không quyền": "/",
};
export const roleLabels: Record<UserRole, string> = {
  Admin: "Quản trị vận hành",
  IT: "Quản trị IT doanh nghiệp",
  "Khách hàng": "Khách hàng",
  "Nhân viên": "Nhân viên",
  "Không quyền": "Chưa cấp quyền",
};
export function allowedRoles(session: Session | null): UserRole[] {
  const kbs = session?.kbs || [];
  return roles.filter(
    (r) =>
      r === "Khách hàng" ||
      (r === "Admin" && session?.admin) ||
      (r === "IT" && (session?.can_manage_access || kbs.some((k) => k.can_manage))) ||
      (r === "Nhân viên" && kbs.some((k) => k.can_read)) ||
      (r === "Không quyền" &&
        !!session &&
        !session.admin &&
        !session.can_manage_access &&
        !kbs.some((k) => k.can_read || k.can_manage)),
  );
}
