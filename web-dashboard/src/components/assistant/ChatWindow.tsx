"use client";

import React, { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  RefreshCw,
  Send,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Wrench,
} from "lucide-react";
import {
  AssistantQueryResponse,
  CitationBadgeData,
  queryAssistant,
} from "../../lib/api/assistant";
import { ApiError } from "../../lib/api/client";
import { CitationBadge } from "./CitationBadge";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: string;
  citations?: CitationBadgeData[];
  isGrounded?: boolean;
  latencyMs?: number;
  queryForRetry?: string;
}

interface ChatWindowProps {
  theme?: "dark" | "light";
  assetId?: number;
  onAssetIdChange?: (assetId: number | undefined) => void;
  initialMessages?: ChatMessage[];
  onCitationOpen?: (citation: CitationBadgeData) => void;
}

const SUGGESTED_PROMPTS = [
  "Buchholz relay gas alarm troubleshooting",
  "Siemens 8DA10 SF6 gas pressure density monitor",
  "Transformer oil BDV dielectric breakdown limit",
];

export function ChatWindow({
  theme = "dark",
  assetId,
  onAssetIdChange,
  initialMessages = [],
  onCitationOpen,
}: ChatWindowProps) {
  const [messages, setMessages] = useState<ChatMessage[]>(initialMessages);
  const [inputValue, setInputValue] = useState("");
  const [assetInput, setAssetInput] = useState<string>(
    assetId ? String(assetId) : ""
  );
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    setAssetInput(assetId ? String(assetId) : "");
  }, [assetId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const handleSubmitQuery = async (overrideQuery?: string) => {
    const rawText = (overrideQuery ?? inputValue).trim();
    if (!rawText || loading) return;

    const parsedAsset =
      assetInput.trim() && Number(assetInput.trim()) > 0
        ? Number(assetInput.trim())
        : undefined;

    const userMsg: ChatMessage = {
      id: `user-${Date.now()}`,
      role: "user",
      content: rawText,
      timestamp: new Date().toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
      }),
    };

    setMessages((prev) => [...prev, userMsg]);
    if (!overrideQuery) setInputValue("");
    setErrorMsg(null);
    setLoading(true);

    try {
      const res: AssistantQueryResponse = await queryAssistant({
        query: rawText,
        asset_id: parsedAsset,
      });

      const assistantMsg: ChatMessage = {
        id: `ai-${res.log_id}-${Date.now()}`,
        role: "assistant",
        content: res.answer,
        timestamp: new Date(res.timestamp).toLocaleTimeString([], {
          hour: "2-digit",
          minute: "2-digit",
        }),
        citations: res.citations,
        isGrounded: res.is_grounded,
        latencyMs: res.latency_ms,
        queryForRetry: rawText,
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err: unknown) {
      if (err instanceof ApiError) {
        if (err.status === 403) {
          setErrorMsg(
            "Permission denied: Only Technicians, Engineers, and Admins may query equipment manuals."
          );
        } else if (err.status === 504) {
          setErrorMsg(
            "Request timed out (4.0s limit). Try narrowing your query or specifying an Asset ID."
          );
        } else {
          setErrorMsg(err.detail);
        }
      } else {
        setErrorMsg("Unable to reach AI Maintenance Assistant right now.");
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-full min-h-0">
      {/* Asset Context Filter Strip */}
      <div
        className={`px-4 py-2.5 border-b flex items-center justify-between gap-2 text-xs ${
          theme === "dark"
            ? "bg-slate-900/60 border-slate-800"
            : "bg-slate-50 border-slate-200"
        }`}
      >
        <div className="flex items-center gap-1.5 text-slate-400">
          <Wrench className="w-3.5 h-3.5 text-blue-400" />
          <span className="font-medium">Asset Context ID:</span>
        </div>
        <input
          type="number"
          min={1}
          placeholder="Optional (e.g. 1)"
          aria-label="Asset Context ID"
          value={assetInput}
          onChange={(e) => {
            setAssetInput(e.target.value);
            const val = Number(e.target.value);
            onAssetIdChange?.(val > 0 ? val : undefined);
          }}
          className={`w-32 px-2.5 py-1 rounded-lg border text-xs focus:outline-none focus:ring-1 focus:ring-blue-500 ${
            theme === "dark"
              ? "bg-slate-950 border-slate-800 text-slate-200"
              : "bg-white border-slate-300 text-slate-900"
          }`}
        />
      </div>

      {/* Scrollable Chat Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 && (
          <div className="space-y-4 py-4">
            <div
              className={`p-4 rounded-2xl border space-y-2 ${
                theme === "dark"
                  ? "bg-slate-900/70 border-slate-800"
                  : "bg-blue-50/70 border-blue-100"
              }`}
            >
              <div className="flex items-center gap-2 text-xs font-bold text-blue-400">
                <Sparkles className="w-4 h-4" />
                <span>Substation AI Maintenance Copilot</span>
              </div>
              <p className="text-xs text-slate-400 leading-relaxed">
                Ask diagnostic or repair questions across ABB, Siemens, and
                Schneider OEM manuals. Answers include clickable citations that
                jump directly to the source manual page.
              </p>
            </div>

            <div className="space-y-2">
              <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                Quick Technician Prompts
              </div>
              <div className="flex flex-col gap-1.5">
                {SUGGESTED_PROMPTS.map((prompt) => (
                  <button
                    key={prompt}
                    type="button"
                    onClick={() => handleSubmitQuery(prompt)}
                    className={`text-left px-3 py-2 rounded-xl border text-xs transition ${
                      theme === "dark"
                        ? "bg-slate-900/50 border-slate-800 text-slate-300 hover:border-blue-500/40 hover:bg-slate-900"
                        : "bg-white border-slate-200 text-slate-700 hover:border-blue-400 hover:bg-blue-50/50"
                    }`}
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            </div>
          </div>
        )}

        {messages.map((msg) =>
          msg.role === "user" ? (
            <div key={msg.id} className="flex flex-col items-end space-y-1">
              <div className="max-w-[85%] px-3.5 py-2.5 rounded-2xl rounded-br-sm bg-blue-600 text-white text-xs leading-relaxed shadow-sm">
                {msg.content}
              </div>
              <span className="text-[10px] text-slate-500 px-1">
                {msg.timestamp}
              </span>
            </div>
          ) : (
            <div key={msg.id} className="flex flex-col items-start space-y-1.5">
              <div
                className={`w-full p-3.5 rounded-2xl rounded-tl-sm border space-y-3 ${
                  theme === "dark"
                    ? "bg-slate-900/90 border-slate-800 text-slate-200"
                    : "bg-white border-slate-200 text-slate-800 shadow-sm"
                }`}
              >
                {/* Grounding Header */}
                <div className="flex items-center justify-between gap-2 text-[11px]">
                  <span
                    className={`inline-flex items-center gap-1 font-semibold ${
                      msg.isGrounded ? "text-emerald-400" : "text-amber-400"
                    }`}
                  >
                    {msg.isGrounded ? (
                      <>
                        <ShieldCheck className="w-3.5 h-3.5" />
                        <span>Verified Manual Answer</span>
                      </>
                    ) : (
                      <>
                        <ShieldAlert className="w-3.5 h-3.5" />
                        <span>Low Confidence / Fallback</span>
                      </>
                    )}
                  </span>
                  {msg.latencyMs !== undefined && (
                    <span className="font-mono text-[10px] text-slate-500">
                      {Math.round(msg.latencyMs)} ms
                    </span>
                  )}
                </div>

                {/* Answer Body */}
                <div className="text-xs leading-relaxed whitespace-pre-wrap">
                  {msg.content}
                </div>

                {/* Clickable Citation Badges */}
                {msg.citations && msg.citations.length > 0 && (
                  <div className="pt-2 border-t border-slate-800/60 space-y-1.5">
                    <div className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                      Manual Citations (Click to inspect PDF page)
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {msg.citations.map((cit, idx) => (
                        <CitationBadge
                          key={`${cit.document_name}-${cit.page_num}-${idx}`}
                          citation={cit}
                          theme={theme}
                          onOpenModal={onCitationOpen}
                        />
                      ))}
                    </div>
                  </div>
                )}

                {/* Re-Analyze Action (Genix Copilot Style) */}
                {msg.queryForRetry && (
                  <div className="flex items-center justify-between pt-1 text-[11px] text-slate-500">
                    <span>{msg.timestamp}</span>
                    <button
                      type="button"
                      disabled={loading}
                      onClick={() => handleSubmitQuery(msg.queryForRetry)}
                      className="inline-flex items-center gap-1 hover:text-blue-400 transition disabled:opacity-40"
                    >
                      <RefreshCw className="w-3 h-3" />
                      <span>Re-Analyze</span>
                    </button>
                  </div>
                )}
              </div>
            </div>
          )
        )}

        {loading && (
          <div
            data-testid="assistant-loading"
            className={`p-3.5 rounded-2xl border space-y-2 ${
              theme === "dark"
                ? "bg-slate-900/70 border-slate-800"
                : "bg-slate-50 border-slate-200"
            }`}
          >
            <div className="flex items-center justify-between text-[11px] text-blue-400 font-semibold">
              <span>Searching OEM equipment manuals...</span>
              <span className="font-mono">≤ 4.0s</span>
            </div>
            <div className="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
              <div className="h-full w-2/3 bg-gradient-to-r from-blue-600 to-cyan-400 animate-pulse rounded-full" />
            </div>
          </div>
        )}

        {errorMsg && (
          <div
            role="alert"
            className="p-3 rounded-xl border border-rose-500/30 bg-rose-500/10 text-rose-300 text-xs flex items-start gap-2"
          >
            <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
            <span>{errorMsg}</span>
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* Bottom Query Input Form */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          handleSubmitQuery();
        }}
        className={`p-3 border-t ${
          theme === "dark"
            ? "bg-slate-900/80 border-slate-800"
            : "bg-white border-slate-200"
        }`}
      >
        <div className="flex items-end gap-2">
          <textarea
            rows={2}
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                handleSubmitQuery();
              }
            }}
            placeholder="Ask an equipment fault or repair question..."
            aria-label="Ask equipment manual question"
            className={`flex-1 resize-none rounded-xl border px-3 py-2 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500 ${
              theme === "dark"
                ? "bg-slate-950 border-slate-800 text-slate-100 placeholder:text-slate-500"
                : "bg-slate-50 border-slate-300 text-slate-900 placeholder:text-slate-400"
            }`}
          />
          <button
            type="submit"
            disabled={loading || inputValue.trim().length < 3}
            aria-label="Send query"
            className="p-2.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white shadow-md shadow-blue-600/20 disabled:opacity-40 disabled:cursor-not-allowed transition"
          >
            <Send className="w-4 h-4" />
          </button>
        </div>
      </form>
    </div>
  );
}
