import React from "react";
import { Shield, Sparkles, Cpu, Award } from "lucide-react";

export interface TeamMember {
  name: string;
  role: string;
  focus: string;
  contribution: string;
  initials: string;
  category: "leadership" | "engineering";
  accentColor: string;
}

export const SUPERVISORS: TeamMember[] = [
  {
    name: "Dr. Yasser Abdel Sattar",
    role: "Project Director & Academic Supervisor",
    focus: "Academic Direction & Smart Grid Standards",
    contribution:
      "Provided strategic academic direction, power systems engineering guidelines, research methodology supervision, and architectural governance for the smart grid asset reliability platform.",
    initials: "YS",
    category: "leadership",
    accentColor: "from-amber-500/20 via-orange-500/10 to-transparent",
  },
  {
    name: "Eng. Ahmed Gaber",
    role: "Technical Advisor & Project Mentor",
    focus: "Systems Architecture & Agile Delivery",
    contribution:
      "Provided end-to-end technical mentorship, sprint roadmap planning, system architecture reviews, hardware-software integration standards, and industry-grade engineering guidance across all project lanes.",
    initials: "AG",
    category: "leadership",
    accentColor: "from-cyan-500/20 via-blue-500/10 to-transparent",
  },
];

export const ENGINEERS: TeamMember[] = [
  {
    name: "Ahmed Mousa",
    role: "AI Engineer",
    focus: "Predictive ML & RAG Diagnostics",
    contribution:
      "Architected and trained tabular ML models (CatBoost/XGBoost) for transformer health indexing and RUL forecasting, alongside the hybrid vector RAG engine for automated OEM technical manual retrieval.",
    initials: "AM",
    category: "engineering",
    accentColor: "from-purple-500/20 via-indigo-500/10 to-transparent",
  },
  {
    name: "Mohamed Salah",
    role: "Mobile Application Engineer",
    focus: "Flutter Field Operations & Telemetry",
    contribution:
      "Engineered the offline-first Flutter mobile application for field engineers, featuring real-time MQTT telemetry streaming, interactive substation GIS radar, work order dispatching, and camera scanning.",
    initials: "MS",
    category: "engineering",
    accentColor: "from-emerald-500/20 via-teal-500/10 to-transparent",
  },
  {
    name: "Abdullah Ashraf",
    role: "Cybersecurity & DevSecOps Engineer",
    focus: "CI/CD Security, SAST & Telemetry Simulation",
    contribution:
      "Developed the automated Bandit SAST security gate in GitHub Actions, containerized Python IoT telemetry simulator replaying smart grid sensor data with burst fault injection, and container health audits.",
    initials: "AA",
    category: "engineering",
    accentColor: "from-blue-500/20 via-sky-500/10 to-transparent",
  },
  {
    name: "Mohamed Talaat",
    role: "Cybersecurity Engineer (IoT & Network Security)",
    focus: "MQTT TLS 1.3, mTLS & Topic ACL",
    contribution:
      "Configured the EMQX telemetry broker with TLS 1.3 encryption on port 8883, OpenSSL PKI infrastructure for mutual TLS (mTLS), strict dynamic Topic ACL rules (${username} isolation), and automated handshake test suites.",
    initials: "MT",
    category: "engineering",
    accentColor: "from-rose-500/20 via-pink-500/10 to-transparent",
  },
  {
    name: "Aboelwafa Yasser",
    role: "Cybersecurity Engineer (AppSec, IAM & API Testing)",
    focus: "Substation Tenant Scoping & OWASP BOLA",
    contribution:
      "Engineered the Substation Tenant Scoping Middleware enforcing OWASP API1:2023 BOLA protection, server-side JWT claims extraction, fail-closed SQLAlchemy tenant filters, and automated isolation unit test suites.",
    initials: "AY",
    category: "engineering",
    accentColor: "from-cyan-500/20 via-blue-500/10 to-transparent",
  },
];

