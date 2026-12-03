"use client";

import React, { useState, useEffect, useRef } from "react";
import {
  Play,
  Pause,
  RotateCcw,
  Radio,
  Lock,
  Sparkles,
  MapPin,
  CheckCircle2,
  AlertTriangle,
  Zap,
  Activity,
  Smartphone,
  Cpu,
  ShieldCheck,
  FileText,
  Clock,
  ArrowRight,
  ChevronRight,
} from "lucide-react";

interface Scene {
  id: number;
  timeRange: string;
  duration: number; // 8 seconds
  tag: string;
  title: string;
  headline: string;
  status: string;
  statusColor: string;
}

const TOTAL_DURATION = 40; // 40 seconds total
const SCENE_DURATION = 8; // 8 seconds per scene

const SCENES: Scene[] = [
  {
    id: 0,
    timeRange: "00:00 - 00:08",
    duration: 8,
    tag: "Stage 01 · IoT Ingestion",
    title: "Switchyard Sensor Stream",
    headline: "ESP32 Sensors Stream Telemetry over MQTT TLS 1.3 (Port 8883)",
    status: "Telemetry Ingestion Live",
    statusColor: "text-emerald-400 bg-emerald-500/10 border-emerald-500/30",
  },
  {
    id: 1,
    timeRange: "00:08 - 00:16",
    duration: 8,
    tag: "Stage 02 · Zero-Trust Security",
    title: "Substation Tenant Scoping",
    headline: "Middleware Blocks Cross-Tenant Probing (OWASP API1:2023 BOLA)",
    status: "Tenant Isolation Active (< 0.1ms)",
    statusColor: "text-blue-400 bg-blue-500/10 border-blue-500/30",
  },
  {
    id: 2,
    timeRange: "00:16 - 00:24",
    duration: 8,
    tag: "Stage 03 · AI Triage & RAG",
    title: "CatBoost & Vector RAG",
    headline: "Thermal Runaway Flagged & OEM Manual Coded to Radiator Valve",
    status: "Anomaly Flagged · RAG Match",
    statusColor: "text-amber-400 bg-amber-500/10 border-amber-500/30",
  },
  {
    id: 3,
    timeRange: "00:24 - 00:32",
    duration: 8,
    tag: "Stage 04 · Spatial Radar",
    title: "PostGIS Auto-Dispatch",
    headline: "Nearest Field Crew (2.8 km) Assigned Priority 1 Work Order",
    status: "Auto-Dispatched with SLA",
    statusColor: "text-purple-400 bg-purple-500/10 border-purple-500/30",
  },
  {
    id: 4,
    timeRange: "00:32 - 00:40",
    duration: 8,
    tag: "Stage 05 · Field Resolution",
    title: "Mobile Fix & Grid Restored",
    headline: "Technician Verifies QR Sign-off, Telemetry Returns to Normal",
    status: "Grid Restored · Health 99.4%",
    statusColor: "text-cyan-400 bg-cyan-500/10 border-cyan-500/30",
  },
];

