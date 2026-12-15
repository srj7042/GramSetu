"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { RefreshCw, ExternalLink, CheckCircle2, AlertCircle, XCircle, ShieldAlert } from "lucide-react";
import { MobileShell } from "@/components/MobileShell";
import { useApp } from "@/components/AppProvider";
import { apiFetch } from "@/lib/api";

interface SchemeSummary {
  id: string;
  code: string;
  title_translations: Record<string, string>;
  description_translations: Record<string, string>;
  benefit_summary_translations: Record<string, string>;
  department: string;
  level: string;
  state: string | null;
  official_url: string;
  verification_status: string;
  verified_at: string | null;
}

interface EligibilityResult {
  scheme_id: string;
  scheme_code: string;
  scheme_title: Record<string, string>;
  scheme_version: number;
  verification_status: string;
  official_source: string;
  status: string;
  matching_criteria: unknown[];
  failed_criteria: unknown[];
  missing_information: unknown[];
  next_recommended_action: string;
}

const STATUS_BADGE: Record<string, { label: string; cls: string; icon: typeof CheckCircle2 }> = {
  potential_match: { label: "Match", cls: "bg-[#E3F1E8] text-[#14452B] border border-[#14452B]", icon: CheckCircle2 },
  needs_information: { label: "Needs Info", cls: "bg-[#FEF3C7] text-[#92400E] border border-[#D97706]", icon: AlertCircle },
  not_matched: { label: "Not Matched", cls: "bg-[#EFECE3] text-[#46544B] border border-[#D4CEC0]", icon: XCircle },
  requires_official_verification: {
    label: "Verify Officially",
    cls: "bg-blue-50 text-blue-900 border border-blue-400",
    icon: ShieldAlert,
  },
};

export default function SchemesPage() {
  const { lang, t } = useApp();
  const [schemes, setSchemes] = useState<SchemeSummary[]>([]);
  const [eligMap, setEligMap] = useState<Record<string, EligibilityResult>>({});
  const [levelFilter, setLevelFilter] = useState<"all" | "central" | "state">("all");
  const [matching, setMatching] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<SchemeSummary[]>("/api/v1/schemes").then(setSchemes).catch(() => undefined);
    apiFetch<EligibilityResult[]>("/api/v1/schemes/eligibility-results")
      .then((rows) => {
        const m: Record<string, EligibilityResult> = {};
        rows.forEach((r) => (m[r.scheme_id] = r));
        setEligMap(m);
      })
      .catch(() => undefined);
  }, []);

  async function runMatch() {
    setMatching(true);
    setError(null);
    try {
      const rows = await apiFetch<EligibilityResult[]>("/api/v1/schemes/match", { method: "POST" });
      const m: Record<string, EligibilityResult> = {};
      rows.forEach((r) => (m[r.scheme_id] = r));
      setEligMap(m);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not run eligibility check");
    } finally {
      setMatching(false);
    }
  }

  const filtered = schemes.filter((s) => (levelFilter === "all" ? true : s.level === levelFilter));

  return (
    <MobileShell title={t("schemes", "Yojana Mitra")} subtitle={t("cap_yojana_title", "Verified Government Schemes")}>
      <div className="space-y-4">
        <div className="bg-[#D97706] text-[#18211B] rounded-xl border-2 border-[#B45309] p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h1 className="font-extrabold text-lg">{t("schemes", "Yojana Mitra")}</h1>
            <p className="text-xs font-semibold text-[#2A1D06]">
              {t("deterministic_note", "Expired & unverified schemes are excluded by default.")}
            </p>
          </div>
          <button
            type="button"
            onClick={runMatch}
            disabled={matching}
            className="min-h-[44px] px-4 py-2.5 rounded-lg bg-[#14452B] hover:bg-[#0F3521] text-[#F9F7F1] text-sm font-extrabold flex items-center justify-center gap-2 shrink-0"
          >
            <RefreshCw className={`w-4 h-4 ${matching ? "animate-spin" : ""}`} />
            <span>{matching ? t("checking", "Checking...") : t("check_eligibility", "Check My Eligibility")}</span>
          </button>
        </div>

        <div className="flex gap-2">
          {(["all", "central", "state"] as const).map((lvl) => (
            <button
              key={lvl}
              type="button"
              onClick={() => setLevelFilter(lvl)}
              className={`min-h-[40px] px-4 py-2 rounded-lg text-sm font-bold border-2 capitalize ${
                levelFilter === lvl
                  ? "bg-[#14452B] text-[#F9F7F1] border-[#14452B]"
                  : "bg-white text-[#46544B] border-[#D4CEC0]"
              }`}
            >
              {t(`filter_${lvl}`, lvl)}
            </button>
          ))}
        </div>

        {error && (
          <div role="alert" className="text-sm font-semibold text-red-900 bg-red-50 border border-red-300 p-3 rounded-lg">
            {error}
          </div>
        )}

        <div className="space-y-3">
          {filtered.map((s) => {
            const er = eligMap[s.id];
            const badge = er ? STATUS_BADGE[er.status] : null;
            const BadgeIcon = badge?.icon;
            return (
              <Link
                key={s.id}
                href={`/schemes/${s.id}`}
                className="block bg-white rounded-xl border-2 border-[#D4CEC0] p-4 space-y-2 hover:border-[#14452B] transition-colors"
              >
                <div className="flex items-start justify-between gap-2">
                  <h2 className="font-extrabold text-base text-[#18211B]">
                    {s.title_translations[lang] || s.title_translations.en || s.code}
                  </h2>
                  {badge && BadgeIcon && (
                    <span className={`inline-flex items-center gap-1 px-2.5 py-1 rounded text-xs font-extrabold shrink-0 ${badge.cls}`}>
                      <BadgeIcon className="w-3.5 h-3.5" />
                      <span>{badge.label}</span>
                    </span>
                  )}
                </div>

                <p className="text-sm text-[#46544B] max-w-[68ch]">
                  {s.description_translations[lang] || s.description_translations.en}
                </p>

                <div className="flex flex-wrap items-center justify-between gap-2 pt-1.5 border-t border-[#EFECE3] text-xs">
                  <span className="font-extrabold text-[#14452B] tabular-nums">
                    {s.benefit_summary_translations[lang] || s.benefit_summary_translations.en}
                  </span>
                  <span className="inline-flex items-center gap-1 font-semibold text-[#46544B]">
                    <span>{s.level === "central" ? "Central" : s.state || "State"}</span>
                    <ExternalLink className="w-3 h-3" />
                  </span>
                </div>
              </Link>
            );
          })}
        </div>
      </div>
    </MobileShell>
  );
}
