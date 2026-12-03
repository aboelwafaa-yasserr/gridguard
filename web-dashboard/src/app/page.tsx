import React from "react";
import Link from "next/link";
import {
  Shield,
  Zap,
  Activity,
  Layers,
  MapPin,
  Sparkles,
  ArrowRight,
  Radio,
  Lock,
  Cpu,
  Smartphone,
  Wrench,
  CheckCircle2,
  FileText,
  Server,
  Terminal,
} from "lucide-react";
import { TeamSection } from "../components/home/TeamSection";
import { PlatformStoryAnimation } from "../components/home/PlatformStoryAnimation";

const CAPABILITIES = [
  {
    icon: Sparkles,
    name: "Predictive ML Diagnostics",
    badge: "CatBoost & XGBoost",
    color: "text-purple-400 bg-purple-500/10 border-purple-500/20",
    description:
      "Predicts transformer health index (THI), remaining useful life (RUL), and winding thermal anomalies from multi-sensor IoT telemetry.",
  },
  {
    icon: MapPin,
    name: "Spatial Radar (PostGIS)",
    badge: "PostGIS 3.4",
    color: "text-cyan-400 bg-cyan-500/10 border-cyan-500/20",
    description:
      "Real-time geospatial radar calculating radial query distances from substations, tracking transmission lines, and geofencing field assets.",
  },
  {
    icon: Radio,
    name: "Hardened MQTT Broker",
    badge: "EMQX 5.8 · TLS 1.3",
    color: "text-emerald-400 bg-emerald-500/10 border-emerald-500/20",
    description:
      "High-throughput SCADA telemetry broker with mutual TLS (mTLS), modern cipher suites, dynamic Topic ACL, and default-deny protection.",
  },
  {
    icon: Lock,
    name: "Substation Tenant Scoping",
    badge: "OWASP API1:2023",
    color: "text-blue-400 bg-blue-500/10 border-blue-500/20",
    description:
      "Server-side BOLA authorization middleware ensuring authenticated substation engineers access only their assigned assets with zero data leakage.",
  },
  {
    icon: FileText,
    name: "RAG OEM Knowledge AI",
    badge: "Hybrid Vector Search",
    color: "text-amber-400 bg-amber-500/10 border-amber-500/20",
    description:
      "Semantic search across technical operation manuals (ABB, Siemens, Schneider) with hybrid dense-sparse vector retrieval and citations.",
  },
  {
    icon: Smartphone,
    name: "Field Engineer Mobile App",
    badge: "Flutter 3 · Offline-First",
    color: "text-teal-400 bg-teal-500/10 border-teal-500/20",
    description:
      "Cross-platform field app with QR/barcode asset scanning, thermal camera analysis, local SQLite cache, and automated background sync.",
  },
  {
    icon: Wrench,
    name: "Automated Work Order Dispatch",
    badge: "SLA Optimization",
    color: "text-rose-400 bg-rose-500/10 border-rose-500/20",
    description:
      "Transforms predictive anomaly alerts into structured work orders, auto-routing them to nearest available field technicians with audit trails.",
  },
  {
    icon: Terminal,
    name: "DevSecOps & SAST Pipeline",
    badge: "Bandit CI Gate",
    color: "text-indigo-400 bg-indigo-500/10 border-indigo-500/20",
    description:
      "Automated Bandit static application security testing in GitHub Actions, container vulnerability scans, and telemetry burst simulators.",
  },
];

