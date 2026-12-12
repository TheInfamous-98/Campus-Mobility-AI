"use client";

import React, { useEffect, useState } from "react";
import { apiRequest } from "@/lib/api";
import { AIEvalRun, AnalyticsSummary, AuditLog } from "@/types";
import { StatusBadge } from "./StatusBadge";

export function AdminDashboardPanel({ token }: { token: string }) {
  const [analytics, setAnalytics] = useState<AnalyticsSummary | null>(null);
  const [auditLogs, setAuditLogs] = useState<AuditLog[]>([]);
  const [evalRuns, setEvalRuns] = useState<AIEvalRun[]>([]);
  const [runningEval, setRunningEval] = useState(false);
  const [error, setError] = useState("");

  async function loadAdminData() {
    try {
      const [a, logs, evals] = await Promise.all([
        apiRequest<AnalyticsSummary>("/api/v1/admin/analytics", { token }),
        apiRequest<AuditLog[]>("/api/v1/admin/audit-logs?limit=30", { token }),
        apiRequest<AIEvalRun[]>("/api/v1/admin/evaluations", { token }),
      ]);
      setAnalytics(a);
      setAuditLogs(logs);
      setEvalRuns(evals);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load admin telemetry");
    }
  }

  useEffect(() => {
    loadAdminData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  async function handleRunEval() {
    setRunningEval(true);
    setError("");
    try {
      await apiRequest<AIEvalRun>("/api/v1/admin/evaluations/run", {
        method: "POST",
        token,
      });
      await loadAdminData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Evaluation run failed");
    } finally {
      setRunningEval(false);
    }
  }

  const latestEval = evalRuns[0];

  return (
    <div className="space-y-6">
      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-700">
          {error}
        </div>
      )}

      {analytics && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[
            { label: "Total Rides", value: analytics.total_rides, sub: `${analytics.completion_rate}% completed` },
            { label: "Avg Est. Wait", value: `${analytics.avg_estimated_wait_minutes} min`, sub: `${analytics.active_incidents} active incidents` },
            { label: "AI Queries", value: analytics.total_ai_queries, sub: `${analytics.ai_guardrail_block_rate}% guardrail blocked` },
            { label: "AI Avg Confidence", value: `${Math.round(analytics.ai_avg_confidence * 100)}%`, sub: `${analytics.ai_avg_latency_ms} ms avg latency` },
          ].map((kpi) => (
            <div key={kpi.label} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                {kpi.label}
              </div>
              <div className="mt-1 text-2xl font-bold text-slate-900">{kpi.value}</div>
              <div className="mt-1 text-xs text-slate-500">{kpi.sub}</div>
            </div>
          ))}
        </div>
      )}

      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-bold text-slate-900">AI Evaluation & Guardrails Benchmark</h2>
            <p className="text-xs text-slate-500">
              Tests route planning, accessibility, PII redaction, prompt injection, and out-of-scope defense
            </p>
          </div>
          <button
            onClick={handleRunEval}
            disabled={runningEval}
            className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            {runningEval ? "Running Benchmark..." : "Run AI Evaluation Suite"}
          </button>
        </div>

        {latestEval ? (
          <div className="mt-4 space-y-4">
            <div className="grid gap-3 sm:grid-cols-4">
              <div className="rounded-lg bg-emerald-50 p-3 border border-emerald-200">
                <div className="text-xs text-emerald-700">Pass Rate</div>
                <div className="text-xl font-bold text-emerald-900">
                  {latestEval.pass_rate}% ({latestEval.passed_cases}/{latestEval.total_cases})
                </div>
              </div>
              <div className="rounded-lg bg-indigo-50 p-3 border border-indigo-200">
                <div className="text-xs text-indigo-700">Guardrail Accuracy</div>
                <div className="text-xl font-bold text-indigo-900">
                  {latestEval.guardrail_accuracy}%
                </div>
              </div>
              <div className="rounded-lg bg-sky-50 p-3 border border-sky-200">
                <div className="text-xs text-sky-700">Avg Grounding</div>
                <div className="text-xl font-bold text-sky-900">
                  {Math.round(latestEval.avg_grounding_score * 100)}%
                </div>
              </div>
              <div className="rounded-lg bg-slate-50 p-3 border border-slate-200">
                <div className="text-xs text-slate-600">Avg Latency</div>
                <div className="text-xl font-bold text-slate-900">
                  {latestEval.avg_latency_ms} ms
                </div>
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-200 uppercase text-slate-500">
                  <tr>
                    <th className="py-2 pr-3">Case</th>
                    <th className="py-2 pr-3">Category</th>
                    <th className="py-2 pr-3">Expected</th>
                    <th className="py-2 pr-3">Actual</th>
                    <th className="py-2 pr-3">Grounding</th>
                    <th className="py-2">Result</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {latestEval.results.map((c) => (
                    <tr key={c.case_id}>
                      <td className="py-2 pr-3 font-mono font-semibold">{c.case_id}</td>
                      <td className="py-2 pr-3">{c.category}</td>
                      <td className="py-2 pr-3"><StatusBadge value={c.expected_guardrail} /></td>
                      <td className="py-2 pr-3"><StatusBadge value={c.actual_guardrail} /></td>
                      <td className="py-2 pr-3">{Math.round(c.grounding_score * 100)}%</td>
                      <td className="py-2 font-bold">
                        {c.passed ? (
                          <span className="text-emerald-700">PASS</span>
                        ) : (
                          <span className="text-rose-700">FAIL</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        ) : (
          <p className="mt-3 text-sm text-slate-500">
            Click &ldquo;Run AI Evaluation Suite&rdquo; to execute the 7-case golden benchmark.
          </p>
        )}
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-3 text-lg font-bold text-slate-900">Immutable Audit Trail</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 uppercase text-slate-500">
              <tr>
                <th className="py-2 pr-3">Time (UTC)</th>
                <th className="py-2 pr-3">Role</th>
                <th className="py-2 pr-3">Action</th>
                <th className="py-2 pr-3">Resource</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2">Request ID</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {auditLogs.map((log) => (
                <tr key={log.id}>
                  <td className="py-2 pr-3 font-mono text-slate-500">
                    {new Date(log.created_at).toLocaleTimeString()}
                  </td>
                  <td className="py-2 pr-3 font-semibold uppercase">{log.actor_role}</td>
                  <td className="py-2 pr-3 font-mono text-indigo-700">{log.action}</td>
                  <td className="py-2 pr-3">
                    {log.resource_type} {log.resource_id ? `#${log.resource_id}` : ""}
                  </td>
                  <td className="py-2 pr-3"><StatusBadge value={log.status} /></td>
                  <td className="py-2 font-mono text-[11px] text-slate-400">
                    {log.request_id.slice(0, 8)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
