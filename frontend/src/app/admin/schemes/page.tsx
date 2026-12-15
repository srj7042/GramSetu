"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { RefreshCw } from "lucide-react";
import { MobileShell } from "@/components/MobileShell";
import { apiFetch } from "@/lib/api";

interface SectorItem {
  id: string;
  code: string;
  name_translations: Record<string, string>;
}

interface SchemeRow {
  id: string;
  code: string;
  title_translations: Record<string, string>;
  verification_status: string;
  source_check_status: string | null;
  source_check_http_status: number | null;
}

interface AuditItem {
  id: string;
  action: string;
  entity_type: string;
  entity_id: string;
  created_at: string;
}

export default function AdminSchemesPage() {
  const [sectors, setSectors] = useState<SectorItem[]>([]);
  const [schemes, setSchemes] = useState<SchemeRow[]>([]);
  const [logs, setLogs] = useState<AuditItem[]>([]);

  // New Sector form
  const [secCode, setSecCode] = useState("");
  const [secNameEn, setSecNameEn] = useState("");

  // New Scheme form
  const [code, setCode] = useState("");
  const [sectorId, setSectorId] = useState("");
  const [titleEn, setTitleEn] = useState("");
  const [descEn, setDescEn] = useState("");
  const [benefitEn, setBenefitEn] = useState("");
  const [department, setDepartment] = useState("");
  const [level, setLevel] = useState<"central" | "state" | "ut">("central");
  const [stateName, setStateName] = useState("");
  const [beneficiaries, setBeneficiaries] = useState("farmer, household");
  const [officialUrl, setOfficialUrl] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function loadAll() {
    apiFetch<SectorItem[]>("/api/v1/schemes/sectors").then((s) => {
      setSectors(s);
      if (s.length && !sectorId) setSectorId(s[0].id);
    }).catch(() => undefined);
    apiFetch<SchemeRow[]>("/api/v1/schemes?include_unverified=true&include_expired=true").then(setSchemes).catch(() => undefined);
    apiFetch<AuditItem[]>("/api/v1/admin/audit-logs").then(setLogs).catch(() => undefined);
  }

  useEffect(() => {
    loadAll();
  }, []);

  async function handleCreateSector(e: React.FormEvent) {
    e.preventDefault();
    setMsg(null);
    setError(null);
    try {
      await apiFetch("/api/v1/admin/sectors", {
        method: "POST",
        body: JSON.stringify({
          code: secCode.trim(),
          name_translations: { en: secNameEn.trim() },
          display_order: sectors.length + 1,
        }),
      });
      setMsg("New sector added dynamically.");
      setSecCode("");
      setSecNameEn("");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create sector");
    }
  }

  async function handleCreateScheme(e: React.FormEvent) {
    e.preventDefault();
    setMsg(null);
    setError(null);
    try {
      await apiFetch("/api/v1/admin/schemes", {
        method: "POST",
        body: JSON.stringify({
          code: code.trim(),
          sector_id: sectorId || null,
          title_translations: { en: titleEn.trim() },
          description_translations: { en: descEn.trim() },
          benefit_summary_translations: { en: benefitEn.trim() },
          department: department.trim(),
          level,
          state: level !== "central" ? stateName.trim() : null,
          beneficiary_types: beneficiaries.split(",").map((x) => x.trim()).filter(Boolean),
          official_url: officialUrl.trim(),
          verification_status: "verified",
        }),
      });
      setMsg("Scheme created and audited.");
      setCode("");
      setTitleEn("");
      setDescEn("");
      setBenefitEn("");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed (admin login required)");
    }
  }

  async function handleVerifySource(id: string) {
    setMsg(null);
    setError(null);
    try {
      const updated = await apiFetch<SchemeRow>(`/api/v1/admin/schemes/${id}/verify-source`, { method: "POST" });
      setMsg(`Source checked for ${updated.code}: ${updated.source_check_status} (HTTP ${updated.source_check_http_status ?? "N/A"})`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Source verification failed");
    }
  }

  return (
    <MobileShell title="Admin: Multi-Sector Schemes">
      <div className="space-y-5">
        <div className="flex gap-2">
          <Link href="/admin/schemes" className="px-4 py-2 rounded-xl bg-[#14452B] text-white text-sm font-semibold">
            Sectors &amp; Schemes
          </Link>
          <Link href="/admin/models-knowledge" className="px-4 py-2 rounded-xl bg-white border border-[#D4CEC0] text-sm font-semibold">
            Models &amp; Knowledge
          </Link>
        </div>

        {/* Add Sector without code changes */}
        <form onSubmit={handleCreateSector} className="bg-white rounded-xl border-2 border-[#D4CEC0] p-4 space-y-3">
          <h2 className="font-extrabold text-sm">Add New Sector (No Code Changes)</h2>
          <div className="grid grid-cols-2 gap-2">
            <input required value={secCode} onChange={(e) => setSecCode(e.target.value)} placeholder="Code (e.g. sports_youth)" className="px-3 py-2 rounded-lg border border-[#D4CEC0] bg-[#F9F7F1] text-sm" />
            <input required value={secNameEn} onChange={(e) => setSecNameEn(e.target.value)} placeholder="Name (e.g. Youth & Sports)" className="px-3 py-2 rounded-lg border border-[#D4CEC0] bg-[#F9F7F1] text-sm" />
          </div>
          <button type="submit" className="px-4 py-2 rounded-lg bg-[#14452B] text-white font-bold text-xs">
            Create Sector
          </button>
        </form>

        {/* Add Multi-Sector Scheme */}
        <form onSubmit={handleCreateScheme} className="bg-white rounded-xl border-2 border-[#D4CEC0] p-5 space-y-3">
          <h1 className="font-extrabold text-base">Add Verified Scheme</h1>
          <div className="grid grid-cols-2 gap-3">
            <input required value={code} onChange={(e) => setCode(e.target.value)} placeholder="Code (e.g. KCC_2026)" className="px-3 py-2.5 rounded-lg border border-[#D4CEC0] bg-[#F9F7F1] text-sm" />
            <select value={sectorId} onChange={(e) => setSectorId(e.target.value)} className="px-3 py-2.5 rounded-lg border border-[#D4CEC0] bg-[#F9F7F1] text-sm">
              {sectors.map((s) => (
                <option key={s.id} value={s.id}>{s.name_translations.en || s.code}</option>
              ))}
            </select>
          </div>
          <input required value={titleEn} onChange={(e) => setTitleEn(e.target.value)} placeholder="Title (English)" className="w-full px-3 py-2.5 rounded-lg border border-[#D4CEC0] bg-[#F9F7F1] text-sm" />
          <textarea required rows={2} value={descEn} onChange={(e) => setDescEn(e.target.value)} placeholder="Scheme description" className="w-full px-3 py-2.5 rounded-lg border border-[#D4CEC0] bg-[#F9F7F1] text-sm" />
          <div className="grid grid-cols-2 gap-3">
            <input required value={benefitEn} onChange={(e) => setBenefitEn(e.target.value)} placeholder="Benefit summary" className="px-3 py-2.5 rounded-lg border border-[#D4CEC0] bg-[#F9F7F1] text-sm" />
            <input required value={department} onChange={(e) => setDepartment(e.target.value)} placeholder="Department" className="px-3 py-2.5 rounded-lg border border-[#D4CEC0] bg-[#F9F7F1] text-sm" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <select value={level} onChange={(e) => setLevel(e.target.value as "central" | "state" | "ut")} className="px-3 py-2.5 rounded-lg border border-[#D4CEC0] bg-[#F9F7F1] text-sm">
              <option value="central">Central</option>
              <option value="state">State</option>
              <option value="ut">Union Territory (UT)</option>
            </select>
            <input value={beneficiaries} onChange={(e) => setBeneficiaries(e.target.value)} placeholder="Beneficiaries (comma-sep)" className="px-3 py-2.5 rounded-lg border border-[#D4CEC0] bg-[#F9F7F1] text-sm" />
          </div>
          {level !== "central" && (
            <input required value={stateName} onChange={(e) => setStateName(e.target.value)} placeholder="State or UT name" className="w-full px-3 py-2.5 rounded-lg border border-[#D4CEC0] bg-[#F9F7F1] text-sm" />
          )}
          <input required value={officialUrl} onChange={(e) => setOfficialUrl(e.target.value)} placeholder="Official URL (https://...)" className="w-full px-3 py-2.5 rounded-lg border border-[#D4CEC0] bg-[#F9F7F1] text-sm" />
          {msg && <div className="text-sm text-[#14452B] bg-[#E3F1E8] p-2.5 rounded-lg font-semibold">{msg}</div>}
          {error && <div className="text-sm text-red-800 bg-red-50 p-2.5 rounded-lg font-semibold">{error}</div>}
          <button type="submit" className="w-full py-3 rounded-lg bg-[#14452B] text-white font-extrabold text-sm">
            Publish Scheme
          </button>
        </form>

        {/* Source Verification Runner */}
        <section className="bg-white rounded-xl border-2 border-[#D4CEC0] p-4 space-y-2.5">
          <h2 className="font-extrabold text-base">Source Verification ({schemes.length})</h2>
          <div className="space-y-2">
            {schemes.slice(0, 10).map((s) => (
              <div key={s.id} className="p-2.5 rounded-lg bg-[#F9F7F1] border border-[#D4CEC0] flex items-center justify-between gap-2 text-xs">
                <div className="min-w-0">
                  <div className="font-bold truncate">{s.title_translations.en || s.code}</div>
                  <div className="text-[#46544B]">
                    {s.verification_status} • Source: {s.source_check_status || "unchecked"}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => handleVerifySource(s.id)}
                  className="px-2.5 py-1.5 rounded bg-[#14452B] text-white font-bold inline-flex items-center gap-1 shrink-0"
                >
                  <RefreshCw className="w-3 h-3" />
                  <span>Check URL</span>
                </button>
              </div>
            ))}
          </div>
        </section>

        <section className="bg-white rounded-xl border border-[#D4CEC0] p-4 space-y-2">
          <h2 className="font-extrabold text-base">Recent Audit Logs</h2>
          {logs.length === 0 ? (
            <p className="text-xs text-[#46544B]">No audit entries or admin access required.</p>
          ) : (
            <div className="space-y-1.5 text-xs">
              {logs.slice(0, 10).map((l) => (
                <div key={l.id} className="p-2 rounded-lg bg-[#F9F7F1] border border-[#D4CEC0] flex justify-between">
                  <span className="font-bold">{l.action}</span>
                  <span className="text-[#46544B]">{l.entity_type}</span>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </MobileShell>
  );
}
