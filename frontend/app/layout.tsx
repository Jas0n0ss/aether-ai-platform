import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Aether AI Platform",
  description: "Aether platform diagnostics",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-slate-50 text-slate-950 dark:bg-slate-950 dark:text-slate-50">
        {children}
      </body>
    </html>
  );
}
