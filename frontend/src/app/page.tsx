"use client";

import React, { useEffect, useState } from "react";
import { apiRequest } from "@/lib/api";
import {
  AIRecommendedAction,
  Incident,
  RideRequest,
  RouteItem,
  Stop,
  TokenResponse,
  User,
} from "@/types";
import { AdminDashboardPanel } from "@/components/AdminDashboardPanel";
import { AiAdvisorPanel } from "@/components/AiAdvisorPanel";
import { Navbar } from "@/components/Navbar";
import { RideWorkflowPanel } from "@/components/RideWorkflowPanel";
import { RouteMapCard } from "@/components/RouteMapCard";

export default function HomePage() {
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<User | null>(null);
  const [activeTab, setActiveTab] = useState("routes");

  // Auth form
  const [isRegister, setIsRegister] = useState(false);
  const [email, setEmail] = useState("student@campus.edu");
  const [password, setPassword] = useState("Student@123");
  const [fullName, setFullName] = useState("");
  const [authError, setAuthError] = useState("");
  const [authLoading, setAuthLoading] = useState(false);

  // Domain state
  const [routes, setRoutes] = useState<RouteItem[]>([]);
  const [stops, setStops] = useState<Stop[]>([]);
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [rides, setRides] = useState<RideRequest[]>([]);

  async function loadMobilityData(activeToken: string | null) {
    const [r, s, inc] = await Promise.all([
      apiRequest<RouteItem[]>("/api/v1/mobility/routes"),
      apiRequest<Stop[]>("/api/v1/mobility/stops"),
      apiRequest<Incident[]>("/api/v1/incidents"),
    ]);
    setRoutes(r);
    setStops(s);
    setIncidents(inc);
    if (activeToken) {
      const rideList = await apiRequest<RideRequest[]>("/api/v1/rides", {
        token: activeToken,
      });
      setRides(rideList);
    }
  }

  useEffect(() => {
    const savedToken = localStorage.getItem("campusflow_token");
    const savedUser = localStorage.getItem("campusflow_user");
    if (savedToken && savedUser) {
      setToken(savedToken);
      setUser(JSON.parse(savedUser));
      loadMobilityData(savedToken).catch(() => {});
    } else {
      loadMobilityData(null).catch(() => {});
    }
  }, []);

  async function handleAuthSubmit(e: React.FormEvent) {
    e.preventDefault();
    setAuthError("");
    setAuthLoading(true);
    try {
      const endpoint = isRegister ? "/api/v1/auth/register" : "/api/v1/auth/login";
      const body = isRegister
        ? { email, password, full_name: fullName, role: "student" }
        : { email, password };
      const res = await apiRequest<TokenResponse>(endpoint, { method: "POST", body });
      setToken(res.access_token);
      setUser(res.user);
      localStorage.setItem("campusflow_token", res.access_token);
      localStorage.setItem("campusflow_user", JSON.stringify(res.user));
      await loadMobilityData(res.access_token);
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setAuthLoading(false);
    }
  }

  function fillDemo(demoEmail: string, demoPass: string) {
    setIsRegister(false);
    setEmail(demoEmail);
    setPassword(demoPass);
  }

  function handleLogout() {
    setToken(null);
    setUser(null);
    setRides([]);
    setActiveTab("routes");
    localStorage.removeItem("campusflow_token");
    localStorage.removeItem("campusflow_user");
  }

  async function handleQuickBook(action: AIRecommendedAction) {
    if (!token || !action.origin_stop_id || !action.destination_stop_id) return;
    await apiRequest("/api/v1/rides", {
      method: "POST",
      token,
      body: {
        origin_stop_id: action.origin_stop_id,
        destination_stop_id: action.destination_stop_id,
        requires_wheelchair: action.requires_wheelchair,
        notes: `Booked via AI Advisor (${action.route_code || "On-Demand"})`,
      },
    });
    await loadMobilityData(token);
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <Navbar
        user={user}
        activeTab={activeTab}
        onTabChange={setActiveTab}
        onLogout={handleLogout}
      />

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        {!user || !token ? (
          <div className="mx-auto grid max-w-5xl gap-8 lg:grid-cols-2 lg:items-center py-6">
            <div className="space-y-4">
              <span className="inline-flex rounded-full bg-indigo-100 px-3 py-1 text-xs font-semibold text-indigo-800">
                Full-Stack Applied-AI Platform
              </span>
              <h2 className="text-3xl font-extrabold tracking-tight text-slate-900">
                Smart Campus Mobility & Explainable Route Intelligence
              </h2>
              <p className="text-sm leading-relaxed text-slate-600">
                Book campus shuttles with asynchronous dispatch, query live routes and accessibility
                policies via a guardrailed RAG + tool-calling AI engine, and monitor quality with
                automated evaluation benchmarks and immutable audit logs.
              </p>

              <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
                <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">
                  Quick Demo Accounts (Click to Autofill)
                </h3>
                <div className="mt-2.5 flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => fillDemo("student@campus.edu", "Student@123")}
                    className="rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-semibold text-indigo-800 hover:bg-indigo-100"
                  >
                    Student Demo
                  </button>
                  <button
                    type="button"
                    onClick={() => fillDemo("driver@campus.edu", "Driver@123")}
                    className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-1.5 text-xs font-semibold text-amber-800 hover:bg-amber-100"
                  >
                    Driver Demo
                  </button>
                  <button
                    type="button"
                    onClick={() => fillDemo("admin@campus.edu", "Admin@123")}
                    className="rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-xs font-semibold text-emerald-800 hover:bg-emerald-100"
                  >
                    Admin / Mentor Demo
                  </button>
                </div>
              </div>
            </div>

            <form
              onSubmit={handleAuthSubmit}
              className="rounded-2xl border border-slate-200 bg-white p-6 shadow-md space-y-4"
            >
              <h3 className="text-xl font-bold text-slate-900">
                {isRegister ? "Create Student Account" : "Sign in to CampusFlow AI"}
              </h3>

              {authError && (
                <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-700">
                  {authError}
                </div>
              )}

              {isRegister && (
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Full Name</label>
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Priya Menon"
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
              )}

              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Campus Email</label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Password</label>
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>

              <button
                type="submit"
                disabled={authLoading}
                className="w-full rounded-lg bg-indigo-600 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
              >
                {authLoading ? "Please wait..." : isRegister ? "Register" : "Sign In"}
              </button>

              <button
                type="button"
                onClick={() => setIsRegister(!isRegister)}
                className="w-full text-center text-xs font-medium text-indigo-600 hover:underline"
              >
                {isRegister
                  ? "Already have an account? Sign in"
                  : "New student? Create an account"}
              </button>
            </form>
          </div>
        ) : (
          <div className="space-y-6">
            {activeTab === "routes" && (
              <>
                <RouteMapCard routes={routes} incidents={incidents} />
                <AiAdvisorPanel token={token} onQuickBook={handleQuickBook} />
              </>
            )}

            {activeTab === "rides" && (
              <RideWorkflowPanel
                token={token}
                user={user}
                stops={stops}
                routes={routes}
                rides={rides}
                onRefresh={() => loadMobilityData(token)}
              />
            )}

            {activeTab === "admin" && user.role === "admin" && (
              <AdminDashboardPanel token={token} />
            )}
          </div>
        )}
      </main>
    </div>
  );
}
