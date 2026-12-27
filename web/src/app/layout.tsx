import type { Metadata } from "next";
import { Be_Vietnam_Pro } from "next/font/google";
import "./globals.css";
import { UxStateProvider } from "@/context/UxStateContext";
import { AppShell } from "@/components/AppShell";

const beVietnamPro = Be_Vietnam_Pro({
  subsets: ["vietnamese", "latin"],
  weight: ["400", "500", "600", "700"],
  display: "swap",
});

export const metadata: Metadata = {
  title: "Knowledge AI · Quản lý tri thức",
  description: "Hệ thống quản lý tri thức, rà soát công bố và trợ lý AI có căn cứ",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="vi" className={beVietnamPro.className}>
      <body className="antialiased">
        <UxStateProvider>
          <AppShell>{children}</AppShell>
        </UxStateProvider>
      </body>
    </html>
  );
}
