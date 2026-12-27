import type { KB } from "./api";
import { INITIAL_KBS } from "./fixtures";

export function demoSpaces(role: string): KB[] {
  const ids =
    role === "IT"
      ? ["k01", "k02", "k03", "k04"]
      : role === "Admin"
        ? ["k01", "k02", "k03"]
        : role === "Nhân viên"
          ? ["k01", "k02"]
          : [];
  return INITIAL_KBS.filter((k) => ids.includes(k.id)).map((k) => ({
    kb_id: k.id,
    name: k.name,
    can_manage: role === "IT",
    can_read: role !== "Admin",
    can_history: true,
    groups: [],
  }));
}
