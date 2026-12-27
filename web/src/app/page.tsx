"use client";

import React from "react";
import { useUxState } from "@/context/UxStateContext";
import AdminPage from "./admin/page";
import ItDocumentsPage from "./it/page";
import ChatAssistantPage from "./chat/page";

export default function HomePage() {
  const { role } = useUxState();
  if (role === "Admin") return <AdminPage />;
  if (role === "Nhân viên" || role === "Khách hàng") return <ChatAssistantPage />;
  return <ItDocumentsPage />;
}
