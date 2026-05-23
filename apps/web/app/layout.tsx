import type { Metadata } from "next";
import type { ReactNode } from "react";

import { AppNav } from "@/components/app-nav";
import { QueryProvider } from "@/components/query-provider";

import "./globals.css";

export const metadata: Metadata = {
  title: "Career Signal OS",
  description: "Local-first career signal discovery, opportunity review, and application tracking"
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <QueryProvider>
          <div className="app-shell">
            <AppNav />
            <main className="app-main">{children}</main>
          </div>
        </QueryProvider>
      </body>
    </html>
  );
}