const ARCHITECTURE_STEPS = [
  {
    step: "01",
    title: "IoT Telemetry Ingestion",
    body: "ESP32 sensors & hardware simulators stream high-frequency telemetry over MQTT TLS 1.3 on port 8883 with mTLS verification.",
    icon: Radio,
  },
  {
    step: "02",
    title: "Tenant Scoping & BOLA Defense",
    body: "FastAPI middleware intercepts every request, validates JWT claims, and enforces fail-closed tenant filters on database queries.",
    icon: Lock,
  },
  {
    step: "03",
    title: "AI ML & RAG Diagnostics",
    body: "Gradient boosting models compute health indices while ChromaDB vector embeddings retrieve exact OEM repair steps from technical manuals.",
    icon: Sparkles,
  },
  {
    step: "04",
    title: "Spatial Radar & Auto-Dispatch",
    body: "PostGIS engine computes proximity to nearest technicians and auto-generates prioritised work orders with SLA deadlines.",
    icon: MapPin,
  },
  {
    step: "05",
    title: "Mobile Field Resolution",
    body: "Technicians receive instant push alerts, execute maintenance workflows offline, and submit cryptographic completion sign-offs.",
    icon: Smartphone,
  },
];

const TECH_BADGES = [
  { label: "Next.js 14 App Router", category: "Frontend" },
  { label: "FastAPI & SQLAlchemy", category: "Backend" },
  { label: "PostgreSQL Identity & RBAC", category: "Authentication" },
  { label: "PostgreSQL 16 & PostGIS", category: "Database" },
  { label: "EMQX 5.8 (TLS 1.3 / mTLS)", category: "IoT Broker" },
  { label: "CatBoost & XGBoost ML", category: "Intelligence" },
  { label: "ChromaDB & RAG", category: "Vector Store" },
  { label: "Flutter 3.x Mobile", category: "Mobile App" },
  { label: "Docker Compose", category: "Infrastructure" },
  { label: "Bandit SAST Pipeline", category: "DevSecOps" },
];