export function PlatformStoryAnimation() {
  const [currentTime, setCurrentTime] = useState(0);
  const [isPlaying, setIsPlaying] = useState(true);
  const timerRef = useRef<NodeJS.Timeout | null>(null);

  // Active scene based on time (0 to 4)
  const activeSceneIndex = Math.min(
    Math.floor(currentTime / SCENE_DURATION),
    SCENES.length - 1
  );
  const activeScene = SCENES[activeSceneIndex];

  // Auto-play timer
  useEffect(() => {
    if (isPlaying) {
      timerRef.current = setInterval(() => {
        setCurrentTime((prev) => {
          const next = prev + 0.1;
          if (next >= TOTAL_DURATION) {
            return 0; // loop seamlessly
          }
          return parseFloat(next.toFixed(1));
        });
      }, 100);
    } else {
      if (timerRef.current) clearInterval(timerRef.current);
    }

    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [isPlaying]);

  // Jump to specific scene
  const jumpToScene = (index: number) => {
    setCurrentTime(index * SCENE_DURATION);
  };

  const togglePlay = () => setIsPlaying(!isPlaying);
  const restart = () => setCurrentTime(0);

  // Sub-second in current scene (0.0s to 8.0s)
  const sceneProgressSeconds = currentTime - activeSceneIndex * SCENE_DURATION;
  const progressPercent = (currentTime / TOTAL_DURATION) * 100;

  // Format MM:SS
  const formatTime = (secs: number) => {
    const s = Math.floor(secs);
    const m = Math.floor(s / 60);
    const rem = s % 60;
    return `${m.toString().padStart(2, "0")}:${rem.toString().padStart(2, "0")}`;
  };

  return (
    <div className="relative rounded-3xl border border-slate-700/80 bg-gradient-to-b from-slate-900/95 via-[#090e1c] to-slate-950 p-4 sm:p-7 shadow-2xl backdrop-blur-2xl overflow-hidden ring-1 ring-blue-500/20">
      {/* Background visual circuitry grid */}
      <div className="absolute inset-0 bg-[linear-gradient(to_right,#1e293b12_1px,transparent_1px),linear-gradient(to_bottom,#1e293b12_1px,transparent_1px)] bg-[size:28px_28px] pointer-events-none" />
      <div className="absolute -top-32 -left-32 w-80 h-80 bg-blue-600/10 rounded-full blur-3xl pointer-events-none" />
      <div className="absolute -bottom-32 -right-32 w-80 h-80 bg-cyan-500/10 rounded-full blur-3xl pointer-events-none" />

      {/* Top Header Bar of the Simulation Player */}
      <div className="relative z-10 flex flex-wrap items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div className="flex items-center gap-3">
          <div className="flex h-3 items-center gap-1.5">
            <span className="size-3 rounded-full bg-red-500/80" />
            <span className="size-3 rounded-full bg-amber-500/80" />
            <span className="size-3 rounded-full bg-emerald-500/80" />
          </div>
          <span className="h-4 w-px bg-slate-800" />
          <div className="flex items-center gap-2">
            <span className="size-2 rounded-full bg-cyan-400 animate-ping" />
            <span className="font-mono text-xs font-bold text-white tracking-wider uppercase">
              Live Platform Story
            </span>
          </div>
        </div>

        {/* Video Scrubber & Playback Controls */}
        <div className="flex items-center gap-2.5">
          <span className="font-mono text-xs text-blue-400 bg-blue-500/10 border border-blue-500/20 px-2.5 py-1 rounded-md">
            {formatTime(currentTime)} / {formatTime(TOTAL_DURATION)}
          </span>

          <button
            onClick={togglePlay}
            aria-label={isPlaying ? "Pause story" : "Play story"}
            className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-600 hover:bg-blue-500 text-white shadow-md shadow-blue-500/20 transition-all hover:scale-105"
          >
            {isPlaying ? <Pause className="size-4" /> : <Play className="size-4 fill-current ml-0.5" />}
          </button>

          <button
            onClick={restart}
            aria-label="Restart story"
            className="flex h-8 w-8 items-center justify-center rounded-lg border border-slate-700 bg-slate-800/80 text-slate-300 hover:text-white hover:bg-slate-700 transition-all"
          >
            <RotateCcw className="size-3.5" />
          </button>
        </div>
      </div>

      {/* Main 40s Timeline Progress Bar */}
      <div className="relative z-10 mt-4">
        <div className="h-1.5 w-full rounded-full bg-slate-800/80 overflow-hidden cursor-pointer">
          <div
            className="h-full bg-gradient-to-r from-blue-500 via-cyan-400 to-emerald-400 transition-all duration-100 ease-linear"
            style={{ width: `${progressPercent}%` }}
          />
        </div>
      </div>

      {/* 5 Story Phase Selector Pills */}
      <div className="relative z-10 mt-4 grid grid-cols-5 gap-1.5 sm:gap-2">
        {SCENES.map((scene, idx) => {
          const isCurrent = idx === activeSceneIndex;
          const isPassed = idx < activeSceneIndex;
          return (
            <button
              key={scene.id}
              onClick={() => jumpToScene(idx)}
              className={`text-left p-2 sm:p-2.5 rounded-xl border transition-all duration-300 ${
                isCurrent
                  ? "border-blue-500 bg-blue-500/15 shadow-md shadow-blue-500/10 ring-1 ring-blue-500/30"
                  : isPassed
                  ? "border-slate-800 bg-slate-900/60 text-slate-400 hover:border-slate-700"
                  : "border-slate-800/60 bg-slate-950/40 text-slate-500 hover:border-slate-800"
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="font-mono text-[10px] font-bold text-slate-400">
                  0{idx + 1}
                </span>
                {isCurrent && (
                  <span className="size-1.5 rounded-full bg-blue-400 animate-pulse" />
                )}
              </div>
              <p
                className={`text-[11px] sm:text-xs font-bold truncate mt-1 ${
                  isCurrent ? "text-white" : "text-slate-400"
                }`}
              >
                {scene.title}
              </p>
            </button>
          );
        })}
      </div>

      {/* Dynamic Animated Scene Viewport (The "Video" Screen) */}
      <div className="relative z-10 mt-6 min-h-[360px] sm:min-h-[380px] rounded-2xl border border-slate-800/90 bg-slate-950/90 p-5 sm:p-7 flex flex-col justify-between overflow-hidden shadow-inner">
        {/* Top Info Bar for the active scene */}
        <div>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-blue-500/10 border border-blue-500/30 text-blue-300">
              {activeScene.tag}
            </span>
            <span
              className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-mono font-medium border ${activeScene.statusColor}`}
            >
              <span className="size-1.5 rounded-full bg-current animate-ping" />
              {activeScene.status}
            </span>
          </div>

          <h3 className="text-xl sm:text-2xl font-black text-white mt-3 tracking-tight">
            {activeScene.headline}
          </h3>
        </div>

        {/* Dynamic Center Stage Graphics (Changes per Scene) */}
        <div className="my-6">
          {/* ===================== SCENE 0: IoT TELEMETRY INGESTION ===================== */}
          {activeSceneIndex === 0 && (
            <div className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-3.5">
                  <div className="flex items-center justify-between text-xs text-slate-400">
                    <span>Voltage (Primary 220kV)</span>
                    <Zap className="size-3.5 text-blue-400" />
                  </div>
                  <p className="mt-1.5 font-mono text-2xl font-bold text-white">
                    220.4 <span className="text-xs text-slate-400 font-normal">kV</span>
                  </p>
                  <div className="mt-2 h-1 w-full bg-slate-800 rounded-full overflow-hidden">
                    <div className="h-full bg-blue-500 w-[78%]" />
                  </div>
                </div>

                <div className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-3.5">
                  <div className="flex items-center justify-between text-xs text-amber-300">
                    <span>Winding Temp (TRF-01)</span>
                    <AlertTriangle className="size-3.5 text-amber-400 animate-bounce" />
                  </div>
                  <p className="mt-1.5 font-mono text-2xl font-bold text-amber-400">
                    {(78.2 + (sceneProgressSeconds * 1.5)).toFixed(1)}{" "}
                    <span className="text-xs text-slate-400 font-normal">°C ↑</span>
                  </p>
                  <div className="mt-2 h-1 w-full bg-slate-800 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-amber-500 transition-all duration-300"
                      style={{ width: `${Math.min(65 + sceneProgressSeconds * 4, 95)}%` }}
                    />
                  </div>
                </div>

                <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-3.5">
                  <div className="flex items-center justify-between text-xs text-slate-400">
                    <span>Vibration Acoustic</span>
                    <Activity className="size-3.5 text-emerald-400" />
                  </div>
                  <p className="mt-1.5 font-mono text-2xl font-bold text-emerald-400">
                    1.42 <span className="text-xs text-slate-400 font-normal">mm/s</span>
                  </p>
                  <div className="mt-2 h-1 w-full bg-slate-800 rounded-full overflow-hidden">
                    <div className="h-full bg-emerald-500 w-[42%]" />
                  </div>
                </div>
              </div>

              {/* Live MQTT Bus Animation */}
              <div className="rounded-xl border border-slate-800 bg-black/60 p-3 font-mono text-xs flex items-center justify-between">
                <div className="flex items-center gap-2 text-slate-300 truncate">
                  <Radio className="size-4 text-emerald-400 animate-pulse shrink-0" />
                  <span className="text-emerald-400">[TLS 1.3 · Port 8883]</span>
                  <span className="text-slate-400 truncate">
                    EMQX &larr; ESP32-MAC:4E:91 &bull; Topic: grid/substations/sub-cairo/feeders/f-02/telemetry
                  </span>
                </div>
                <span className="px-2 py-0.5 rounded text-[10px] bg-emerald-500/20 text-emerald-300 shrink-0">
                  mTLS Verified
                </span>
              </div>
            </div>
          )}

          {/* ===================== SCENE 1: TENANT SCOPING & BOLA DEFENSE ===================== */}
          {activeSceneIndex === 1 && (
            <div className="space-y-3">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {/* Legitimate Scoped Request */}
                <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/5 p-4">
                  <div className="flex items-center justify-between text-xs font-semibold text-emerald-400 mb-2">
                    <span className="flex items-center gap-1.5">
                      <ShieldCheck className="size-4" /> Legitimate Engineer Request
                    </span>
                    <span className="text-[10px] font-mono bg-emerald-500/20 px-2 py-0.5 rounded">
                      HTTP 200 OK
                    </span>
                  </div>
                  <p className="font-mono text-xs text-slate-300">
                    GET /api/v1/assets?substation_id=101
                  </p>
                  <p className="mt-2 text-xs text-slate-400">
                    JWT verified claim: <code className="text-emerald-300 font-mono">substation_id: 101</code>.
                    SQL injected: <code className="text-slate-300 font-mono">WHERE substation_id = 101</code>.
                  </p>
                </div>

                {/* Blocked Tampered Request (BOLA Attack) */}
                <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4">
                  <div className="flex items-center justify-between text-xs font-semibold text-rose-400 mb-2">
                    <span className="flex items-center gap-1.5">
                      <Lock className="size-4" /> Cross-Tenant BOLA Tampering Attempt
                    </span>
                    <span className="text-[10px] font-mono bg-rose-500/20 px-2 py-0.5 rounded">
                      HTTP 403 Forbidden
                    </span>
                  </div>
                  <p className="font-mono text-xs text-rose-300">
                    GET /api/v1/assets?substation_id=999 (Foreign Substation)
                  </p>
                  <p className="mt-2 text-xs text-slate-400">
                    Intercepted by <code className="text-rose-400 font-mono">TenantGuardMiddleware</code>.
                    Client query parameter tampered &rarr; Immediate fail-closed rejection.
                  </p>
                </div>
              </div>

              <div className="rounded-xl border border-slate-800 bg-black/60 p-3 font-mono text-xs flex items-center justify-between">
                <span className="text-blue-400">TenantGuard Latency Benchmark:</span>
                <span className="text-white font-bold">0.082 ms (CPU-Only In-Memory Verification)</span>
                <span className="text-emerald-400">Zero Leakage</span>
              </div>
            </div>
          )}

          {/* ===================== SCENE 2: AI ML & RAG KNOWLEDGE ===================== */}
          {activeSceneIndex === 2 && (
            <div className="space-y-3">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {/* CatBoost ML Model Inference */}
                <div className="rounded-xl border border-purple-500/30 bg-purple-500/10 p-4">
                  <div className="flex items-center justify-between text-xs font-semibold text-purple-300 mb-2">
                    <span className="flex items-center gap-1.5">
                      <Cpu className="size-4" /> CatBoost Health Index Predictor
                    </span>
                    <span className="text-[10px] font-mono bg-purple-500/20 px-2 py-0.5 rounded text-purple-200">
                      ML Inference
                    </span>
                  </div>
                  <div className="flex items-baseline gap-3">
                    <p className="font-mono text-3xl font-black text-rose-400">
                      58.4%
                    </p>
                    <span className="text-xs text-rose-300 font-semibold uppercase tracking-wider">
                      Anomaly Detected
                    </span>
                  </div>
                  <p className="mt-2 text-xs text-slate-400 leading-relaxed">
                    Multi-variate features: High delta-T + winding heat rise indicates cooling valve failure.
                  </p>
                </div>

                {/* ChromaDB Vector RAG Manual Retrieval */}
                <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4">
                  <div className="flex items-center justify-between text-xs font-semibold text-amber-300 mb-2">
                    <span className="flex items-center gap-1.5">
                      <FileText className="size-4" /> ChromaDB Hybrid Vector RAG
                    </span>
                    <span className="text-[10px] font-mono bg-amber-500/20 px-2 py-0.5 rounded text-amber-200">
                      Top-1 Match
                    </span>
                  </div>
                  <p className="font-mono text-xs font-bold text-white truncate">
                    ABB-220kV-Core-Maintenance.pdf
                  </p>
                  <p className="mt-2 text-xs text-slate-300">
                    &quot;Section 4.3: In case of thermal delta exceeding 25°C, inspect auxiliary cooling fan circuit breaker and radiator valves.&quot;
                  </p>
                  <span className="mt-2 inline-block text-[10px] font-mono text-amber-400">
                    Confidence: 98.6% · Similarity Score: 0.941
                  </span>
                </div>
              </div>

              <div className="rounded-xl border border-slate-800 bg-black/60 p-3 font-mono text-xs flex items-center justify-between">
                <span className="text-slate-400">Diagnostic Action:</span>
                <span className="text-amber-400 font-bold">Auto-escalating incident to Priority 1 Work Order</span>
              </div>
            </div>
          )}

          {/* ===================== SCENE 3: SPATIAL RADAR & AUTO-DISPATCH ===================== */}
          {activeSceneIndex === 3 && (
            <div className="space-y-3">
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-3.5">
                  <div className="flex items-center justify-between text-xs text-slate-400">
                    <span>Incident Location</span>
                    <MapPin className="size-3.5 text-blue-400" />
                  </div>
                  <p className="mt-1.5 font-mono text-sm font-bold text-white">
                    Cairo North Substation
                  </p>
                  <p className="mt-1 text-[11px] text-slate-500 font-mono">
                    30.0444° N, 31.2357° E
                  </p>
                </div>

                <div className="rounded-xl border border-cyan-500/30 bg-cyan-500/10 p-3.5">
                  <div className="flex items-center justify-between text-xs text-cyan-300">
                    <span>Nearest Field Technician</span>
                    <Smartphone className="size-3.5 text-cyan-400 animate-pulse" />
                  </div>
                  <p className="mt-1.5 font-mono text-sm font-bold text-cyan-300">
                    Eng. Mohamed Salah
                  </p>
                  <p className="mt-1 text-[11px] text-slate-400 font-mono">
                    PostGIS Distance: 2.1 km (Est. 7 mins)
                  </p>
                </div>

                <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-3.5">
                  <div className="flex items-center justify-between text-xs text-rose-300">
                    <span>Auto Work Order</span>
                    <Clock className="size-3.5 text-rose-400 animate-spin" />
                  </div>
                  <p className="mt-1.5 font-mono text-sm font-bold text-rose-400">
                    #WO-2026-9482
                  </p>
                  <p className="mt-1 text-[11px] text-slate-400 font-mono">
                    SLA Deadline: 01:59:40 remaining
                  </p>
                </div>
              </div>

              {/* Animated PostGIS radius scan graphic */}
              <div className="rounded-xl border border-slate-800 bg-black/60 p-3 font-mono text-xs flex items-center justify-between">
                <span className="text-cyan-400 flex items-center gap-1.5">
                  <span className="size-2 rounded-full bg-cyan-400 animate-ping" />
                  ST_DWithin(geom, substation_geom, 5000)
                </span>
                <span className="text-slate-300">Push Notification dispatched to Flutter field app</span>
              </div>
            </div>
          )}

          {/* ===================== SCENE 4: MOBILE RESOLUTION & RESTORED ===================== */}
          {activeSceneIndex === 4 && (
            <div className="space-y-3">
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3.5">
                  <div className="flex items-center justify-between text-xs text-emerald-400">
                    <span>Field Mobile App</span>
                    <CheckCircle2 className="size-4 text-emerald-400" />
                  </div>
                  <p className="mt-1.5 font-mono text-sm font-bold text-emerald-300">
                    QR Verified on Asset
                  </p>
                  <p className="mt-1 text-[11px] text-slate-400">
                    Auxiliary Fan Replaced & Reset
                  </p>
                </div>

                <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-3.5">
                  <div className="flex items-center justify-between text-xs text-slate-400">
                    <span>Restored Temperature</span>
                    <Activity className="size-3.5 text-emerald-400" />
                  </div>
                  <p className="mt-1.5 font-mono text-2xl font-bold text-emerald-400">
                    51.3 <span className="text-xs text-slate-400 font-normal">°C (Normal)</span>
                  </p>
                  <p className="mt-1 text-[11px] text-slate-500">
                    Delta-T within 2.1°C of ambient
                  </p>
                </div>

                <div className="rounded-xl border border-cyan-500/30 bg-cyan-500/10 p-3.5">
                  <div className="flex items-center justify-between text-xs text-cyan-300">
                    <span>Grid Health Score</span>
                    <Sparkles className="size-3.5 text-cyan-400" />
                  </div>
                  <p className="mt-1.5 font-mono text-2xl font-bold text-cyan-300">
                    99.4%
                  </p>
                  <p className="mt-1 text-[11px] text-slate-400 font-mono">
                    All 524 Assets Fully Protected
                  </p>
                </div>
              </div>

              {/* Resolution sign-off banner */}
              <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-3 font-mono text-xs flex items-center justify-between">
                <span className="text-emerald-300 font-bold flex items-center gap-1.5">
                  <CheckCircle2 className="size-4 text-emerald-400" />
                  Work Order #WO-2026-9482 CLOSED & AUDITED
                </span>
                <span className="text-slate-400 text-[11px]">Cycle Complete · Ready for Loop</span>
              </div>
            </div>
          )}
        </div>

        {/* Bottom Story Narration Bar with Sub-Timer */}
        <div className="pt-4 border-t border-slate-800/80 flex flex-wrap items-center justify-between gap-3 text-xs">
          <div className="flex items-center gap-2">
            <span className="font-mono text-slate-400">
              Phase {activeSceneIndex + 1} of 5:
            </span>
            <span className="font-semibold text-white">
              {activeScene.title}
            </span>
          </div>

          <div className="flex items-center gap-3">
            <span className="text-slate-500 font-mono text-[11px]">
              Next Phase in: {(SCENE_DURATION - sceneProgressSeconds).toFixed(1)}s
            </span>
            <button
              onClick={() => jumpToScene((activeSceneIndex + 1) % SCENES.length)}
              className="inline-flex items-center gap-1 text-blue-400 hover:text-blue-300 font-medium transition-colors"
            >
              Skip Ahead <ChevronRight className="size-3.5" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
