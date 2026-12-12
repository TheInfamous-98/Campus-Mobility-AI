"use client";

import React from "react";
import { User } from "@/types";

interface NavbarProps {
  user: User | null;
  activeTab: string;
  onTabChange: (tab: string) => void;
  onLogout: () => void;
}

export function Navbar({ user, activeTab, onTabChange, onLogout }: NavbarProps) {
  const tabs = [
    { id: "routes", label: "Live Routes & AI Advisor" },
    { id: "rides", label: user?.role === "driver" ? "Driver Dispatch" : "My Rides" },
  ];
  if (user?.role === "admin") {
    tabs.push({ id: "admin", label: "Admin, Audit & AI Eval" });
  }

  return (
    <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-3 sm:px-6">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-600 font-bold text-white shadow-sm">
            CF
          </div>
          <div>
            <h1 className="text-base font-bold text-slate-900">CampusFlow AI</h1>
            <p className="text-xs text-slate-500">Campus Mobility & Route Intelligence</p>
          </div>
        </div>

        {user && (
          <nav className="flex flex-wrap items-center gap-2">
            {tabs.map((tab) => (
              <button
                key={tab.id}
                onClick={() => onTabChange(tab.id)}
                className={`rounded-lg px-3 py-1.5 text-sm font-medium transition ${
                  activeTab === tab.id
                    ? "bg-indigo-600 text-white shadow-sm"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`}
              >
                {tab.label}
              </button>
            ))}
          </nav>
        )}

        {user && (
          <div className="flex items-center gap-3">
            <div className="text-right">
              <div className="text-sm font-semibold text-slate-800">{user.full_name}</div>
              <div className="text-xs uppercase tracking-wider text-indigo-600 font-medium">
                {user.role}
              </div>
            </div>
            <button
              onClick={onLogout}
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
            >
              Sign out
            </button>
          </div>
        )}
      </div>
    </header>
  );
}
