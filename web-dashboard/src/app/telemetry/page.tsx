"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import {
  Activity,
  Zap,
  Gauge,
  Thermometer,
  Radio,
  ArrowLeft,
  RefreshCw,
  AlertTriangle,
  CheckCircle2,
  Sliders,
} from "lucide-react";

export default function TelemetryPage() {
  const [voltage, setVoltage] = useState(33.12);
  const [loadPct, setLoadPct] = useState(76.4);
  const [oilTemp, setOilTemp] = useState(54.2);
  const [freq, setFreq] = useState(50.02);
  const [current, setCurrent] = useState(142.8);
  const [powerFactor, setPowerFactor] = useState(0.96);

  // Simulate subtle real-time telemetry fluctuations
  useEffect(() => {
    const interval = setInterval(() => {
      setVoltage((v) => +(33.1 + (Math.random() * 0.08 - 0.04)).toFixed(2));
      setLoadPct((l) => +(76.0 + (Math.random() * 1.2 - 0.6)).toFixed(1));
      setOilTemp((t) => +(54.0 + (Math.random() * 0.4 - 0.2)).toFixed(1));
      setFreq((f) => +(50.0 + (Math.random() * 0.04 - 0.02)).toFixed(2));
      setCurrent((c) => +(142.0 + (Math.random() * 2.0 - 1.0)).toFixed(1));
    }, 2000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800/80">
        <div className="flex items-center gap-3">
          <Link
            href="/assets"
            className="p-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-400 hover:text-white hover:bg-slate-800 transition"
            title="Back to Asset Inventory"
          >
            <ArrowLeft className="w-4 h-4" />
          </Link>
          <div>
            <div className="flex items-center gap-2 text-xs font-bold text-emerald-400 uppercase tracking-wider mb-1">
              <Activity className="w-3.5 h-3.5" />
              <span>Real-Time SCADA Telemetry Stream</span>
            </div>
            <h1 className="text-2xl font-black text-white tracking-tight">
              Substation Telemetry & Sensor Mesh
            </h1>
            <p className="text-xs text-slate-400 mt-0.5">
              Live edge stream from ESP32 & PZEM-004T transducers across Cairo North 220kV feeders.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          <span className="flex items-center gap-1.5 text-xs font-mono text-emerald-400 bg-emerald-500/10 px-3.5 py-1.5 rounded-full border border-emerald-500/20">
            <Radio className="w-3.5 h-3.5 animate-pulse" /> 10 Hz Telemetry Live
          </span>
          <Link
            href="/assets"
            className="px-4 py-2 text-xs font-semibold rounded-xl bg-blue-600 hover:bg-blue-500 text-white shadow-md shadow-blue-500/20 transition"
          >
            View Inventory
          </Link>
        </div>
      </div>

      {/* Main KPI Sensor Grid */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3.5">
        {/* Voltage */}
        <div className="p-4 rounded-2xl bg-slate-950/70 border border-slate-800 space-y-1">
          <span className="text-xs text-slate-400 font-semibold flex items-center gap-1.5">
            <Gauge className="w-4 h-4 text-blue-400" /> Voltage (RMS)
          </span>
          <span className="text-2xl font-mono font-black text-white block">{voltage} kV</span>
          <span className="text-[10px] text-emerald-400 font-mono font-semibold">Normal (±0.4%)</span>
        </div>

        {/* Load Percentage */}
        <div className="p-4 rounded-2xl bg-slate-950/70 border border-slate-800 space-y-1">
          <span className="text-xs text-slate-400 font-semibold flex items-center gap-1.5">
            <Zap className="w-4 h-4 text-amber-400" /> Load Ratio
          </span>
          <span className="text-2xl font-mono font-black text-amber-400 block">{loadPct} %</span>
          <span className="text-[10px] text-slate-400 font-mono font-semibold">Rated 2500 kVA</span>
        </div>

        {/* Oil Temp */}
        <div className="p-4 rounded-2xl bg-slate-950/70 border border-slate-800 space-y-1">
          <span className="text-xs text-slate-400 font-semibold flex items-center gap-1.5">
            <Thermometer className="w-4 h-4 text-rose-400" /> Top Oil Temp
          </span>
          <span className="text-2xl font-mono font-black text-white block">{oilTemp} °C</span>
          <span className="text-[10px] text-emerald-400 font-mono font-semibold">Alarm limit: 85°C</span>
        </div>

        {/* Frequency */}
        <div className="p-4 rounded-2xl bg-slate-950/70 border border-slate-800 space-y-1">
          <span className="text-xs text-slate-400 font-semibold flex items-center gap-1.5">
            <Activity className="w-4 h-4 text-cyan-400" /> Frequency
          </span>
          <span className="text-2xl font-mono font-black text-cyan-400 block">{freq} Hz</span>
          <span className="text-[10px] text-emerald-400 font-mono font-semibold">Stable Sync</span>
        </div>

        {/* Current */}
        <div className="p-4 rounded-2xl bg-slate-950/70 border border-slate-800 space-y-1">
          <span className="text-xs text-slate-400 font-semibold flex items-center gap-1.5">
            <Sliders className="w-4 h-4 text-indigo-400" /> Line Current
          </span>
          <span className="text-2xl font-mono font-black text-white block">{current} A</span>
          <span className="text-[10px] text-emerald-400 font-mono font-semibold">Balanced Phase</span>
        </div>

        {/* Power Factor */}
        <div className="p-4 rounded-2xl bg-slate-950/70 border border-slate-800 space-y-1">
          <span className="text-xs text-slate-400 font-semibold flex items-center gap-1.5">
            <CheckCircle2 className="w-4 h-4 text-emerald-400" /> Power Factor
          </span>
          <span className="text-2xl font-mono font-black text-emerald-400 block">{powerFactor}</span>
          <span className="text-[10px] text-emerald-400 font-mono font-semibold">Optimal Cos φ</span>
        </div>
      </div>

      {/* Sensor Feeder Channel Detail */}
      <div className="p-6 rounded-2xl border border-slate-800 bg-slate-950/80 space-y-4">
        <div className="flex items-center justify-between border-b border-slate-800/80 pb-3">
          <div>
            <h3 className="text-sm font-bold text-white flex items-center gap-2">
              <Radio className="w-4 h-4 text-blue-400" />
              <span>Active MQTT Telemetry Topic</span>
            </h3>
            <p className="text-xs font-mono text-cyan-400 mt-1">
              grid/substations/1/feeders/1/assets/AST-TRF-001/telemetry
            </p>
          </div>
          <span className="text-xs text-slate-400 font-mono">QoS 1 · EMQX Broker</span>
        </div>

        {/* Stream Telemetry Log */}
        <div className="space-y-2 text-xs font-mono">
          <div className="p-3 rounded-xl bg-slate-900 border border-slate-800/80 flex items-center justify-between text-slate-300">
            <span className="text-emerald-400">[PUB-OK]</span>
            <span className="text-slate-400">AST-TRF-001</span>
            <span>voltage_kv: {voltage}</span>
            <span>current_a: {current}</span>
            <span>oil_temp_c: {oilTemp}</span>
            <span className="text-slate-500">Just now</span>
          </div>
          <div className="p-3 rounded-xl bg-slate-900 border border-slate-800/80 flex items-center justify-between text-slate-300">
            <span className="text-emerald-400">[PUB-OK]</span>
            <span className="text-slate-400">AST-SWT-002</span>
            <span>sf6_pressure_mpa: 0.61</span>
            <span>contact_status: CLOSED</span>
            <span>temp_c: 24.8</span>
            <span className="text-slate-500">2s ago</span>
          </div>
          <div className="p-3 rounded-xl bg-slate-900 border border-slate-800/80 flex items-center justify-between text-slate-300">
            <span className="text-emerald-400">[PUB-OK]</span>
            <span className="text-slate-400">AST-MTR-004</span>
            <span>active_power_kw: 1420.5</span>
            <span>reactive_power_kvar: 180.2</span>
            <span>freq_hz: {freq}</span>
            <span className="text-slate-500">4s ago</span>
          </div>
        </div>
      </div>
    </div>
  );
}
