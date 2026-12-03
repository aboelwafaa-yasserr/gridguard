"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Zap, ArrowLeft, LogIn, Shield, CheckCircle, AlertCircle, Sparkles } from "lucide-react";
import { ApiError } from "@/lib/api/client";
import { login } from "@/lib/api/auth";

const DEMO_ACCOUNTS = [
  {
    role: "Grid Operator",
    name: "Cairo Central Dispatch",
    email: "operator@gridguard.ai",
    password: "GridOperator2026!",
    badge: "220kV Operations",
    badgeColor: "bg-blue-500/10 text-blue-400 border-blue-500/20",
  },
  {
    role: "AI Diagnostic Lead",
    name: "Ahmed Mousa",
    email: "ai-engineer@gridguard.ai",
    password: "AIEngineer2026!",
    badge: "Tabular ML & RAG",
    badgeColor: "bg-purple-500/10 text-purple-400 border-purple-500/20",
  },
  {
    role: "Cybersecurity Lead",
    name: "Substation Security",
    email: "appsec@gridguard.ai",
    password: "SecurityLead2026!",
    badge: "OWASP BOLA & TLS",
    badgeColor: "bg-emerald-500/10 text-emerald-400 border-emerald-500/20",
  },
  {
    role: "Field Technician",
    name: "Mobile Dispatch Team",
    email: "technician@gridguard.ai",
    password: "Technician2026!",
    badge: "Work Orders Dispatch",
    badgeColor: "bg-amber-500/10 text-amber-400 border-amber-500/20",
  },
];

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [remember, setRemember] = useState(true);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const handleSignIn = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setErrorMsg(null);
    setSuccessMsg(null);

    try {
      const user = await login(email.trim(), password);
      setSuccessMsg(
        `Welcome, ${user.full_name || user.email}! Redirecting to Asset Inventory...`
      );
      setTimeout(() => {
        router.push("/assets");
      }, 800);
    } catch (err: unknown) {
      const msg =
        err instanceof ApiError
          ? err.detail
          : err instanceof Error
            ? err.message
            : "Failed to sign in. Please try again.";
      setErrorMsg(msg);
      setLoading(false);
    }
  };

  const fillDemo = (acc: typeof DEMO_ACCOUNTS[0]) => {
    setEmail(acc.email);
    setPassword(acc.password);
    setErrorMsg(null);
  };

  return (
    <div className="min-h-screen bg-[#080d1a] text-slate-100 flex flex-col justify-center py-12 sm:px-6 lg:px-8 relative overflow-hidden">
      {/* Background glow orbs */}
      <div className="absolute top-1/4 left-1/4 w-[500px] h-[500px] bg-blue-600/10 rounded-full blur-[140px] pointer-events-none" />
      <div className="absolute bottom-1/4 right-1/4 w-[400px] h-[400px] bg-indigo-600/10 rounded-full blur-[140px] pointer-events-none" />

      <div className="mx-auto max-w-6xl w-full px-4 sm:px-6 grid lg:grid-cols-12 gap-12 items-center relative z-10">
        {/* Left Column: Role-based exploration info */}
        <div className="hidden lg:block lg:col-span-6">
          <Link href="/" className="inline-flex items-center gap-2.5 group mb-8">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-blue-600 to-indigo-700 text-white shadow-lg shadow-blue-500/25 ring-1 ring-blue-400/40">
              <Zap className="h-5 w-5 fill-current text-white" />
            </div>
            <span className="text-xl font-bold tracking-tight text-white">GridGuard</span>
          </Link>

          <h1 className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight leading-tight">
            High-Voltage Grid Intelligence, One Sign-in Away.
          </h1>
          <p className="mt-4 text-sm sm:text-base text-slate-400 leading-relaxed max-w-lg">
            Connect to your assigned substation container. Role-based scoping prevents cross-tenant data leakage while streaming real-time SCADA telemetry.
          </p>

          <div className="mt-8">
            <p className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-3 flex items-center gap-1.5">
              <Sparkles className="w-3.5 h-3.5 text-blue-400" />
              Quick Demo Accounts (Click to Fill)
            </p>
            <div className="space-y-2.5">
              {DEMO_ACCOUNTS.map((a) => (
                <button
                  key={a.email}
                  type="button"
                  onClick={() => fillDemo(a)}
                  className="w-full text-left p-3.5 rounded-xl border border-slate-800 bg-slate-900/70 hover:bg-slate-800 hover:border-blue-500/40 transition-all flex items-center justify-between group"
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-bold text-white group-hover:text-blue-300 transition-colors">
                        {a.role}
                      </span>
                      <span className={`text-[10px] px-2 py-0.5 rounded border ${a.badgeColor}`}>
                        {a.badge}
                      </span>
                    </div>
                    <p className="text-xs text-slate-400 font-mono mt-0.5">{a.email}</p>
                  </div>
                  <span className="text-xs text-slate-500 group-hover:text-blue-400 font-medium transition-colors">
                    Use &rarr;
                  </span>
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Right Column: Sign In Form */}
        <div className="lg:col-span-6 max-w-md w-full mx-auto">
          <div className="rounded-2xl border border-slate-800 bg-slate-900/90 p-8 shadow-2xl backdrop-blur-xl">
            <div className="flex items-center justify-between pb-4 border-b border-slate-800/80 mb-6">
              <Link
                href="/"
                className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-400 hover:text-white transition-colors"
              >
                <ArrowLeft className="w-3.5 h-3.5" />
                Back to Home
              </Link>
              <span className="text-[11px] font-mono text-emerald-400 flex items-center gap-1">
                <span className="size-1.5 rounded-full bg-emerald-400 animate-ping" />
                Secure Encrypted Session
              </span>
            </div>

            <h2 className="text-2xl font-bold text-white tracking-tight">Sign In</h2>
            <p className="mt-1 text-xs text-slate-400">
              Enter your credentials to access the electrical grid management console.
            </p>

            {errorMsg && (
              <div className="mt-4 p-3 rounded-xl border border-rose-500/30 bg-rose-500/10 text-rose-300 text-xs flex items-start gap-2.5">
                <AlertCircle className="w-4 h-4 shrink-0 text-rose-400 mt-0.5" />
                <span>{errorMsg}</span>
              </div>
            )}

            {successMsg && (
              <div className="mt-4 p-3 rounded-xl border border-emerald-500/30 bg-emerald-500/10 text-emerald-300 text-xs flex items-start gap-2.5">
                <CheckCircle className="w-4 h-4 shrink-0 text-emerald-400 mt-0.5" />
                <span>{successMsg}</span>
              </div>
            )}

            <form onSubmit={handleSignIn} className="mt-6 space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">
                  Email Address
                </label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="operator@gridguard.ai"
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-800 bg-slate-950/80 text-white placeholder-slate-500 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
                />
              </div>

              <div>
                <div className="flex items-center justify-between mb-1.5">
                  <label className="block text-xs font-medium text-slate-300">
                    Password
                  </label>
                </div>
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••••••"
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-800 bg-slate-950/80 text-white placeholder-slate-500 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
                />
              </div>

              <div className="flex items-center justify-between pt-1">
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={remember}
                    onChange={(e) => setRemember(e.target.checked)}
                    className="rounded border-slate-700 bg-slate-900 text-blue-600 focus:ring-blue-500 focus:ring-offset-slate-950"
                  />
                  <span className="text-xs text-slate-400">Remember session</span>
                </label>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full mt-2 inline-flex items-center justify-center gap-2 px-4 py-3 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-semibold text-sm shadow-lg shadow-blue-500/25 transition-all disabled:opacity-50"
              >
                {loading ? (
                  <span className="size-4 rounded-full border-2 border-white/30 border-t-white animate-spin" />
                ) : (
                  <>
                    <LogIn className="w-4 h-4" />
                    Sign In to Platform
                  </>
                )}
              </button>
            </form>

            <div className="mt-6 pt-5 border-t border-slate-800 text-center">
              <p className="text-xs text-slate-400">
                Don&apos;t have an authorized account?{" "}
                <Link href="/signup" className="text-blue-400 font-semibold hover:text-blue-300 transition-colors">
                  Sign up here
                </Link>
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
