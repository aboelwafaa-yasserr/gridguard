"use client";

import React, { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import {
  BookOpen,
  ChevronLeft,
  ChevronRight,
  FileText,
  RotateCcw,
  ShieldCheck,
  X,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import {
  CitationBadgeData,
  fetchManualPdfBlobUrl,
} from "../../lib/api/assistant";

// Load react-pdf components client-side only so Next.js SSR never evaluates DOMMatrix
const PdfDocument = dynamic(
  () =>
    import("react-pdf").then((mod) => {
      if (typeof window !== "undefined") {
        mod.pdfjs.GlobalWorkerOptions.workerSrc = "/pdf.worker.min.mjs";
      }
      return mod.Document;
    }),
  { ssr: false }
);

const PdfPage = dynamic(
  () => import("react-pdf").then((mod) => mod.Page),
  { ssr: false }
);

interface CitationBadgeProps {
  citation: CitationBadgeData;
  theme?: "dark" | "light";
  onOpenModal?: (citation: CitationBadgeData) => void;
}

export function formatCitationDisplayName(citation: CitationBadgeData): string {
  if (citation.manual_id && citation.manufacturer && citation.manufacturer !== "Unknown") {
    return `${citation.manufacturer} (${citation.manual_id})`;
  }
  return citation.document_name.replace(/\.pdf$/i, "").replace(/_/g, " ");
}

export function CitationBadge({
  citation,
  theme = "dark",
  onOpenModal,
}: CitationBadgeProps) {
  const [modalOpen, setModalOpen] = useState(false);
  const [currentPage, setCurrentPage] = useState<number>(citation.page_num);
  const [numPages, setNumPages] = useState<number>(citation.page_num);
  const [scale, setScale] = useState<number>(1.05);
  const [pdfBlobUrl, setPdfBlobUrl] = useState<string | null>(null);
  const [pdfError, setPdfError] = useState<string | null>(null);
  const [loadingPdf, setLoadingPdf] = useState<boolean>(false);

  // Always jump straight to the cited page when badge opens or citation changes
  useEffect(() => {
    setCurrentPage(citation.page_num);
  }, [citation.page_num, modalOpen]);

  useEffect(() => {
    if (!modalOpen) return;

    let active = true;
    let createdUrl: string | null = null;

    setLoadingPdf(true);
    setPdfError(null);

    fetchManualPdfBlobUrl(citation.document_name)
      .then((url) => {
        if (!active) {
          URL.revokeObjectURL(url);
          return;
        }
        createdUrl = url;
        setPdfBlobUrl(url);
        setLoadingPdf(false);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setPdfError(
          err instanceof Error ? err.message : "Unable to stream manual PDF."
        );
        setLoadingPdf(false);
      });

    return () => {
      active = false;
      if (createdUrl) {
        URL.revokeObjectURL(createdUrl);
      }
      setPdfBlobUrl(null);
    };
  }, [modalOpen, citation.document_name]);

  const handleOpen = () => {
    setCurrentPage(citation.page_num);
    setModalOpen(true);
    onOpenModal?.(citation);
  };

  const similarityPct = Math.round(citation.similarity_score * 100);
  const label = formatCitationDisplayName(citation);

  return (
    <>
      <button
        type="button"
        onClick={handleOpen}
        data-testid={`citation-badge-${citation.page_num}`}
        title={`Open ${citation.document_name} at Page ${citation.page_num}`}
        className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-[11px] font-medium border transition cursor-pointer ${
          theme === "dark"
            ? "bg-blue-500/10 border-blue-500/30 text-blue-300 hover:bg-blue-500/20 hover:border-blue-400"
            : "bg-blue-50 border-blue-200 text-blue-700 hover:bg-blue-100 hover:border-blue-300"
        }`}
      >
        <FileText className="w-3 h-3 shrink-0" />
        <span className="truncate max-w-[165px]">{label}</span>
        <span
          className={`px-1.5 py-0.5 rounded font-mono text-[10px] font-bold ${
            theme === "dark"
              ? "bg-blue-600/30 text-blue-200"
              : "bg-blue-200/70 text-blue-900"
          }`}
        >
          Page {citation.page_num}
        </span>
        {similarityPct > 0 && (
          <span className="text-[10px] opacity-75 font-mono">{similarityPct}%</span>
        )}
      </button>

      {modalOpen && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label={`Manual Viewer - ${citation.document_name} Page ${currentPage}`}
          data-testid="citation-pdf-modal"
          className="fixed inset-0 z-[70] flex items-center justify-center bg-black/75 backdrop-blur-sm p-3 sm:p-6"
        >
          <div
            className={`w-full max-w-5xl h-[88vh] rounded-2xl border shadow-2xl flex flex-col overflow-hidden ${
              theme === "dark"
                ? "bg-[#0d1322] border-slate-700 text-slate-100"
                : "bg-white border-slate-200 text-slate-900"
            }`}
          >
            {/* PDF Modal Toolbar (Inspired by Document Provenance Viewer) */}
            <div
              className={`px-4 py-3 border-b flex flex-wrap items-center justify-between gap-3 ${
                theme === "dark"
                  ? "bg-slate-900/90 border-slate-800"
                  : "bg-slate-50 border-slate-200"
              }`}
            >
              <div className="flex items-center gap-2.5 min-w-0">
                <div className="w-8 h-8 rounded-lg bg-blue-600/20 border border-blue-500/30 flex items-center justify-center text-blue-400 shrink-0">
                  <BookOpen className="w-4 h-4" />
                </div>
                <div className="min-w-0">
                  <h3 className="text-xs sm:text-sm font-bold truncate">
                    {citation.document_name}
                  </h3>
                  <p className="text-[11px] text-slate-400 truncate">
                    {citation.manufacturer} • {citation.asset_type} • Cited Page{" "}
                    <span className="text-blue-400 font-semibold">
                      {citation.page_num}
                    </span>
                  </p>
                </div>
              </div>

              {/* Page Jump & Zoom Controls */}
              <div className="flex items-center gap-2">
                <div
                  className={`flex items-center gap-1 px-2 py-1 rounded-lg border text-xs ${
                    theme === "dark"
                      ? "bg-slate-950 border-slate-800"
                      : "bg-white border-slate-200"
                  }`}
                >
                  <button
                    type="button"
                    aria-label="Previous page"
                    disabled={currentPage <= 1}
                    onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                    className="p-1 rounded hover:bg-slate-800/50 disabled:opacity-40"
                  >
                    <ChevronLeft className="w-3.5 h-3.5" />
                  </button>
                  <span
                    data-testid="pdf-current-page"
                    className="px-2 font-mono text-xs font-semibold"
                  >
                    Page {currentPage} / {numPages}
                  </span>
                  <button
                    type="button"
                    aria-label="Next page"
                    disabled={currentPage >= numPages}
                    onClick={() =>
                      setCurrentPage((p) => Math.min(numPages, p + 1))
                    }
                    className="p-1 rounded hover:bg-slate-800/50 disabled:opacity-40"
                  >
                    <ChevronRight className="w-3.5 h-3.5" />
                  </button>
                </div>

                <button
                  type="button"
                  onClick={() => setCurrentPage(citation.page_num)}
                  title={`Jump back to cited page ${citation.page_num}`}
                  className="hidden sm:inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-blue-600/20 border border-blue-500/30 text-blue-300 hover:bg-blue-600/30 text-xs font-medium transition"
                >
                  <RotateCcw className="w-3 h-3" />
                  <span>Cited p.{citation.page_num}</span>
                </button>

                <div
                  className={`hidden md:flex items-center gap-1 px-2 py-1 rounded-lg border text-xs ${
                    theme === "dark"
                      ? "bg-slate-950 border-slate-800"
                      : "bg-white border-slate-200"
                  }`}
                >
                  <button
                    type="button"
                    aria-label="Zoom out"
                    onClick={() => setScale((s) => Math.max(0.6, +(s - 0.15).toFixed(2)))}
                    className="p-1 rounded hover:bg-slate-800/50"
                  >
                    <ZoomOut className="w-3.5 h-3.5" />
                  </button>
                  <span className="px-1.5 font-mono text-[11px]">
                    {Math.round(scale * 100)}%
                  </span>
                  <button
                    type="button"
                    aria-label="Zoom in"
                    onClick={() => setScale((s) => Math.min(2.0, +(s + 0.15).toFixed(2)))}
                    className="p-1 rounded hover:bg-slate-800/50"
                  >
                    <ZoomIn className="w-3.5 h-3.5" />
                  </button>
                </div>

                <button
                  type="button"
                  aria-label="Close PDF viewer"
                  onClick={() => setModalOpen(false)}
                  className="p-1.5 rounded-lg border border-slate-700/60 hover:bg-rose-500/20 hover:text-rose-300 transition"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            </div>

            {/* Split Body: Embedded PDF Page Canvas + Verified Grounding Excerpt */}
            <div className="flex-1 grid grid-cols-1 lg:grid-cols-12 min-h-0">
              <div
                className={`lg:col-span-8 overflow-auto flex justify-center p-4 ${
                  theme === "dark" ? "bg-[#090d16]" : "bg-slate-100"
                }`}
              >
                {loadingPdf && (
                  <div className="flex flex-col items-center justify-center gap-2 text-xs text-slate-400">
                    <div className="w-7 h-7 border-2 border-blue-500 border-t-transparent rounded-full animate-spin" />
                    <span>Loading {citation.document_name} (Page {citation.page_num})...</span>
                  </div>
                )}

                {!loadingPdf && pdfError && (
                  <div className="max-w-md my-auto p-5 rounded-xl border border-amber-500/30 bg-amber-500/10 text-xs space-y-2">
                    <div className="font-bold text-amber-300">
                      PDF Preview Unavailable ({pdfError})
                    </div>
                    <p className="text-slate-300 leading-relaxed">
                      Verified reference: <strong>{citation.document_name}</strong> —{" "}
                      <strong>Page {citation.page_num}</strong>. Inspect the grounded
                      technical excerpt in the side panel.
                    </p>
                  </div>
                )}

                {!loadingPdf && !pdfError && pdfBlobUrl && (
                  <PdfDocument
                    file={pdfBlobUrl}
                    onLoadSuccess={({ numPages: total }) => {
                      setNumPages(total);
                      setCurrentPage(
                        Math.min(Math.max(1, citation.page_num), total)
                      );
                    }}
                    onLoadError={(err) =>
                      setPdfError(err?.message || "Could not parse PDF document.")
                    }
                    loading={
                      <div className="text-xs text-slate-400 py-8">
                        Rendering PDF document...
                      </div>
                    }
                  >
                    <PdfPage
                      pageNumber={currentPage}
                      scale={scale}
                      renderTextLayer={false}
                      renderAnnotationLayer={false}
                      className="shadow-2xl rounded-lg overflow-hidden"
                    />
                  </PdfDocument>
                )}
              </div>

              {/* Provenance Excerpt Side Panel */}
              <div
                className={`lg:col-span-4 border-t lg:border-t-0 lg:border-l p-4 overflow-y-auto space-y-4 ${
                  theme === "dark"
                    ? "bg-[#0e1526] border-slate-800"
                    : "bg-slate-50 border-slate-200"
                }`}
              >
                <div className="flex items-center gap-2 text-xs font-bold text-emerald-400">
                  <ShieldCheck className="w-4 h-4" />
                  <span>Verified Equipment Provenance</span>
                </div>

                <div
                  className={`p-3 rounded-xl border text-xs space-y-1.5 ${
                    theme === "dark"
                      ? "bg-slate-950/70 border-slate-800"
                      : "bg-white border-slate-200"
                  }`}
                >
                  <div className="flex justify-between">
                    <span className="text-slate-400">Manual ID:</span>
                    <span className="font-mono font-semibold">
                      {citation.manual_id || "OEM-CATALOG"}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Cited Page:</span>
                    <span className="font-mono font-bold text-blue-400">
                      Page {citation.page_num}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Relevance:</span>
                    <span className="font-mono font-semibold text-emerald-400">
                      {similarityPct}%
                    </span>
                  </div>
                </div>

                <div className="space-y-1.5">
                  <h4 className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
                    Grounded Manual Excerpt
                  </h4>
                  <blockquote
                    className={`p-3.5 rounded-xl border text-xs leading-relaxed whitespace-pre-wrap ${
                      theme === "dark"
                        ? "bg-slate-900/90 border-slate-700/70 text-slate-200"
                        : "bg-white border-slate-200 text-slate-800"
                    }`}
                  >
                    {citation.excerpt ||
                      "No excerpt snippet recorded for this citation."}
                  </blockquote>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
