"use client";

import React from "react";
import { Bot, Sparkles, X } from "lucide-react";
import { useDashboard } from "../layout/DashboardContext";
import { ChatWindow } from "./ChatWindow";

export function AssistantDrawer() {
  const {
    theme,
    assistantOpen,
    setAssistantOpen,
    toggleAssistant,
    assistantAssetId,
    setAssistantAssetId,
  } = useDashboard();

  return (
    <>
      {/* Persistent Floating Action Button accessible from any grid page */}
      {!assistantOpen && (
        <button
          type="button"
          onClick={toggleAssistant}
          data-testid="open-assistant-drawer-btn"
          aria-label="Open AI Maintenance Assistant"
          className="fixed bottom-6 right-6 z-40 flex items-center gap-2 px-4 py-3 rounded-2xl bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white text-xs font-bold shadow-xl shadow-blue-600/30 transition transform hover:-translate-y-0.5"
        >
          <Sparkles className="w-4 h-4" />
          <span>AI Copilot</span>
        </button>
      )}

      {/* Slide-out Right Sidebar Drawer */}
      <aside
        aria-label="AI Maintenance Assistant Drawer"
        data-testid="assistant-drawer"
        className={`fixed inset-y-0 right-0 z-50 w-full sm:w-[430px] md:w-[470px] border-l shadow-2xl flex flex-col transition-transform duration-300 ease-in-out ${
          assistantOpen ? "translate-x-0" : "translate-x-full pointer-events-none"
        } ${
          theme === "dark"
            ? "bg-[#0b101d]/98 border-slate-800 text-slate-100 backdrop-blur-xl"
            : "bg-white border-slate-200 text-slate-900"
        }`}
      >
        {/* Drawer Header */}
        <div
          className={`px-4 py-3.5 border-b flex items-center justify-between ${
            theme === "dark"
              ? "bg-slate-900/90 border-slate-800"
              : "bg-slate-50 border-slate-200"
          }`}
        >
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-xl bg-gradient-to-tr from-blue-600 to-indigo-500 flex items-center justify-center text-white shadow-md shadow-blue-500/20">
              <Bot className="w-4 h-4" />
            </div>
            <div>
              <h2 className="text-sm font-bold leading-tight">
                GridGuard AI Copilot
              </h2>
              <p className="text-[11px] text-slate-400">
                Grounded OEM Equipment Manual Assistant
              </p>
            </div>
          </div>

          <button
            type="button"
            aria-label="Close AI Assistant"
            onClick={() => setAssistantOpen(false)}
            className={`p-1.5 rounded-lg border transition ${
              theme === "dark"
                ? "border-slate-800 text-slate-400 hover:text-white hover:bg-slate-800"
                : "border-slate-200 text-slate-500 hover:text-slate-900 hover:bg-slate-100"
            }`}
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Embedded Chat Window */}
        <div className="flex-1 min-h-0">
          <ChatWindow
            theme={theme}
            assetId={assistantAssetId}
            onAssetIdChange={setAssistantAssetId}
          />
        </div>
      </aside>
    </>
  );
}
