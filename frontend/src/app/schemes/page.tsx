"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  RefreshCw,
  ExternalLink,
  CheckCircle2,
  AlertCircle,
  XCircle,
  ShieldAlert,
  AlertTriangle,
  Search,
} from "lucide-react";
import { MobileShell } from "@/components/MobileShell";
import { useApp } from "@/components/AppProvider";
import { apiFetch } from "@/lib/api";

interface SectorItem {
  id: string;
  code: string;
  name_translations: Record<string, string>;
}

interface SchemeSummary {
  id: string;
  code: string;
  sector_code: string | null;
  sector_names: Record<string, string> | null;
  title_translations: Record<string, string>;
  description_translations: Record<string, string>;
  benefit_summary_translations: Record<string, string>;
  department: string;
  level: string;
  state: string | null;
  beneficiary_types: string[];
  official_url: string;
  verification_status: string;
  verified_at: string | null;
}

interface EligibilityResult {
  scheme_id: string;
  scheme_code: string;
  status: string;
}

const STATUS_BADGE: Record<string, { labelKey: string; fallback: string; cls: string; icon: typeof CheckCircle2 }> = {
  potential_match: { labelKey: "status_match", fallback: "Match", cls: "bg-[#E3F1E8] text-[#14452B] border border-[#14452B]", icon: CheckCircle2 },
  needs_information: { labelKey: "status_needs_info", fallback: "Needs Info", cls: "bg-[#FEF3C7] text-[#92400E] border border-[#D97706]", icon: AlertCircle },
  not_matched: { labelKey: "status_not_matched", fallback: "Not Matched", cls: "bg-[#EFECE3] text-[#46544B] border border-[#D4CEC0]", icon: XCircle },
  requires_official_verification: { labelKey: "status_verify", fallback: "Verify Officially", cls: "bg-blue-50 text-blue-900 border border-blue-400", icon: ShieldAlert },
};

