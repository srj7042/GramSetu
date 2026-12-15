"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { MobileShell } from "@/components/MobileShell";
import { apiFetch } from "@/lib/api";

interface AuditItem {
  id: string;
  action: string;
  entity_type: string;
  entity_id: string;
  created_at: string;
}

export default function AdminSchemesPage() {
  const [code, setCode] = useState("");
  const [titleEn, setTitleEn] = useState("");
  const [descEn, setDescEn] = useState("");
  const [benefitEn, setBenefitEn] = useState("");
  const [department, setDepartment] = useState("");
  const [level, setLevel] = useState<"central" | "state">("central");
  const [stateName, setStateName] = useState("");
  const [officialUrl, setOfficialUrl] = useState("");
  const [logs, setLogs] = useState<AuditItem[]>([]);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function loadLogs() {
    apiFetch<AuditItem[]>("/api/v1/admin/audit-logs").then(setLogs).catch(() => undefined);
  }

  useEffect(() => {
    loadLogs();
  }, []);

  async function handleCreateScheme(e: React.FormEvent) {
    e.preventDefault();
    setMsg(null);
    setError(null);
    try {
      await apiFetch("/api/v1/admin/schemes", {
        method: "POST",
        body: JSON.stringify({
          code: code.trim(),
          title_translations: { en: titleEn.trim() },
          description_translations: { en: descEn.trim() },
          benefit_summary_translations: { en: benefitEn.trim() },
          department: department.trim(),
          level,
          state: level === "state" ? stateName.trim() : null,
          official_url: officialUrl.trim(),
          verification_status: "verified",
        }),
      });
      setMsg("Scheme created and audited.");
      setCode("");
      setTitleEn("");
      setDescEn("");
      setBenefitEn("");
      await loadLogs();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed (admin login required)");
    }
  }

  return (
    <MobileShell title="Admin: Schemes">
      <div className="space-y-5">
        <div className="flex gap-2">
          <Link href="/admin/schemes" className="px-4 py-2 rounded-xl bg-[#1F5E3B] text-white text-sm font-semibold">
            Scheme Management
          </Link>
          <Link href="/admin/models-knowledge" className="px-4 py-2 rounded-xl bg-white border border-[#E0DDD2] text-sm font-semibold">
            Models &amp; Knowledge
          </Link>
        </div>

        <form onSubmit={handleCreateScheme} className="bg-white rounded-2xl border border-[#E0DDD2] p-5 space-y-3">
          <h1 className="font-bold text-base">Add Verified Scheme</h1>
          <div className="grid grid-cols-2 gap-3">
            <input required value={code} onChange={(e) => setCode(e.target.value)} placeholder="Code (e.g. KCC_2026)" className="px-3 py-2.5 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3] text-sm" />
            <input required value={titleEn} onChange={(e) => setTitleEn(e.target.value)} placeholder="Title (English)" className="px-3 py-2.5 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3] text-sm" />
          </div>
          <textarea required rows={2} value={descEn} onChange={(e) => setDescEn(e.target.value)} placeholder="Scheme description" className="w-full px-3 py-2.5 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3] text-sm" />
          <div className="grid grid-cols-2 gap-3">
            <input required value={benefitEn} onChange={(e) => setBenefitEn(e.target.value)} placeholder="Benefit summary" className="px-3 py-2.5 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3] text-sm" />
            <input required value={department} onChange={(e) => setDepartment(e.target.value)} placeholder="Department" className="px-3 py-2.5 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3] text-sm" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <select value={level} onChange={(e) => setLevel(e.target.value as "central" | "state")} className="px-3 py-2.5 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3] text-sm">
              <option value="central">Central</option>
              <option value="state">State</option>
            </select>
            {level === "state" ? (
              <input required value={stateName} onChange={(e) => setStateName(e.target.value)} placeholder="State name" className="px-3 py-2.5 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3] text-sm" />
            ) : (
              <input required value={officialUrl} onChange={(e) => setOfficialUrl(e.target.value)} placeholder="Official URL (https://...)" className="px-3 py-2.5 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3] text-sm" />
            )}
          </div>
          {level === "state" && (
            <input required value={officialUrl} onChange={(e) => setOfficialUrl(e.target.value)} placeholder="Official URL (https://...)" className="w-full px-3 py-2.5 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3] text-sm" />
          )}
          {msg && <div className="text-sm text-[#1F5E3B] bg-[#E6F2EB] p-2.5 rounded-xl">{msg}</div>}
          {error && <div className="text-sm text-red-700 bg-red-50 p-2.5 rounded-xl">{error}</div>}
          <button type="submit" className="w-full py-3 rounded-xl bg-[#1F5E3B] text-white font-semibold text-sm">
            Publish Scheme
          </button>
        </form>

        <section className="bg-white rounded-2xl border border-[#E0DDD2] p-4 space-y-2">
          <h2 className="font-bold text-base">Recent Audit Logs</h2>
          {logs.length === 0 ? (
            <p className="text-xs text-[#526056]">No audit entries or admin access required.</p>
          ) : (
            <div className="space-y-1.5 text-xs">
              {logs.slice(0, 15).map((l) => (
                <div key={l.id} className="p-2 rounded-lg bg-[#FAF8F3] border border-[#E0DDD2] flex justify-between">
                  <span className="font-semibold">{l.action}</span>
                  <span className="text-[#526056]">{l.entity_type}</span>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </MobileShell>
  );
}
