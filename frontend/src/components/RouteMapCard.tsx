"use client";

import React from "react";
import { Incident, RouteItem } from "@/types";
import { StatusBadge } from "./StatusBadge";

interface RouteMapCardProps {
  routes: RouteItem[];
  incidents: Incident[];
}

export function RouteMapCard({ routes, incidents }: RouteMapCardProps) {
  return (
    <div className="space-y-4">
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 className="text-lg font-bold text-slate-900">Live Campus Shuttle Routes</h2>
            <p className="text-xs text-slate-500">
              Real-time headways, stop sequences, wheelchair access, and active delays
            </p>
          </div>
          <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700">
            {routes.length} Active Routes
          </span>
        </div>

        <div className="grid gap-4 md:grid-cols-3">
          {routes.map((route) => (
            <div
              key={route.id}
              className="flex flex-col justify-between rounded-lg border border-slate-200 bg-slate-50/70 p-4"
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span className="rounded-md bg-indigo-600 px-2.5 py-0.5 text-xs font-bold text-white">
                    {route.code}
                  </span>
                  <div className="flex items-center gap-1.5">
                    {route.wheelchair_accessible && (
                      <span className="rounded bg-teal-100 px-2 py-0.5 text-[11px] font-semibold text-teal-800">
                        Wheelchair
                      </span>
                    )}
                    {route.active_delay_minutes > 0 ? (
                      <span className="rounded bg-amber-100 px-2 py-0.5 text-[11px] font-semibold text-amber-800">
                        +{route.active_delay_minutes}m delay
                      </span>
                    ) : (
                      <span className="rounded bg-emerald-100 px-2 py-0.5 text-[11px] font-semibold text-emerald-800">
                        On time
                      </span>
                    )}
                  </div>
                </div>

                <h3 className="mt-2 font-semibold text-slate-900">{route.name}</h3>
                <p className="mt-1 text-xs text-slate-600">{route.description}</p>

                <div className="mt-3 flex flex-wrap items-center gap-1.5 text-xs">
                  {route.stops.map((rs, idx) => (
                    <React.Fragment key={rs.stop.id}>
                      <span className="rounded bg-white px-2 py-0.5 font-medium text-slate-700 border border-slate-200">
                        {rs.stop.name}
                      </span>
                      {idx < route.stops.length - 1 && (
                        <span className="text-slate-400">→</span>
                      )}
                    </React.Fragment>
                  ))}
                </div>
              </div>

              <div className="mt-4 flex items-center justify-between border-t border-slate-200 pt-2.5 text-xs text-slate-500">
                <span>Every {route.headway_minutes} min</span>
                <span>
                  Shuttles: {route.shuttles.map((s) => s.vehicle_code).join(", ") || "Pool"}
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>

      {incidents.length > 0 && (
        <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-4">
          <h3 className="text-sm font-bold text-amber-900">Active Campus Transit Advisories</h3>
          <div className="mt-2 space-y-2">
            {incidents.map((inc) => (
              <div
                key={inc.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-white p-3 border border-amber-200/80"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <StatusBadge value={inc.severity} />
                    <span className="text-sm font-semibold text-slate-900">{inc.title}</span>
                  </div>
                  <p className="mt-1 text-xs text-slate-600">{inc.description}</p>
                </div>
                <span className="text-xs font-semibold text-amber-800">
                  Est. delay: +{inc.delay_minutes} min
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