export default function SchemesPage() {
  const { lang, t } = useApp();
  const [sectors, setSectors] = useState<SectorItem[]>([]);
  const [beneficiaryTypes, setBeneficiaryTypes] = useState<string[]>([]);
  const [schemes, setSchemes] = useState<SchemeSummary[]>([]);
  const [eligMap, setEligMap] = useState<Record<string, EligibilityResult>>({});

  const [sectorFilter, setSectorFilter] = useState<string>("");
  const [levelFilter, setLevelFilter] = useState<string>("");
  const [stateFilter, setStateFilter] = useState<string>("");
  const [beneficiaryFilter, setBeneficiaryFilter] = useState<string>("");
  const [eligFilter, setEligFilter] = useState<string>("");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [showUnverified, setShowUnverified] = useState<boolean>(false);

  const [matching, setMatching] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<SectorItem[]>("/api/v1/schemes/sectors").then(setSectors).catch(() => undefined);
    apiFetch<string[]>("/api/v1/schemes/beneficiary-types").then(setBeneficiaryTypes).catch(() => undefined);
    apiFetch<EligibilityResult[]>("/api/v1/schemes/eligibility-results")
      .then((rows) => {
        const m: Record<string, EligibilityResult> = {};
        rows.forEach((r) => (m[r.scheme_id] = r));
        setEligMap(m);
      })
      .catch(() => undefined);
  }, []);

  useEffect(() => {
    const params = new URLSearchParams();
    if (sectorFilter) params.set("sector", sectorFilter);
    if (levelFilter) params.set("level", levelFilter);
    if (stateFilter.trim()) params.set("state", stateFilter.trim());
    if (beneficiaryFilter) params.set("beneficiary_type", beneficiaryFilter);
    if (searchQuery.trim()) params.set("q", searchQuery.trim());
    if (showUnverified) {
      params.set("include_unverified", "true");
      params.set("include_expired", "true");
    }
    apiFetch<SchemeSummary[]>(`/api/v1/schemes?${params.toString()}`)
      .then(setSchemes)
      .catch(() => undefined);
  }, [sectorFilter, levelFilter, stateFilter, beneficiaryFilter, searchQuery, showUnverified]);

  async function runMatch() {
    setMatching(true);
    setError(null);
    try {
      const rows = await apiFetch<EligibilityResult[]>(
        `/api/v1/schemes/match?include_unverified=${showUnverified}&include_expired=${showUnverified}`,
        { method: "POST" }
      );
      const m: Record<string, EligibilityResult> = {};
      rows.forEach((r) => (m[r.scheme_id] = r));
      setEligMap(m);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not run eligibility check");
    } finally {
      setMatching(false);
    }
  }

  const displayed = schemes.filter((s) => {
    if (!eligFilter) return true;
    return eligMap[s.id]?.status === eligFilter;
  });

  return (
    <MobileShell title={t("schemes", "Yojana Mitra")} subtitle={`${sectors.length} Sectors • Central, State & UT`}>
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

        {/* Multi-Sector & Beneficiary Filters */}
        <section className="bg-white rounded-xl border-2 border-[#D4CEC0] p-3.5 space-y-3">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            <div className="relative">
              <Search className="w-4 h-4 text-[#46544B] absolute left-3 top-3" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search schemes or departments..."
                className="w-full pl-9 pr-3 py-2 rounded-lg border border-[#D4CEC0] bg-[#F9F7F1] text-sm"
              />
            </div>
            <input
              type="text"
              aria-label="Filter by state or UT"
              value={stateFilter}
              onChange={(e) => setStateFilter(e.target.value)}
              placeholder="Filter by State / UT (e.g. Maharashtra, Delhi)"
              className="w-full px-3 py-2 rounded-lg border border-[#D4CEC0] bg-[#F9F7F1] text-sm"
            />
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            <select
              aria-label="Filter by sector"
              value={sectorFilter}
              onChange={(e) => setSectorFilter(e.target.value)}
              className="px-2.5 py-2 rounded-lg border border-[#D4CEC0] bg-[#F9F7F1] text-xs font-bold"
            >
              <option value="">All Sectors ({sectors.length})</option>
              {sectors.map((sec) => (
                <option key={sec.id} value={sec.code}>
                  {sec.name_translations[lang] || sec.name_translations.en || sec.code}
                </option>
              ))}
            </select>

            <select
              aria-label="Filter by government level"
              value={levelFilter}
              onChange={(e) => setLevelFilter(e.target.value)}
              className="px-2.5 py-2 rounded-lg border border-[#D4CEC0] bg-[#F9F7F1] text-xs font-bold"
            >
              <option value="">Central, State &amp; UT</option>
              <option value="central">{t("filter_central", "Central")}</option>
              <option value="state">{t("filter_state", "State")}</option>
              <option value="ut">Union Territory (UT)</option>
            </select>

            <select
              aria-label="Filter by beneficiary"
              value={beneficiaryFilter}
              onChange={(e) => setBeneficiaryFilter(e.target.value)}
              className="px-2.5 py-2 rounded-lg border border-[#D4CEC0] bg-[#F9F7F1] text-xs font-bold capitalize"
            >
              <option value="">All Beneficiaries</option>
              {beneficiaryTypes.map((bt) => (
                <option key={bt} value={bt}>
                  {bt.replace(/_/g, " ")}
                </option>
              ))}
            </select>

            <select
              aria-label="Filter by eligibility"
              value={eligFilter}
              onChange={(e) => setEligFilter(e.target.value)}
              className="px-2.5 py-2 rounded-lg border border-[#D4CEC0] bg-[#F9F7F1] text-xs font-bold"
            >
              <option value="">All Eligibility</option>
              <option value="potential_match">Potential Match</option>
              <option value="needs_information">Needs Information</option>
              <option value="not_matched">Not Matched</option>
              <option value="requires_official_verification">Verify Officially</option>
            </select>
          </div>

          <label className="flex items-center gap-2 text-xs font-semibold text-[#46544B] cursor-pointer">
            <input
              type="checkbox"
              checked={showUnverified}
              onChange={(e) => setShowUnverified(e.target.checked)}
              className="rounded border-[#D4CEC0]"
            />
            <span>Include unverified &amp; expired schemes (shown with warning banners)</span>
          </label>
        </section>

        {error && (
          <div role="alert" className="text-sm font-semibold text-red-900 bg-red-50 border border-red-300 p-3 rounded-lg">
            {error}
          </div>
        )}

        <div className="text-xs font-bold text-[#46544B] tabular-nums">
          Showing {displayed.length} scheme(s)
        </div>

        <div className="space-y-3">
          {displayed.map((s) => {
            const er = eligMap[s.id];
            const badge = er ? STATUS_BADGE[er.status] : null;
            const BadgeIcon = badge?.icon;
            const isOutdatedOrUnverified = s.verification_status !== "verified";

            return (
              <Link
                key={s.id}
                href={`/schemes/${s.id}`}
                className="block bg-white rounded-xl border-2 border-[#D4CEC0] p-4 space-y-2 hover:border-[#14452B] transition-colors"
              >
                {isOutdatedOrUnverified && (
                  <div className="flex items-center gap-1.5 px-2.5 py-1.5 rounded bg-[#FEF3C7] border border-[#D97706] text-[#92400E] text-xs font-extrabold">
                    <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
                    <span>
                      {s.verification_status === "expired"
                        ? "EXPIRED / OUTDATED: Kept for reference only."
                        : "UNVERIFIED: Confirm status on official government portal."}
                    </span>
                  </div>
                )}

                <div className="flex items-start justify-between gap-2">
                  <div className="space-y-1">
                    {s.sector_names && (
                      <span className="inline-block px-2 py-0.5 rounded bg-[#EFECE3] text-[#18211B] text-[11px] font-bold">
                        {s.sector_names[lang] || s.sector_names.en || s.sector_code}
                      </span>
                    )}
                    <h2 className="font-extrabold text-base text-[#18211B]">
                      {s.title_translations[lang] || s.title_translations.en || s.code}
                    </h2>
                  </div>
                  {badge && BadgeIcon && (
                    <span className={`inline-flex items-center gap-1 px-2.5 py-1 rounded text-xs font-extrabold shrink-0 ${badge.cls}`}>
                      <BadgeIcon className="w-3.5 h-3.5" />
                      <span>{t(badge.labelKey, badge.fallback)}</span>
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
                  <span className="inline-flex items-center gap-1 font-semibold text-[#46544B] uppercase">
                    <span>{s.level === "central" ? "Central" : `${s.level}: ${s.state || ""}`}</span>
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