export default function HomePage() {
  return (
    <div className="min-h-screen bg-[#080d1a] text-slate-100 selection:bg-blue-600 selection:text-white">
      {/* Top Navigation */}
      <header className="sticky top-0 z-50 border-b border-slate-800/80 bg-[#080d1a]/85 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <Link href="/" className="flex items-center gap-3 group">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-blue-600 to-indigo-700 text-white shadow-lg shadow-blue-500/25 ring-1 ring-blue-400/40 group-hover:scale-105 transition-transform">
              <Zap className="h-5 w-5 fill-current text-white" />
            </div>
            <div>
              <span className="text-lg font-bold tracking-tight text-white flex items-center gap-1.5">
                GridGuard
                <span className="px-1.5 py-0.5 rounded text-[10px] font-mono font-bold bg-blue-500/20 text-blue-400 border border-blue-500/30">
                  PROD
                </span>
              </span>
              <span className="block text-[10px] font-medium text-slate-400 tracking-wider uppercase">
                Smart Grid Platform
              </span>
            </div>
          </Link>

          <nav className="hidden md:flex items-center gap-6 text-sm font-medium text-slate-300">
            <a href="#features" className="hover:text-blue-400 transition-colors">
              Capabilities
            </a>
            <a href="#architecture" className="hover:text-blue-400 transition-colors">
              Architecture
            </a>
            <a href="#tech" className="hover:text-blue-400 transition-colors">
              Tech Stack
            </a>
            <a href="#team" className="hover:text-blue-400 transition-colors">
              Team & Mentors
            </a>
          </nav>

          <div className="flex items-center gap-3">
            <Link
              href="/login"
              className="px-4 py-2 text-sm font-medium text-slate-300 hover:text-white hover:bg-slate-800/60 rounded-xl transition-all border border-slate-800 hover:border-slate-700"
            >
              Sign In
            </Link>
            <Link
              href="/signup"
              className="relative inline-flex items-center gap-2 px-4 py-2 text-sm font-semibold text-white rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 shadow-lg shadow-blue-500/25 hover:shadow-blue-500/40 hover:-translate-y-0.5 transition-all"
            >
              Sign Up
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative pt-20 pb-28 overflow-hidden">
        {/* Glow backdrop */}
        <div className="absolute top-1/4 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[850px] h-[400px] bg-blue-600/15 rounded-full blur-[160px] pointer-events-none" />
        <div className="absolute top-1/3 right-10 w-[350px] h-[350px] bg-indigo-600/10 rounded-full blur-[140px] pointer-events-none" />

        <div className="relative mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-3xl mx-auto">
            {/* Pill */}
            <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full border border-blue-500/30 bg-blue-500/10 text-blue-300 text-xs font-semibold mb-6 shadow-sm">
              <span className="flex h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
              Next-Gen Power Grid Intelligence · Production Ready
            </div>

            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-black tracking-tight text-white leading-[1.12]">
              Autonomous High-Voltage Grid Intelligence & Telemetry
            </h1>

            <p className="mt-6 text-base sm:text-lg text-slate-300 leading-relaxed font-normal">
              Continuous IoT telemetry streaming over <span className="text-blue-400 font-medium">TLS 1.3 & mTLS</span>,
              predictive ML transformer health diagnostics, PostGIS spatial radar, and OWASP BOLA tenant isolation — engineered for national electrical grid resilience.
            </p>

            <div className="mt-10 flex flex-wrap items-center justify-center gap-4">
              <Link
                href="/assets"
                className="inline-flex items-center gap-2 px-6 py-3.5 text-sm font-bold text-white rounded-xl bg-blue-600 hover:bg-blue-500 shadow-xl shadow-blue-600/30 hover:shadow-blue-600/50 hover:-translate-y-0.5 transition-all"
              >
                <Layers className="w-4 h-4" />
                Launch Asset Console
              </Link>
              <Link
                href="/login"
                className="inline-flex items-center gap-2 px-6 py-3.5 text-sm font-semibold text-slate-200 rounded-xl bg-slate-900/90 hover:bg-slate-800 border border-slate-700/80 hover:border-slate-600 shadow-lg hover:-translate-y-0.5 transition-all"
              >
                <Lock className="w-4 h-4 text-blue-400" />
                Sign In
              </Link>
              <Link
                href="/signup"
                className="inline-flex items-center gap-2 px-6 py-3.5 text-sm font-semibold text-slate-300 hover:text-white rounded-xl bg-slate-800/40 hover:bg-slate-800 border border-slate-800 hover:border-slate-700 transition-all"
              >
                Create Account
              </Link>
            </div>
          </div>

          {/* 40-Second Interactive Story Animation (Video-like End-to-End Simulation) */}
          <div className="mt-16 max-w-5xl mx-auto">
            <PlatformStoryAnimation />
          </div>
        </div>
      </section>

      {/* Features / Capabilities Grid */}
      <section id="features" className="py-24 border-t border-slate-800/80 relative">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-3xl mx-auto">
            <h2 className="text-xs font-bold tracking-widest text-blue-400 uppercase mb-2">
              Core Capabilities
            </h2>
            <h3 className="text-3xl sm:text-4xl font-black text-white tracking-tight">
              Eight Specialized Engineering Workstreams
            </h3>
            <p className="mt-4 text-base text-slate-400 leading-relaxed">
              GridGuard bridges the gap between low-level SCADA industrial automation and high-level artificial intelligence.
            </p>
          </div>

          <div className="mt-16 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {CAPABILITIES.map((c) => (
              <div
                key={c.name}
                className="group relative rounded-2xl border border-slate-800 bg-slate-900/70 p-6 shadow-lg backdrop-blur-sm transition-all duration-300 hover:border-slate-700 hover:-translate-y-1 hover:shadow-xl"
              >
                <div className={`inline-flex items-center justify-center p-3 rounded-xl border ${c.color}`}>
                  <c.icon className="h-6 w-6" />
                </div>
                <span className="mt-4 block font-mono text-[10px] font-bold text-slate-400 uppercase tracking-wider">
                  {c.badge}
                </span>
                <h4 className="mt-1 text-lg font-bold text-white group-hover:text-blue-300 transition-colors">
                  {c.name}
                </h4>
                <p className="mt-2.5 text-xs sm:text-sm text-slate-400 leading-relaxed font-normal">
                  {c.description}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* How it Works / Architecture Pipeline */}
      <section id="architecture" className="py-24 border-t border-slate-800/80 bg-slate-950/40 relative">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-3xl mx-auto">
            <h2 className="text-xs font-bold tracking-widest text-blue-400 uppercase mb-2">
              System Architecture
            </h2>
            <h3 className="text-3xl sm:text-4xl font-black text-white tracking-tight">
              Five-Stage Autonomous Data Journey
            </h3>
            <p className="mt-4 text-base text-slate-400 leading-relaxed">
              From hardware sensor ticks in the switchyard to automated dispatch on mobile devices.
            </p>
          </div>

          <div className="mt-16 grid gap-6 md:grid-cols-5">
            {ARCHITECTURE_STEPS.map((s) => (
              <div
                key={s.step}
                className="relative rounded-2xl border border-slate-800 bg-slate-900/60 p-6 flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center justify-between">
                    <span className="text-2xl font-black font-mono text-blue-500/80">
                      {s.step}
                    </span>
                    <div className="p-2 rounded-lg bg-blue-500/10 text-blue-400 border border-blue-500/20">
                      <s.icon className="w-4 h-4" />
                    </div>
                  </div>
                  <h4 className="mt-4 text-base font-bold text-white">
                    {s.title}
                  </h4>
                  <p className="mt-2 text-xs text-slate-400 leading-relaxed">
                    {s.body}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Technology Stack Grid */}
      <section id="tech" className="py-20 border-t border-slate-800/80">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 text-center">
          <h2 className="text-xs font-bold tracking-widest text-blue-400 uppercase mb-2">
            Technology Stack & Security Standards
          </h2>
          <h3 className="text-2xl sm:text-3xl font-black text-white tracking-tight">
            Enterprise Industrial Infrastructure
          </h3>
          <div className="mt-10 flex flex-wrap items-center justify-center gap-3 max-w-4xl mx-auto">
            {TECH_BADGES.map((b) => (
              <span
                key={b.label}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-slate-800 bg-slate-900/80 text-xs font-medium text-slate-300 shadow-sm hover:border-slate-700 transition-colors"
              >
                <CheckCircle2 className="w-3.5 h-3.5 text-blue-400" />
                {b.label}
                <span className="text-[10px] text-slate-500 font-mono font-normal">
                  ({b.category})
                </span>
              </span>
            ))}
          </div>
        </div>
      </section>

      {/* Team & Supervisors Section (Dedicated Component) */}
      <TeamSection id="team" />

      {/* CTA Section */}
      <section className="py-24 border-t border-slate-800/80 relative overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-r from-blue-900/20 via-indigo-900/10 to-slate-900/20 pointer-events-none" />
        <div className="relative mx-auto max-w-4xl px-4 sm:px-6 text-center">
          <h2 className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight">
            Ready to Explore the GridGuard Platform?
          </h2>
          <p className="mt-4 text-base text-slate-300 leading-relaxed max-w-2xl mx-auto">
            Access the high-voltage asset inventory, query the spatial GIS radar, inspect real-time telemetry, or sign in to your authenticated account.
          </p>
          <div className="mt-8 flex flex-wrap items-center justify-center gap-4">
            <Link
              href="/signup"
              className="px-6 py-3.5 text-sm font-bold text-white rounded-xl bg-blue-600 hover:bg-blue-500 shadow-xl shadow-blue-500/30 transition-all"
            >
              Create Account
            </Link>
            <Link
              href="/login"
              className="px-6 py-3.5 text-sm font-semibold text-slate-300 hover:text-white rounded-xl border border-slate-700 bg-slate-900 hover:bg-slate-800 transition-all"
            >
              Sign In
            </Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-800/80 bg-slate-950 py-10">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 flex flex-wrap items-center justify-between gap-4 text-xs text-slate-500">
          <div className="flex items-center gap-2">
            <Zap className="h-4 w-4 text-blue-500" />
            <span className="font-semibold text-slate-400">GridGuard Smart Grid Platform</span>
            <span>· All Rights Reserved © 2026</span>
          </div>
          <div>
            Graduation Project · Department of Artificial Intelligence · Supervised by Dr. Yasser Abdel Sattar & Eng. Ahmed Gaber
          </div>
        </div>
      </footer>
    </div>
  );
}
