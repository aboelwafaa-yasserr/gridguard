"use client";

import React from "react";
import Link from "next/link";
import { Radio, ArrowLeft, MapPin, Zap, ShieldCheck } from "lucide-react";

export default function StationsPage() {
  const stations = [
    {
      id: "SUB-CAI-01",
      name: "Cairo North Primary Substation",
      voltage: "220 kV",
      assetsCount: 524,
      status: "Operational",
      location: "30.0444° N, 31.2357° E",
      transformers: 4,
      feeders: 8,
    },
    {
      id: "SUB-ALX-02",
      name: "Alexandria Industrial Substation",
      voltage: "132 kV",
      assetsCount: 312,
      status: "Operational",
      location: "31.2001° N, 29.9187° E",
      transformers: 3,
      feeders: 6,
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
            <div className="flex items-center gap-2 text-xs font-bold text-blue-400 uppercase tracking-wider mb-1">
              <Radio className="w-3.5 h-3.5" />
              <span>GridGuard Substation Topology</span>
            </div>
            <h1 className="text-2xl font-black text-white tracking-tight">Regional Substations & Zones</h1>
            <p className="text-xs text-slate-400 mt-0.5">PostGIS spatial zone scoping and transformer bay clusters.</p>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {stations.map((st) => (
          <div key={st.id} className="p-6 rounded-2xl border border-slate-800 bg-slate-950/80 space-y-4">
            <div className="flex items-center justify-between">
              <span className="px-3 py-1 rounded-full text-xs font-mono font-bold bg-blue-500/10 text-blue-400 border border-blue-500/20">
                {st.id}
              </span>
              <span className="text-xs font-semibold text-emerald-400 flex items-center gap-1.5">
                <ShieldCheck className="w-3.5 h-3.5" /> {st.status}
              </span>
            </div>
            <div>
              <h3 className="text-lg font-bold text-white">{st.name}</h3>
              <p className="text-xs text-slate-400 mt-1 flex items-center gap-1.5">
                <MapPin className="w-3.5 h-3.5 text-rose-500" /> {st.location}
              </p>
            </div>
            <div className="grid grid-cols-3 gap-3 pt-2 text-xs border-t border-slate-800/80">
              <div className="p-2.5 rounded-xl bg-slate-900">
                <span className="text-[10px] text-slate-400 block">Voltage</span>
                <span className="font-bold text-white">{st.voltage}</span>
              </div>
              <div className="p-2.5 rounded-xl bg-slate-900">
                <span className="text-[10px] text-slate-400 block">Transformers</span>
                <span className="font-bold text-white">{st.transformers} Units</span>
              </div>
              <div className="p-2.5 rounded-xl bg-slate-900">
                <span className="text-[10px] text-slate-400 block">Total Assets</span>
                <span className="font-bold text-blue-400">{st.assetsCount}</span>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
