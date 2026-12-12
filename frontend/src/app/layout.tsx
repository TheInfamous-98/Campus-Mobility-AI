import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "CampusFlow AI — Campus Mobility & Route Intelligence",
  description:
    "Full-stack campus transport platform with live shuttle dispatch, guardrailed RAG + tool-calling AI, audit trail, and evaluation dashboard.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
