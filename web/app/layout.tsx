import type { Metadata } from "next";
import "./globals.css";
import { QueryProvider } from "@/components/query-provider";

export const metadata: Metadata = {
  title: "EdgeGate — Hybrid AI Routing Simulator & Tool-Calling Eval Harness",
  description:
    "Stress-test small quantized models (0.5B–4B) against cloud fallbacks on exact JSON tool contracts before production.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-slate-50 text-slate-900 antialiased">
        <QueryProvider>{children}</QueryProvider>
      </body>
    </html>
  );
}
