"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Camera, AlertTriangle, Send, WifiOff, RefreshCw, ShieldCheck, ExternalLink, MessageCircle, Trash2 } from "lucide-react";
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
  const { lang, t, isOnline } = useApp();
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

  function cropName(code: string) {
    const found = crops.find((c) => c.code.toLowerCase() === code.toLowerCase());
    return found?.name_translations?.[lang] || found?.name_translations?.en || code;
  }

  function statusLabel(status: string) {
    return t(`status_${status}`, status.replace(/_/g, " "));
  }

  function observationLabel(label: string) {
    if (label.toLowerCase() === "healthy") return t("label_healthy", "Healthy");
    if (label.toLowerCase() === "diseased") return t("label_diseased", "Diseased");
    return label;
  }

  function localizedWarning(item: DiagnosisItem) {
    const key = `warning_${item.status}`;
    const translated = t(key, "");
    if (translated) return translated;
    return item.uncertainty_warning;
  }

  async function loadData() {
    apiFetch<CropItem[]>("/api/v1/crops")
      .then((c) => {
        setCrops(c);
        if (c.length && !c.some((x) => x.code === selectedCrop)) setSelectedCrop(c[0].code);
      })
      .catch(() => undefined);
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

  async function handleDelete(diagnosisId: string) {
    setError(null);
    try {
      await apiFetch(`/api/v1/crop-intelligence/history/${diagnosisId}`, {
        method: "DELETE",
      });
      if (latest?.id === diagnosisId) {
        setLatest(null);
      }
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not delete record");
    }
  }

  return (
    <MobileShell title={t("crop_ai", "Smart Krishi")} subtitle={t("crop_image_check", "Crop Image Check")}>
      <div className="space-y-5">
        <form onSubmit={handleAnalyze} className="bg-white rounded-xl border-2 border-[#D4CEC0] p-5 space-y-4">
          <h1 className="font-extrabold text-lg text-[#14452B]">{t("crop_image_check", "Crop Image Check")}</h1>
          <div>
            <label htmlFor="crop-select" className="block text-sm font-bold mb-1">
              {t("select_crop", "Select Crop")}
            </label>
            <select
              id="crop-select"
              value={selectedCrop}
              onChange={(e) => setSelectedCrop(e.target.value)}
              className="w-full px-3.5 py-3 rounded-lg border border-[#D4CEC0] bg-[#F9F7F1] font-semibold"
            >
              {crops.map((c) => (
                <option key={c.id} value={c.code}>
                  {c.name_translations[lang] || c.name_translations.en || c.code}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="crop-file" className="block text-sm font-bold mb-1">
              {t("upload_photo", "Upload or Capture Leaf Photo (JPEG/PNG/WebP)")}
            </label>
            <input
              id="crop-file"
              type="file"
              accept="image/jpeg,image/png,image/webp"
              capture="environment"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="w-full text-sm file:mr-3 file:py-2.5 file:px-4 file:rounded-lg file:border-0 file:bg-[#14452B] file:text-[#F9F7F1] file:font-bold"
            />
          </div>

          <button
            type="submit"
            disabled={!file || submitting}
            className="w-full min-h-[48px] py-3.5 rounded-xl bg-[#14452B] hover:bg-[#0F3521] text-[#F9F7F1] font-extrabold flex items-center justify-center gap-2 disabled:opacity-60"
          >
            <Camera className="w-5 h-5" />
            <span>{submitting ? t("checking", "Checking...") : t("analyze_photo", "Analyze Crop Photo")}</span>
          </button>
        </form>

        {pendingRetry && (
          <div className="bg-[#FEF3C7] border-2 border-[#D97706] rounded-xl p-4 flex items-center justify-between gap-3">
            <div className="flex items-center gap-2 text-sm font-semibold text-[#18211B]">
              <WifiOff className="w-4 h-4 shrink-0 text-[#B45309]" />
              <span>Upload queued ({pendingRetry.file.name}).</span>
            </div>
            <button
              type="button"
              disabled={!isOnline}
              onClick={() => submitImage(pendingRetry.crop, pendingRetry.file)}
              className="px-3 py-2 rounded-lg bg-[#14452B] text-[#F9F7F1] text-xs font-extrabold flex items-center gap-1 disabled:opacity-50"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              <span>Retry</span>
            </button>
          </div>
        )}

        {error && (
          <div role="alert" className="text-sm font-semibold text-red-900 bg-red-50 border border-red-300 p-3 rounded-lg">
            {error}
          </div>
        )}

        {latest && (
          <section className="bg-white rounded-xl border-2 border-[#14452B] p-5 space-y-3">
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-center gap-3 min-w-0">
                {latest.thumbnail_url && (
                  <img
                    src={latest.thumbnail_url}
                    alt={latest.crop_code}
                    className="w-14 h-14 rounded-lg object-cover border border-[#D4CEC0] shrink-0"
                  />
                )}
                <div className="min-w-0">
                  <h2 className="font-extrabold text-base text-[#14452B]">
                    {cropName(latest.crop_code)} — {statusLabel(latest.status)}
                  </h2>
                  <div className="text-xs text-[#46544B] tabular-nums">
                    {new Date(latest.created_at).toLocaleString()}
                    {latest.model_version ? ` • ${t("model_label", "Model")} v${latest.model_version}` : ""}
                  </div>
                </div>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                {latest.confidence !== null && (
                  <span className="text-xs font-extrabold px-2.5 py-1 rounded bg-[#E3F1E8] text-[#14452B] border border-[#14452B] tabular-nums">
                    {(latest.confidence * 100).toFixed(1)}%
                  </span>
                )}
                <button
                  type="button"
                  onClick={() => handleDelete(latest.id)}
                  className="p-2 rounded-lg border border-red-300 text-red-700 hover:bg-red-50"
                  title={t("delete_check", "Delete")}
                  aria-label={t("delete_check", "Delete")}
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>

            {latest.predicted_label && (
              <div className="text-base font-extrabold text-[#18211B]">
                {t("observation_label", "Observation")}: {observationLabel(latest.predicted_label)}
              </div>
            )}

            {latest.quality_checks && Object.keys(latest.quality_checks).length > 0 && (
              <div className="flex flex-wrap gap-2 text-[11px] font-bold text-[#46544B] tabular-nums">
                {latest.quality_checks.width !== undefined && latest.quality_checks.height !== undefined && (
                  <span className="px-2 py-0.5 rounded bg-[#F9F7F1] border border-[#D4CEC0]">
                    {String(latest.quality_checks.width)}×{String(latest.quality_checks.height)} px
                  </span>
                )}
                <span className="px-2 py-0.5 rounded bg-[#F9F7F1] border border-[#D4CEC0]">
                  {t("focus_label", "Focus")}: {latest.quality_checks.focus_ok ? t("status_ok", "OK") : t("status_low", "Low")}
                </span>
                <span className="px-2 py-0.5 rounded bg-[#F9F7F1] border border-[#D4CEC0]">
                  {t("lighting_label", "Lighting")}: {latest.quality_checks.lighting_ok ? t("status_ok", "OK") : t("status_check", "Check")}
                </span>
              </div>
            )}

            {latest.uncertainty_warning && (
              <div className="flex items-start gap-2.5 p-3 rounded-lg bg-[#FEF3C7] border border-[#D97706] text-[#18211B] text-sm font-semibold">
                <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-[#B45309]" />
                <span>{localizedWarning(latest)}</span>
              </div>
            )}

            {latest.citations && latest.citations.length > 0 && (
              <div className="p-3.5 rounded-lg bg-[#E3F1E8] border border-[#14452B] space-y-2">
                <div className="flex items-center gap-1.5 text-sm font-extrabold text-[#14452B]">
                  <ShieldCheck className="w-4 h-4 shrink-0" />
                  <span>{t("precautions_title", "Precautions & Verified Advisories")} ({cropName(latest.crop_code)})</span>
                </div>
                <div className="space-y-2">
                  {latest.citations.map((cit, i) => (
                    <div key={i} className="bg-white rounded-lg p-3 border border-[#D4CEC0] text-xs space-y-1">
                      <p className="text-[#18211B] leading-relaxed">{cit.excerpt}</p>
                      <div className="flex items-center justify-between gap-2 pt-1 text-[11px] font-bold text-[#46544B]">
                        <span className="truncate">{cit.organization}</span>
                        {cit.original_url && (
                          <a
                            href={cit.original_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 text-[#14452B] underline shrink-0"
                          >
                            <span>{t("source_link", "Source")}</span>
                            <ExternalLink className="w-3 h-3" />
                          </a>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
                <Link
                  href="/assistant"
                  className="inline-flex items-center gap-1.5 text-xs font-extrabold text-[#14452B] underline pt-1"
                >
                  <MessageCircle className="w-3.5 h-3.5" />
                  <span>{t("ask_saathi_crop", "Ask GramSetu Saathi for guidance in Hindi / Marathi / English")}</span>
                </Link>
              </div>
            )}

            <div className="pt-3 border-t border-[#EFECE3] space-y-2">
              <label htmlFor="esc-notes" className="block text-xs font-bold text-[#46544B]">
                {t("escalate_expert", "Escalate to Agricultural Expert")}
              </label>
              <textarea
                id="esc-notes"
                rows={2}
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder={t("escalate_placeholder", "Describe symptoms (e.g. yellow stripes on lower leaves)...")}
                className="w-full px-3 py-2 rounded-lg border border-[#D4CEC0] bg-[#F9F7F1] text-sm"
              />
              <button
                type="button"
                onClick={() => handleEscalate(latest.id)}
                className="min-h-[44px] px-4 py-2.5 rounded-lg bg-[#D97706] text-[#18211B] text-sm font-extrabold inline-flex items-center gap-2"
              >
                <Send className="w-4 h-4" />
                <span>{t("send_expert", "Send to Expert")}</span>
              </button>
              {escalatedMsg && <div className="text-xs text-[#14452B] font-extrabold">{t("escalate_success", escalatedMsg)}</div>}
            </div>
          </section>
        )}

        {history.length > 0 && (
          <section className="space-y-2.5">
            <h2 className="font-extrabold text-base text-[#18211B]">
              {t("recent_checks", "Recent Checks")} ({history.length})
            </h2>
            {history.map((item) => {
              const selected = latest?.id === item.id;
              return (
                <div
                  key={item.id}
                  className={`w-full bg-white rounded-xl p-3.5 flex items-center gap-3 transition-colors ${
                    selected
                      ? "border-2 border-[#14452B] bg-[#E3F1E8]/30"
                      : "border border-[#D4CEC0] hover:border-[#14452B]"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => {
                      setLatest(item);
                      setEscalatedMsg(null);
                      window.scrollTo({ top: 0, behavior: "smooth" });
                    }}
                    className="flex-1 min-w-0 flex items-center gap-3 text-left"
                  >
                    {item.thumbnail_url && (
                      <img
                        src={item.thumbnail_url}
                        alt={item.crop_code}
                        className="w-14 h-14 rounded-lg object-cover border border-[#D4CEC0] shrink-0"
                      />
                    )}
                    <div className="min-w-0 flex-1">
                      <div className="font-bold text-sm text-[#18211B] flex items-center justify-between gap-2">
                        <span>
                          {cropName(item.crop_code)} — {statusLabel(item.status)}
                        </span>
                        {item.confidence !== null && (
                          <span className="text-xs font-extrabold text-[#14452B] tabular-nums">
                            {(item.confidence * 100).toFixed(0)}%
                          </span>
                        )}
                      </div>
                      <div className="text-xs text-[#46544B] truncate">
                        {item.predicted_label ? observationLabel(item.predicted_label) : localizedWarning(item)}
                      </div>
                    </div>
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDelete(item.id)}
                    className="p-2 rounded-lg text-red-700 hover:bg-red-50 shrink-0"
                    title={t("delete_check", "Delete")}
                    aria-label={t("delete_check", "Delete")}
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              );
            })}
          </section>
        )}
      </div>
    </MobileShell>
  );
}
