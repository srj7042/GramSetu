"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { ArrowLeft, ExternalLink, CheckSquare, Square, AlertTriangle } from "lucide-react";
import { MobileShell } from "@/components/MobileShell";
import { useApp } from "@/components/AppProvider";
import { apiFetch } from "@/lib/api";

interface SchemeDetail {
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
  source_last_checked_at: string | null;
  source_check_status: string | null;
  current_version: number;
  documents: {
    id: string;
    code: string;
    name_translations: Record<string, string>;
    is_mandatory: boolean;
  }[];
  versions: {
    id: string;
    version_number: number;
    change_summary: string | null;
    created_at: string;
  }[];
}

interface EligibilityResult {
  scheme_id: string;
  status: string;
  matching_criteria: { field: string; description?: Record<string, string> }[];
  failed_criteria: { field: string; reason?: string; description?: Record<string, string> }[];
  missing_information: { field: string; reason?: string }[];
  next_recommended_action: string;
  scheme_version: number;
}

export default function SchemeDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { lang, t } = useApp();
  const [scheme, setScheme] = useState<SchemeDetail | null>(null);
  const [elig, setElig] = useState<EligibilityResult | null>(null);
  const [checkedDocs, setCheckedDocs] = useState<Record<string, boolean>>({});

  useEffect(() => {
    if (!id) return;
    apiFetch<SchemeDetail>(`/api/v1/schemes/${id}`).then(setScheme).catch(() => undefined);
    apiFetch<EligibilityResult[]>("/api/v1/schemes/eligibility-results")
      .then((rows) => setElig(rows.find((r) => r.scheme_id === id) || null))
      .catch(() => undefined);
  }, [id]);

  function toggleDoc(docId: string) {
    setCheckedDocs((prev) => ({ ...prev, [docId]: !prev[docId] }));
  }

  return (
    <MobileShell title={t("schemes", "Yojana Mitra")}>
      <div className="space-y-4">
        <Link href="/schemes" className="inline-flex items-center gap-1.5 text-sm font-extrabold text-[#14452B]">
          <ArrowLeft className="w-4 h-4" />
          <span>{t("back_schemes", "Back to Yojana Mitra")}</span>
        </Link>

        {!scheme ? (
          <div className="bg-white rounded-xl border border-[#D4CEC0] p-5 text-sm text-[#46544B]">
            Loading scheme details...
          </div>
        ) : (
          <>
            {scheme.verification_status !== "verified" && (
              <div className="flex items-start gap-2.5 p-4 rounded-xl bg-[#FEF3C7] border-2 border-[#D97706] text-[#92400E] text-sm font-bold">
                <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5" />
                <span>
                  {scheme.verification_status === "expired"
                    ? "This scheme window has expired or is outdated. Verify current active schemes before applying."
                    : "This scheme is currently unverified. Please confirm details directly on the official government portal."}
                </span>
              </div>
            )}

            <section className="bg-white rounded-xl border-2 border-[#D4CEC0] p-5 space-y-3">
              <div className="flex flex-wrap items-center gap-2 text-xs font-bold text-[#46544B]">
                {scheme.sector_names && (
                  <span className="px-2 py-0.5 rounded bg-[#EFECE3] text-[#18211B]">
                    {scheme.sector_names[lang] || scheme.sector_names.en}
                  </span>
                )}
                <span>• {scheme.department}</span>
                <span>• v{scheme.current_version}</span>
                <span className="uppercase">• {scheme.level}{scheme.state ? ` (${scheme.state})` : ""}</span>
              </div>

              <h1 className="text-xl font-extrabold text-[#18211B]">
                {scheme.title_translations[lang] || scheme.title_translations.en || scheme.code}
              </h1>
              <p className="text-sm text-[#46544B] max-w-[68ch]">
                {scheme.description_translations[lang] || scheme.description_translations.en}
              </p>

              <div className="p-3.5 rounded-lg bg-[#E3F1E8] border border-[#14452B] text-[#14452B] font-extrabold text-sm">
                {scheme.benefit_summary_translations[lang] || scheme.benefit_summary_translations.en}
              </div>

              {scheme.beneficiary_types.length > 0 && (
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {scheme.beneficiary_types.map((bt) => (
                    <span key={bt} className="px-2.5 py-0.5 rounded bg-[#F9F7F1] border border-[#D4CEC0] text-xs font-bold capitalize">
                      {bt.replace(/_/g, " ")}
                    </span>
                  ))}
                </div>
              )}

              <div className="text-xs text-[#46544B] flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-[#EFECE3]">
                <span>
                  Verified: {scheme.verified_at ? new Date(scheme.verified_at).toLocaleDateString() : "Unverified"}
                  {scheme.source_check_status ? ` • Source: ${scheme.source_check_status}` : ""}
                </span>
                <a
                  href={scheme.official_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-lg bg-[#14452B] text-[#F9F7F1] font-extrabold text-xs"
                >
                  <span>{t("official_portal", "Apply on Official Portal")}</span>
                  <ExternalLink className="w-3.5 h-3.5" />
                </a>
              </div>
            </section>

            {/* Eligibility Explanation */}
            <section className="bg-white rounded-xl border-2 border-[#D4CEC0] p-5 space-y-3">
              <h2 className="font-extrabold text-base">{t("eligibility_explanation", "Eligibility Explanation")}</h2>
              {!elig ? (
                <p className="text-sm text-[#46544B]">
                  Run &ldquo;Check My Eligibility&rdquo; on the Yojana Mitra page to see your deterministic breakdown.
                </p>
              ) : (
                <div className="space-y-3 text-sm">
                  <div className="font-extrabold">
                    Status: <span className="text-[#14452B] uppercase">{elig.status.replace(/_/g, " ")}</span>
                  </div>

                  {elig.matching_criteria.length > 0 && (
                    <div>
                      <div className="font-bold text-[#14452B] mb-1">Matching Criteria</div>
                      <ul className="list-disc pl-5 space-y-1 text-[#46544B]">
                        {elig.matching_criteria.map((c, i) => (
                          <li key={i}>{c.description?.[lang] || c.description?.en || c.field}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {elig.failed_criteria.length > 0 && (
                    <div>
                      <div className="font-bold text-red-700 mb-1">Unmet Criteria</div>
                      <ul className="list-disc pl-5 space-y-1 text-red-800">
                        {elig.failed_criteria.map((c, i) => (
                          <li key={i}>{c.description?.[lang] || c.description?.en || c.reason || c.field}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {elig.missing_information.length > 0 && (
                    <div>
                      <div className="font-bold text-amber-800 mb-1">Missing Information</div>
                      <ul className="list-disc pl-5 space-y-1 text-amber-900">
                        {elig.missing_information.map((m, i) => (
                          <li key={i}>{m.reason || m.field}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  <div className="p-3 rounded-lg bg-[#F9F7F1] border border-[#D4CEC0] text-xs">
                    <strong>Next Recommended Action:</strong> {elig.next_recommended_action}
                  </div>
                </div>
              )}
            </section>

            {/* Document Checklist */}
            <section className="bg-white rounded-xl border-2 border-[#D4CEC0] p-5 space-y-3">
              <h2 className="font-extrabold text-base">{t("document_checklist", "Document Checklist")}</h2>
              {scheme.documents.length === 0 ? (
                <p className="text-sm text-[#46544B]">Check official portal for document requirements.</p>
              ) : (
                <div className="space-y-2">
                  {scheme.documents.map((doc) => {
                    const checked = !!checkedDocs[doc.id];
                    return (
                      <button
                        key={doc.id}
                        type="button"
                        onClick={() => toggleDoc(doc.id)}
                        className="w-full flex items-center gap-3 p-3 rounded-lg border border-[#D4CEC0] bg-[#F9F7F1] text-left"
                      >
                        {checked ? (
                          <CheckSquare className="w-5 h-5 text-[#14452B] shrink-0" />
                        ) : (
                          <Square className="w-5 h-5 text-[#46544B] shrink-0" />
                        )}
                        <div className="flex-1 text-sm font-semibold">
                          {doc.name_translations[lang] || doc.name_translations.en || doc.code}
                        </div>
                        <span className="text-xs font-bold text-[#46544B]">
                          {doc.is_mandatory ? "Required" : "Optional"}
                        </span>
                      </button>
                    );
                  })}
                </div>
              )}
            </section>

            {/* Version History */}
            {scheme.versions?.length > 0 && (
              <section className="bg-white rounded-xl border border-[#D4CEC0] p-4 space-y-2">
                <h2 className="font-extrabold text-sm text-[#18211B]">Version History</h2>
                <div className="space-y-1.5 text-xs text-[#46544B]">
                  {scheme.versions.map((v) => (
                    <div key={v.id} className="flex justify-between gap-2 py-1 border-b border-[#EFECE3] last:border-0">
                      <span className="font-bold">v{v.version_number}: {v.change_summary || "Update"}</span>
                      <span>{new Date(v.created_at).toLocaleDateString()}</span>
                    </div>
                  ))}
                </div>
              </section>
            )}
          </>
        )}
      </div>
    </MobileShell>
  );
}
