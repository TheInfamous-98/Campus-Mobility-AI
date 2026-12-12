"use client";

import React from "react";

const COLOR_MAP: Record<string, string> = {
  passed: "bg-emerald-100 text-emerald-800 border-emerald-200",
  sanitized: "bg-amber-100 text-amber-800 border-amber-200",
  blocked_injection: "bg-rose-100 text-rose-800 border-rose-200",
  blocked_out_of_scope: "bg-rose-100 text-rose-800 border-rose-200",
  pending: "bg-slate-100 text-slate-700 border-slate-200",
  assigned: "bg-blue-100 text-blue-800 border-blue-200",
  in_progress: "bg-indigo-100 text-indigo-800 border-indigo-200",
  completed: "bg-emerald-100 text-emerald-800 border-emerald-200",
  cancelled: "bg-slate-100 text-slate-500 border-slate-200",
  low: "bg-sky-100 text-sky-800 border-sky-200",
  medium: "bg-amber-100 text-amber-800 border-amber-200",
  high: "bg-rose-100 text-rose-800 border-rose-200",
};

export function StatusBadge({ value }: { value: string }) {
  const cls = COLOR_MAP[value] || "bg-slate-100 text-slate-700 border-slate-200";
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${cls}`}>
      {value.replace(/_/g, " ")}
    </span>
  );
}
