"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { ArrowLeft, ExternalLink, CheckSquare, Square } from "lucide-react";
import { MobileShell } from "@/components/MobileShell";
import { useApp } from "@/components/AppProvider";
import { apiFetch } from "@/lib/api";

interface SchemeDetail {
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
  current_version: number;
  documents: {
    id: string;
    code: string;
    name_translations: Record<string, string>;
    is_mandatory: boolean;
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
  const { lang } = useApp();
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
    <MobileShell title="Scheme Details">
      <div className="space-y-4">
        <Link href="/schemes" className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#1F5E3B]">
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Yojana Mitra</span>
        </Link>

        {!scheme ? (
          <div className="bg-white rounded-2xl border border-[#E0DDD2] p-5 text-sm text-[#526056]">
            Loading scheme details...
          </div>
        ) : (
          <>
            <section className="bg-white rounded-2xl border border-[#E0DDD2] p-5 space-y-3">
              <div className="text-xs font-semibold text-[#526056]">
                {scheme.department} • v{scheme.current_version} • {scheme.verification_status}
              </div>
              <h1 className="text-xl font-bold text-[#1C241E]">
                {scheme.title_translations[lang] || scheme.title_translations.en || scheme.code}
              </h1>
              <p className="text-sm text-[#526056]">
                {scheme.description_translations[lang] || scheme.description_translations.en}
              </p>
              <div className="p-3 rounded-xl bg-[#E6F2EB] text-[#1F5E3B] font-semibold text-sm">
                Benefit: {scheme.benefit_summary_translations[lang] || scheme.benefit_summary_translations.en}
              </div>
              <div className="text-xs text-[#526056] flex flex-wrap items-center justify-between gap-2 pt-1">
                <span>
                  Verified:{" "}
                  {scheme.verified_at ? new Date(scheme.verified_at).toLocaleDateString() : "Unverified"}
                </span>
                <a
                  href={scheme.official_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 font-semibold text-[#1F5E3B] underline"
                >
                  <span>Official Source Portal</span>
                  <ExternalLink className="w-3.5 h-3.5" />
                </a>
              </div>
            </section>

            {/* Eligibility Explanation */}
            <section className="bg-white rounded-2xl border border-[#E0DDD2] p-5 space-y-3">
              <h2 className="font-bold text-base">Eligibility Explanation</h2>
              {!elig ? (
                <p className="text-sm text-[#526056]">
                  Run &ldquo;Check My Eligibility&rdquo; on the Schemes page to see your deterministic breakdown.
                </p>
              ) : (
                <div className="space-y-3 text-sm">
                  <div className="font-semibold">
                    Status: <span className="text-[#1F5E3B] uppercase">{elig.status.replace(/_/g, " ")}</span>
                  </div>

                  {elig.matching_criteria.length > 0 && (
                    <div>
                      <div className="font-semibold text-[#1F5E3B] mb-1">Matching Criteria</div>
                      <ul className="list-disc pl-5 space-y-1 text-[#526056]">
                        {elig.matching_criteria.map((c, i) => (
                          <li key={i}>
                            {c.description?.[lang] || c.description?.en || c.field}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {elig.failed_criteria.length > 0 && (
                    <div>
                      <div className="font-semibold text-red-700 mb-1">Failed Criteria</div>
                      <ul className="list-disc pl-5 space-y-1 text-red-800">
                        {elig.failed_criteria.map((c, i) => (
                          <li key={i}>
                            {c.description?.[lang] || c.description?.en || c.reason || c.field}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {elig.missing_information.length > 0 && (
                    <div>
                      <div className="font-semibold text-amber-800 mb-1">Missing Information</div>
                      <ul className="list-disc pl-5 space-y-1 text-amber-900">
                        {elig.missing_information.map((m, i) => (
                          <li key={i}>{m.reason || m.field}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  <div className="p-3 rounded-xl bg-[#FAF8F3] border border-[#E0DDD2] text-xs">
                    <strong>Next Recommended Action:</strong> {elig.next_recommended_action}
                  </div>
                </div>
              )}
            </section>

            {/* Interactive Document Checklist */}
            <section className="bg-white rounded-2xl border border-[#E0DDD2] p-5 space-y-3">
              <h2 className="font-bold text-base">Document Checklist</h2>
              {scheme.documents.length === 0 ? (
                <p className="text-sm text-[#526056]">No documents listed for this scheme.</p>
              ) : (
                <div className="space-y-2">
                  {scheme.documents.map((doc) => {
                    const checked = !!checkedDocs[doc.id];
                    return (
                      <button
                        key={doc.id}
                        type="button"
                        onClick={() => toggleDoc(doc.id)}
                        className="w-full flex items-center gap-3 p-3 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3] text-left"
                      >
                        {checked ? (
                          <CheckSquare className="w-5 h-5 text-[#1F5E3B] shrink-0" />
                        ) : (
                          <Square className="w-5 h-5 text-[#526056] shrink-0" />
                        )}
                        <div className="flex-1 text-sm font-medium">
                          {doc.name_translations[lang] || doc.name_translations.en || doc.code}
                        </div>
                        <span className="text-xs text-[#526056]">
                          {doc.is_mandatory ? "Required" : "Optional"}
                        </span>
                      </button>
                    );
                  })}
                </div>
              )}
            </section>
          </>
        )}
      </div>
    </MobileShell>
  );
}
