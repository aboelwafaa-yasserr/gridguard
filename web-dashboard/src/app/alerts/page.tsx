"use client";

import React from "react";
import Link from "next/link";
import { AlertTriangle, ArrowLeft, CheckCircle2, Clock, ShieldAlert } from "lucide-react";

export default function AlertsPage() {
  const alerts = [
    {
      id: "ALT-091",
      severity: "CRITICAL",
      asset: "AST-SWT-010 (SF6 Gas Switchgear)",
      substation: "Cairo North 220kV",
      message: "SF6 density dropped to 0.44 MPa below safety lockout threshold.",
      time: "12 mins ago",
    },
    {
      id: "ALT-088",
      severity: "WARNING",
      asset: "AST-TRF-002 (Siemens Auxiliary Transformer)",
      substation: "Cairo North 220kV",
      message: "Top oil temperature reached 78°C under 92% sustained load.",
      time: "45 mins ago",
    },
    {
      id: "ALT-079",
      severity: "INFO",
      asset: "AST-TRF-001 (ABB Resibloc Transformer)",
      substation: "Cairo North 220kV",
      message: "Scheduled oil BDV dielectric breakdown voltage test passed (65 kV).",
      time: "2 hours ago",
    },
  ];

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      <div className="flex items-center justify-between pb-4 border-b border-slate-800/80">
        <div className="flex items-center gap-3">
          <Link
            href="/assets"
            className="p-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-400 hover:text-white transition"
          >
            <ArrowLeft className="w-4 h-4" />
          </Link>
          <div>
            <div className="flex items-center gap-2 text-xs font-bold text-rose-400 uppercase tracking-wider mb-1">
              <ShieldAlert className="w-3.5 h-3.5" />
              <span>GridGuard SCADA Alert Management</span>
            </div>
            <h1 className="text-2xl font-black text-white tracking-tight">Active Critical & Warning Alerts</h1>
            <p className="text-xs text-slate-400 mt-0.5">Automated telemetry threshold triggers & field technician dispatch alerts.</p>
          </div>
        </div>
      </div>

      <div className="space-y-3">
        {alerts.map((alt) => (
          <div
            key={alt.id}
            className={`p-5 rounded-2xl border flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 ${
              alt.severity === "CRITICAL"
                ? "bg-rose-950/20 border-rose-800/50"
                : alt.severity === "WARNING"
                ? "bg-amber-950/20 border-amber-800/50"
                : "bg-slate-950/80 border-slate-800"
            }`}
          >
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <span
                  className={`px-2.5 py-0.5 rounded text-[10px] font-bold font-mono ${
                    alt.severity === "CRITICAL"
                      ? "bg-rose-500/20 text-rose-400 border border-rose-500/30 animate-pulse"
                      : alt.severity === "WARNING"
                      ? "bg-amber-500/20 text-amber-400 border border-amber-500/30"
                      : "bg-blue-500/20 text-blue-400 border border-blue-500/30"
                  }`}
                >
                  {alt.severity}
                </span>
                <span className="text-xs font-mono text-slate-400">{alt.id}</span>
                <span className="text-xs text-slate-500">·</span>
                <span className="text-xs text-slate-400">{alt.substation}</span>
              </div>
              <h3 className="text-sm font-bold text-white">{alt.asset}</h3>
              <p className="text-xs text-slate-300">{alt.message}</p>
            </div>

            <div className="flex items-center gap-3 shrink-0">
              <span className="text-xs font-mono text-slate-400 flex items-center gap-1">
                <Clock className="w-3.5 h-3.5" /> {alt.time}
              </span>
              <button
                onClick={() => alert(`Dispatching field maintenance team for ${alt.asset}...`)}
                className="px-3.5 py-1.5 rounded-xl bg-slate-900 border border-slate-700 hover:bg-slate-800 text-white text-xs font-semibold transition"
              >
                Dispatch Team
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
