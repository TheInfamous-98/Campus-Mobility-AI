"use client";

import React, { useState } from "react";
import { apiRequest } from "@/lib/api";
import { RideRequest, RouteItem, Stop, User } from "@/types";
import { StatusBadge } from "./StatusBadge";

interface RideWorkflowPanelProps {
  token: string;
  user: User;
  stops: Stop[];
  routes: RouteItem[];
  rides: RideRequest[];
  onRefresh: () => Promise<void>;
}

export function RideWorkflowPanel({
  token,
  user,
  stops,
  routes,
  rides,
  onRefresh,
}: RideWorkflowPanelProps) {
  const [originId, setOriginId] = useState<number>(stops[0]?.id || 1);
  const [destId, setDestId] = useState<number>(stops[1]?.id || 2);
  const [wheelchair, setWheelchair] = useState(false);
  const [notes, setNotes] = useState("");
  const [feedback, setFeedback] = useState("");

  // Driver incident form
  const [incRouteId, setIncRouteId] = useState<string>("");
  const [incSeverity, setIncSeverity] = useState<"low" | "medium" | "high">("medium");
  const [incTitle, setIncTitle] = useState("");
  const [incDesc, setIncDesc] = useState("");
  const [incDelay, setIncDelay] = useState(5);

  async function handleCreateRide(e: React.FormEvent) {
    e.preventDefault();
    setFeedback("");
    try {
      await apiRequest("/api/v1/rides", {
        method: "POST",
        token,
        body: {
          origin_stop_id: Number(originId),
          destination_stop_id: Number(destId),
          requires_wheelchair: wheelchair,
          notes,
        },
      });
      setNotes("");
      setFeedback("Ride requested! Async dispatch matched your shuttle.");
      await onRefresh();
    } catch (err) {
      setFeedback(err instanceof Error ? err.message : "Could not request ride");
    }
  }

  async function handleStatusUpdate(rideId: number, status: string) {
    try {
      await apiRequest(`/api/v1/rides/${rideId}/status`, {
        method: "PATCH",
        token,
        body: { status },
      });
      await onRefresh();
    } catch (err) {
      setFeedback(err instanceof Error ? err.message : "Failed to update status");
    }
  }

  async function handleReportIncident(e: React.FormEvent) {
    e.preventDefault();
    try {
      await apiRequest("/api/v1/incidents", {
        method: "POST",
        token,
        body: {
          route_id: incRouteId ? Number(incRouteId) : null,
          severity: incSeverity,
          title: incTitle,
          description: incDesc,
          delay_minutes: Number(incDelay),
        },
      });
      setIncTitle("");
      setIncDesc("");
      setFeedback("Incident reported and queued for live RAG indexing.");
      await onRefresh();
    } catch (err) {
      setFeedback(err instanceof Error ? err.message : "Failed to report incident");
    }
  }

  return (
    <div className="space-y-6">
      {feedback && (
        <div className="rounded-lg border border-indigo-200 bg-indigo-50 px-4 py-2.5 text-sm text-indigo-800">
          {feedback}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <form
          onSubmit={handleCreateRide}
          className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4"
        >
          <h2 className="text-lg font-bold text-slate-900">Request Campus Shuttle Ride</h2>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">
                Origin Stop
              </label>
              <select
                value={originId}
                onChange={(e) => setOriginId(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                {stops.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name} ({s.code})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">
                Destination Stop
              </label>
              <select
                value={destId}
                onChange={(e) => setDestId(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                {stops.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name} ({s.code})
                  </option>
                ))}
              </select>
            </div>
          </div>

          <input
            type="text"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Optional pickup notes (e.g., waiting at north ramp)"
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />

          <label className="flex items-center gap-2 text-sm text-slate-700">
            <input
              type="checkbox"
              checked={wheelchair}
              onChange={(e) => setWheelchair(e.target.checked)}
              className="h-4 w-4 rounded border-slate-300 text-indigo-600"
            />
            Require wheelchair-accessible shuttle
          </label>

          <button
            type="submit"
            className="w-full rounded-lg bg-indigo-600 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700"
          >
            Submit Ride Request
          </button>
        </form>

        {(user.role === "driver" || user.role === "admin") && (
          <form
            onSubmit={handleReportIncident}
            className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-3"
          >
            <h2 className="text-lg font-bold text-slate-900">Report Live Route Incident</h2>
            <div className="grid gap-3 sm:grid-cols-3">
              <select
                value={incRouteId}
                onChange={(e) => setIncRouteId(e.target.value)}
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="">Campus-Wide</option>
                {routes.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.code} — {r.name}
                  </option>
                ))}
              </select>
              <select
                value={incSeverity}
                onChange={(e) => setIncSeverity(e.target.value as "low" | "medium" | "high")}
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
              </select>
              <input
                type="number"
                min={0}
                max={120}
                value={incDelay}
                onChange={(e) => setIncDelay(Number(e.target.value))}
                placeholder="Delay (min)"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <input
              type="text"
              required
              value={incTitle}
              onChange={(e) => setIncTitle(e.target.value)}
              placeholder="Incident headline (e.g., Rain congestion at Main Gate)"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <textarea
              required
              rows={2}
              value={incDesc}
              onChange={(e) => setIncDesc(e.target.value)}
              placeholder="Details for riders and AI route advisor..."
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <button
              type="submit"
              className="w-full rounded-lg bg-amber-600 py-2 text-sm font-semibold text-white hover:bg-amber-700"
            >
              Publish Advisory & Index for AI
            </button>
          </form>
        )}
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-lg font-bold text-slate-900">
            {user.role === "student" ? "My Ride Requests" : "Live Campus Dispatch Queue"}
          </h2>
          <button
            onClick={onRefresh}
            className="rounded-lg border border-slate-300 px-3 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            Refresh
          </button>
        </div>

        {rides.length === 0 ? (
          <p className="text-sm text-slate-500">No ride requests yet. Submit one above to test async dispatch.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="py-2 pr-3">ID</th>
                  <th className="py-2 pr-3">Trip</th>
                  <th className="py-2 pr-3">Assigned</th>
                  <th className="py-2 pr-3">ETA</th>
                  <th className="py-2 pr-3">Status</th>
                  <th className="py-2 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {rides.map((r) => (
                  <tr key={r.id}>
                    <td className="py-2.5 pr-3 font-mono text-xs">#{r.id}</td>
                    <td className="py-2.5 pr-3">
                      <div className="font-medium text-slate-900">
                        {r.origin_stop.name} → {r.destination_stop.name}
                      </div>
                      {r.requires_wheelchair && (
                        <span className="text-xs font-semibold text-teal-700">
                          Wheelchair accessible required
                        </span>
                      )}
                    </td>
                    <td className="py-2.5 pr-3 text-xs text-slate-700">
                      {r.assigned_route_code ? `Route ${r.assigned_route_code}` : "Matching..."}
                      {r.assigned_shuttle_code ? ` (${r.assigned_shuttle_code})` : ""}
                    </td>
                    <td className="py-2.5 pr-3 text-xs">
                      {r.estimated_wait_minutes !== null ? `${r.estimated_wait_minutes} min` : "—"}
                    </td>
                    <td className="py-2.5 pr-3">
                      <StatusBadge value={r.status} />
                    </td>
                    <td className="py-2.5 text-right space-x-1.5">
                      {user.role !== "student" && r.status === "assigned" && (
                        <button
                          onClick={() => handleStatusUpdate(r.id, "in_progress")}
                          className="rounded bg-indigo-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-indigo-700"
                        >
                          Start
                        </button>
                      )}
                      {user.role !== "student" && r.status === "in_progress" && (
                        <button
                          onClick={() => handleStatusUpdate(r.id, "completed")}
                          className="rounded bg-emerald-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-emerald-700"
                        >
                          Complete
                        </button>
                      )}
                      {(r.status === "pending" || r.status === "assigned") && (
                        <button
                          onClick={() => handleStatusUpdate(r.id, "cancelled")}
                          className="rounded border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-600 hover:bg-slate-100"
                        >
                          Cancel
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
