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
  potential_match: { label: "Potential Match", cls: "bg-[#E6F2EB] text-[#1F5E3B]", icon: CheckCircle2 },
  needs_information: { label: "Needs Info", cls: "bg-amber-100 text-amber-900", icon: AlertCircle },
  not_matched: { label: "Not Matched", cls: "bg-stone-200 text-stone-700", icon: XCircle },
  requires_official_verification: {
    label: "Verify Officially",
    cls: "bg-blue-100 text-blue-900",
    icon: ShieldAlert,
  },
};

export default function SchemesPage() {
  const { lang } = useApp();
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
    <MobileShell title="Yojana Mitra">
      <div className="space-y-4">
        <div className="bg-white rounded-2xl border border-[#E0DDD2] p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h1 className="font-bold text-lg text-[#1C241E]">Government Schemes</h1>
            <p className="text-xs text-[#526056]">
              Deterministic rule-based matching. Expired &amp; unverified schemes are excluded by default.
            </p>
          </div>
          <button
            type="button"
            onClick={runMatch}
            disabled={matching}
            className="px-4 py-3 rounded-xl bg-[#1F5E3B] text-white text-sm font-semibold flex items-center justify-center gap-2 shrink-0"
          >
            <RefreshCw className={`w-4 h-4 ${matching ? "animate-spin" : ""}`} />
            <span>{matching ? "Checking..." : "Check My Eligibility"}</span>
          </button>
        </div>

        <div className="flex gap-2">
          {(["all", "central", "state"] as const).map((lvl) => (
            <button
              key={lvl}
              type="button"
              onClick={() => setLevelFilter(lvl)}
              className={`px-4 py-2 rounded-xl text-sm font-semibold border capitalize ${
                levelFilter === lvl
                  ? "bg-[#1F5E3B] text-white border-[#1F5E3B]"
                  : "bg-white text-[#526056] border-[#E0DDD2]"
              }`}
            >
              {lvl}
            </button>
          ))}
        </div>

        {error && <div className="text-sm text-red-700 bg-red-50 p-3 rounded-xl">{error}</div>}

        <div className="space-y-3">
          {filtered.map((s) => {
            const er = eligMap[s.id];
            const badge = er ? STATUS_BADGE[er.status] : null;
            const BadgeIcon = badge?.icon;
            return (
              <Link
                key={s.id}
                href={`/schemes/${s.id}`}
                className="block bg-white rounded-2xl border border-[#E0DDD2] p-4 space-y-2 hover:border-[#1F5E3B] transition-colors"
              >
                <div className="flex items-start justify-between gap-2">
                  <h2 className="font-bold text-base text-[#1C241E]">
                    {s.title_translations[lang] || s.title_translations.en || s.code}
                  </h2>
                  {badge && BadgeIcon && (
                    <span className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-semibold shrink-0 ${badge.cls}`}>
                      <BadgeIcon className="w-3.5 h-3.5" />
                      <span>{badge.label}</span>
                    </span>
                  )}
                </div>

                <p className="text-sm text-[#526056]">
                  {s.description_translations[lang] || s.description_translations.en}
                </p>

                <div className="flex flex-wrap items-center justify-between gap-2 pt-1 text-xs">
                  <span className="font-semibold text-[#1F5E3B]">
                    {s.benefit_summary_translations[lang] || s.benefit_summary_translations.en}
                  </span>
                  <span className="inline-flex items-center gap-1 text-[#526056]">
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
