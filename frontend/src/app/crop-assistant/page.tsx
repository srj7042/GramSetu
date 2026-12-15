"use client";

import { useEffect, useState } from "react";
import { Camera, AlertTriangle, Send, WifiOff, RefreshCw } from "lucide-react";
import { MobileShell } from "@/components/MobileShell";
import { useApp } from "@/components/AppProvider";
import { apiFetch } from "@/lib/api";

interface CropItem {
  id: string;
  code: string;
  name_translations: Record<string, string>;
}

interface DiagnosisItem {
  id: string;
  crop_code: string;
  model_version: string | null;
  status: string;
  predicted_label: string | null;
  confidence: number | null;
  uncertainty_warning: string | null;
  quality_checks: Record<string, unknown>;
  citations: { organization: string; title: string; original_url: string; excerpt: string }[];
  thumbnail_url: string | null;
  created_at: string;
}

export default function CropAssistantPage() {
  const { lang, isOnline } = useApp();
  const [crops, setCrops] = useState<CropItem[]>([]);
  const [selectedCrop, setSelectedCrop] = useState("wheat");
  const [file, setFile] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [latest, setLatest] = useState<DiagnosisItem | null>(null);
  const [history, setHistory] = useState<DiagnosisItem[]>([]);
  const [notes, setNotes] = useState("");
  const [escalatedMsg, setEscalatedMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [pendingRetry, setPendingRetry] = useState<{ crop: string; file: File } | null>(null);

  async function loadData() {
    apiFetch<CropItem[]>("/api/v1/crops").then((c) => {
      setCrops(c);
      if (c.length && !c.some((x) => x.code === selectedCrop)) setSelectedCrop(c[0].code);
    }).catch(() => undefined);
    apiFetch<DiagnosisItem[]>("/api/v1/crop-intelligence/history").then(setHistory).catch(() => undefined);
  }

  useEffect(() => {
    loadData();
  }, []);

  async function submitImage(cropCode: string, imgFile: File) {
    setError(null);
    setEscalatedMsg(null);
    if (!isOnline) {
      setPendingRetry({ crop: cropCode, file: imgFile });
      setError("You are offline. Image queued in memory for retry once connection returns.");
      return;
    }
    setSubmitting(true);
    try {
      const form = new FormData();
      form.append("crop_code", cropCode);
      form.append("image", imgFile);
      const res = await apiFetch<DiagnosisItem>("/api/v1/crop-intelligence/analyze", {
        method: "POST",
        body: form,
      });
      setLatest(res);
      setPendingRetry(null);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Image analysis failed");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleAnalyze(e: React.FormEvent) {
    e.preventDefault();
    if (!file) return;
    await submitImage(selectedCrop, file);
  }

  async function handleEscalate(diagnosisId: string) {
    setEscalatedMsg(null);
    try {
      await apiFetch("/api/v1/crop-intelligence/escalate", {
        method: "POST",
        body: JSON.stringify({ diagnosis_id: diagnosisId, farmer_notes: notes.trim() || null }),
      });
      setEscalatedMsg("Escalated to agricultural expert for review.");
      setNotes("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not escalate");
    }
  }

  return (
    <MobileShell title="Smart Krishi">
      <div className="space-y-5">
        <form onSubmit={handleAnalyze} className="bg-white rounded-2xl border border-[#E0DDD2] p-5 space-y-4">
          <h1 className="font-bold text-lg text-[#1C241E]">Crop Image Check</h1>
          <div>
            <label className="block text-sm font-medium mb-1">Select Crop</label>
            <select
              value={selectedCrop}
              onChange={(e) => setSelectedCrop(e.target.value)}
              className="w-full px-3.5 py-3 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3]"
            >
              {crops.map((c) => (
                <option key={c.id} value={c.code}>
                  {c.name_translations[lang] || c.name_translations.en || c.code}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium mb-1">Upload or Capture Leaf Photo (JPEG/PNG/WebP)</label>
            <input
              type="file"
              accept="image/jpeg,image/png,image/webp"
              capture="environment"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="w-full text-sm file:mr-3 file:py-2.5 file:px-4 file:rounded-xl file:border-0 file:bg-[#E6F2EB] file:text-[#1F5E3B] file:font-semibold"
            />
          </div>

          <button
            type="submit"
            disabled={!file || submitting}
            className="w-full py-3.5 rounded-xl bg-[#1F5E3B] text-white font-semibold flex items-center justify-center gap-2 disabled:opacity-60"
          >
            <Camera className="w-5 h-5" />
            <span>{submitting ? "Checking image..." : "Analyze Crop Photo"}</span>
          </button>
        </form>

        {pendingRetry && (
          <div className="bg-amber-50 border border-amber-300 rounded-2xl p-4 flex items-center justify-between gap-3">
            <div className="flex items-center gap-2 text-sm text-amber-950">
              <WifiOff className="w-4 h-4 shrink-0" />
              <span>Upload queued ({pendingRetry.file.name}).</span>
            </div>
            <button
              type="button"
              disabled={!isOnline}
              onClick={() => submitImage(pendingRetry.crop, pendingRetry.file)}
              className="px-3 py-1.5 rounded-lg bg-amber-700 text-white text-xs font-semibold flex items-center gap-1 disabled:opacity-50"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              <span>Retry</span>
            </button>
          </div>
        )}

        {error && <div className="text-sm text-red-700 bg-red-50 border border-red-200 p-3 rounded-xl">{error}</div>}

        {latest && (
          <section className="bg-white rounded-2xl border border-[#E0DDD2] p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="font-bold text-base">Result: {latest.status.replace(/_/g, " ")}</h2>
              {latest.confidence !== null && (
                <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-[#E6F2EB] text-[#1F5E3B]">
                  {(latest.confidence * 100).toFixed(1)}%
                </span>
              )}
            </div>

            {latest.predicted_label && (
              <div className="text-base font-semibold text-[#1C241E]">
                Observation: {latest.predicted_label}
              </div>
            )}

            {latest.uncertainty_warning && (
              <div className="flex items-start gap-2 p-3 rounded-xl bg-amber-50 border border-amber-200 text-amber-950 text-sm">
                <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                <span>{latest.uncertainty_warning}</span>
              </div>
            )}

            <div className="pt-2 border-t border-[#E0DDD2] space-y-2">
              <label className="block text-xs font-semibold text-[#526056]">
                Escalate to Agricultural Expert
              </label>
              <textarea
                rows={2}
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Describe symptoms (e.g. yellow stripes on lower leaves)..."
                className="w-full px-3 py-2 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3] text-sm"
              />
              <button
                type="button"
                onClick={() => handleEscalate(latest.id)}
                className="px-4 py-2.5 rounded-xl bg-amber-700 text-white text-sm font-semibold inline-flex items-center gap-2"
              >
                <Send className="w-4 h-4" />
                <span>Send to Expert</span>
              </button>
              {escalatedMsg && <div className="text-xs text-[#1F5E3B] font-semibold">{escalatedMsg}</div>}
            </div>
          </section>
        )}

        {history.length > 0 && (
          <section className="space-y-2.5">
            <h2 className="font-bold text-base">Recent Checks</h2>
            {history.map((item) => (
              <div key={item.id} className="bg-white rounded-2xl border border-[#E0DDD2] p-3.5 flex items-center gap-3">
                {item.thumbnail_url && (
                  <img
                    src={item.thumbnail_url}
                    alt={item.crop_code}
                    className="w-14 h-14 rounded-xl object-cover border border-[#E0DDD2] shrink-0"
                  />
                )}
                <div className="min-w-0 flex-1">
                  <div className="font-semibold text-sm capitalize">
                    {item.crop_code} — {item.status.replace(/_/g, " ")}
                  </div>
                  <div className="text-xs text-[#526056] truncate">
                    {item.predicted_label || item.uncertainty_warning}
                  </div>
                </div>
              </div>
            ))}
          </section>
        )}
      </div>
    </MobileShell>
  );
}