export function TeamSection({ id = "team" }: { id?: string }) {
  return (
    <section id={id} className="relative py-24 overflow-hidden border-t border-slate-800/80 bg-slate-950/60">
      {/* Background glow orbs */}
      <div className="absolute top-1/4 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[700px] h-[350px] bg-blue-600/10 rounded-full blur-[140px] pointer-events-none" />

      <div className="relative mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        {/* Section Heading */}
        <div className="max-w-3xl mx-auto text-center">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-blue-500/30 bg-blue-500/10 text-blue-400 text-xs font-semibold uppercase tracking-wider mb-4">
            <Sparkles className="w-3.5 h-3.5" />
            Project Leadership & Engineering Team
          </div>
          <h2 className="text-3xl sm:text-4xl font-extrabold tracking-tight text-white">
            Built by Specialists in AI, Mobile & Cybersecurity
          </h2>
          <p className="mt-4 text-base sm:text-lg text-slate-400 leading-relaxed">
            Every layer of GridGuard — from IoT sensor firmware and broker hardening to predictive machine learning,
            spatial GIS, and BOLA security isolation — was engineered by this dedicated team.
          </p>
        </div>

        {/* Supervisors & Mentors Grid */}
        <div className="mt-16">
          <div className="flex items-center gap-2 mb-6">
            <Award className="w-5 h-5 text-amber-400" />
            <h3 className="text-xl font-bold text-white tracking-tight">Academic Supervision & Technical Mentorship</h3>
          </div>

          <div className="grid gap-6 md:grid-cols-2">
            {SUPERVISORS.map((m) => (
              <div
                key={m.name}
                className="group relative rounded-2xl border border-amber-500/20 bg-gradient-to-b from-slate-900/90 to-slate-950/90 p-8 shadow-xl transition-all duration-300 hover:border-amber-500/40 hover:-translate-y-1 hover:shadow-2xl hover:shadow-amber-500/5"
              >
                {/* Glow accent */}
                <div className={`absolute inset-0 rounded-2xl bg-gradient-to-br ${m.accentColor} opacity-50 pointer-events-none`} />

                <div className="relative z-10">
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex items-center gap-4">
                      <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-amber-500 to-orange-600 text-lg font-black text-white shadow-lg shadow-orange-500/20 ring-2 ring-amber-400/30">
                        {m.initials}
                      </div>
                      <div>
                        <span className="inline-block px-2.5 py-0.5 rounded-full text-[11px] font-bold uppercase tracking-wider bg-amber-500/15 text-amber-300 border border-amber-500/30 mb-1">
                          Project Leadership
                        </span>
                        <h4 className="text-lg font-bold text-white group-hover:text-amber-300 transition-colors">
                          {m.name}
                        </h4>
                        <p className="text-xs font-medium text-slate-400">{m.role}</p>
                      </div>
                    </div>
                  </div>

                  <p className="mt-5 text-sm leading-relaxed text-slate-300 font-normal">
                    {m.contribution}
                  </p>

                  <div className="mt-5 pt-4 border-t border-slate-800/80 flex items-center justify-between text-xs">
                    <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg border border-amber-500/20 bg-amber-500/5 text-amber-300 font-medium">
                      <Cpu className="w-3.5 h-3.5" />
                      {m.focus}
                    </span>
                    <span className="text-slate-500 text-[11px] font-medium tracking-wide">
                      Faculty of Computers & AI
                    </span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Student Engineering Team */}
        <div className="mt-16">
          <div className="flex items-center gap-2 mb-6">
            <Shield className="w-5 h-5 text-blue-400" />
            <h3 className="text-xl font-bold text-white tracking-tight">Core Engineering Team</h3>
          </div>

          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {ENGINEERS.map((m) => (
              <div
                key={m.name}
                className="group relative rounded-2xl border border-slate-800 bg-slate-900/80 p-6 shadow-lg backdrop-blur-sm transition-all duration-300 hover:border-blue-500/40 hover:-translate-y-1 hover:shadow-2xl hover:shadow-blue-500/10 flex flex-col justify-between"
              >
                {/* Glow accent */}
                <div className={`absolute inset-0 rounded-2xl bg-gradient-to-br ${m.accentColor} opacity-0 group-hover:opacity-100 transition-opacity duration-500 pointer-events-none`} />

                <div className="relative z-10">
                  <div className="flex items-center gap-3.5">
                    <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-blue-600/20 text-blue-400 font-bold text-sm ring-1 ring-blue-500/30 group-hover:bg-blue-600 group-hover:text-white group-hover:ring-blue-400 transition-all duration-300">
                      {m.initials}
                    </div>
                    <div className="min-w-0 flex-1">
                      <h4 className="text-base font-bold text-white group-hover:text-blue-300 transition-colors truncate">
                        {m.name}
                      </h4>
                      <p className="text-xs font-semibold text-blue-400 truncate mt-0.5">
                        {m.role}
                      </p>
                    </div>
                  </div>

                  <p className="mt-4 text-xs sm:text-sm leading-relaxed text-slate-400 group-hover:text-slate-300 transition-colors">
                    {m.contribution}
                  </p>
                </div>

                <div className="relative z-10 mt-5 pt-4 border-t border-slate-800/80 flex items-center">
                  <span className="inline-block px-2.5 py-1 rounded-md text-[11px] font-medium border border-slate-700 bg-slate-800/60 text-slate-300">
                    {m.focus}
                  </span>
                </div>
              </div>
            ))}

            {/* Department / Academic Credit Card */}
            <div className="rounded-2xl border border-blue-500/20 bg-gradient-to-br from-blue-950/40 via-slate-900/60 to-slate-950/80 p-6 shadow-lg backdrop-blur-sm flex flex-col justify-between">
              <div>
                <div className="flex items-center gap-3">
                  <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-blue-500/10 border border-blue-500/30 text-blue-400">
                    <Award className="w-6 h-6" />
                  </div>
                  <div>
                    <span className="text-[10px] font-bold uppercase tracking-widest text-blue-400">
                      Graduation Project
                    </span>
                    <h4 className="text-base font-bold text-white">Department of AI</h4>
                  </div>
                </div>
                <p className="mt-4 text-xs sm:text-sm text-slate-400 leading-relaxed">
                  Engineered as a comprehensive graduation project demonstrating enterprise-grade AI, high-voltage IoT security,
                  and automated power grid asset management.
                </p>
              </div>

              <div className="mt-5 pt-4 border-t border-blue-500/20 flex items-center justify-between text-xs text-blue-300 font-medium">
                <span>Faculty of Computers & AI</span>
                <span className="text-slate-500">Class of 2026</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
