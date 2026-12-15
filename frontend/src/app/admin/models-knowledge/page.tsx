"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { MobileShell } from "@/components/MobileShell";
import { apiFetch } from "@/lib/api";

interface ModelItem {
  id: string;
  name: string;
  version: string;
  supported_crops: string[];
  is_active: boolean;
}

interface KnowledgeItem {
  id: string;
  organization: string;
  title: string;
  language: string;
  document_version: string;
}

export default function AdminModelsKnowledgePage() {
  const [models, setModels] = useState<ModelItem[]>([]);
  const [sources, setSources] = useState<KnowledgeItem[]>([]);
  const [org, setOrg] = useState("");
  const [title, setTitle] = useState("");
  const [url, setUrl] = useState("");
  const [language, setLanguage] = useState("en");
  const [cropTag, setCropTag] = useState("");
  const [content, setContent] = useState("");
  const [msg, setMsg] = useState<string | null>(null);

  async function loadAll() {
    apiFetch<ModelItem[]>("/api/v1/admin/models").then(setModels).catch(() => undefined);
    apiFetch<KnowledgeItem[]>("/api/v1/knowledge/sources").then(setSources).catch(() => undefined);
  }

  useEffect(() => {
    loadAll();
  }, []);

  async function toggleModel(m: ModelItem) {
    await apiFetch(`/api/v1/admin/models/${m.id}/status`, {
      method: "PATCH",
      body: JSON.stringify({ is_active: !m.is_active }),
    });
    await loadAll();
  }

  async function handleIngest(e: React.FormEvent) {
    e.preventDefault();
    setMsg(null);
    await apiFetch("/api/v1/knowledge/ingest/text", {
      method: "POST",
      body: JSON.stringify({
        organization: org.trim(),
        title: title.trim(),
        original_url: url.trim(),
        language,
        crop_tag: cropTag.trim() || null,
        topic_tag: "disease_management",
        content: content.trim(),
      }),
    });
    setMsg("Knowledge source ingested and indexed into pgvector.");
    setTitle("");
    setContent("");
    await loadAll();
  }

  return (
    <MobileShell title="Admin: Models & RAG">
      <div className="space-y-5">
        <div className="flex gap-2">
          <Link href="/admin/schemes" className="px-4 py-2 rounded-xl bg-white border border-[#E0DDD2] text-sm font-semibold">
            Scheme Management
          </Link>
          <Link href="/admin/models-knowledge" className="px-4 py-2 rounded-xl bg-[#1F5E3B] text-white text-sm font-semibold">
            Models &amp; Knowledge
          </Link>
        </div>

        <section className="bg-white rounded-2xl border border-[#E0DDD2] p-4 space-y-3">
          <h2 className="font-bold text-base">Crop Model Registry</h2>
          {models.length === 0 ? (
            <p className="text-xs text-[#526056]">No models registered yet. Smart Krishi safely returns model_unavailable.</p>
          ) : (
            models.map((m) => (
              <div key={m.id} className="p-3 rounded-xl border border-[#E0DDD2] flex items-center justify-between">
                <div>
                  <div className="font-semibold text-sm">{m.name} ({m.version})</div>
                  <div className="text-xs text-[#526056]">Crops: {m.supported_crops.join(", ")}</div>
                </div>
                <button
                  type="button"
                  onClick={() => toggleModel(m)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-semibold ${
                    m.is_active ? "bg-[#E6F2EB] text-[#1F5E3B]" : "bg-stone-200 text-stone-700"
                  }`}
                >
                  {m.is_active ? "Active" : "Inactive"}
                </button>
              </div>
            ))
          )}
        </section>

        <form onSubmit={handleIngest} className="bg-white rounded-2xl border border-[#E0DDD2] p-4 space-y-3">
          <h2 className="font-bold text-base">Ingest Verified Knowledge Source</h2>
          <div className="grid grid-cols-2 gap-3">
            <input required value={org} onChange={(e) => setOrg(e.target.value)} placeholder="Organization (e.g. ICAR)" className="px-3 py-2 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3] text-sm" />
            <input required value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Document title" className="px-3 py-2 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3] text-sm" />
          </div>
          <div className="grid grid-cols-3 gap-2">
            <input required value={url} onChange={(e) => setUrl(e.target.value)} placeholder="Official URL" className="col-span-2 px-3 py-2 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3] text-sm" />
            <select value={language} onChange={(e) => setLanguage(e.target.value)} className="px-3 py-2 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3] text-sm">
              <option value="en">English</option>
              <option value="hi">Hindi</option>
              <option value="mr">Marathi</option>
            </select>
          </div>
          <input value={cropTag} onChange={(e) => setCropTag(e.target.value)} placeholder="Crop tag (optional, e.g. wheat)" className="w-full px-3 py-2 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3] text-sm" />
          <textarea required rows={3} value={content} onChange={(e) => setContent(e.target.value)} placeholder="Verified advisory text..." className="w-full px-3 py-2 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3] text-sm" />
          {msg && <div className="text-xs text-[#1F5E3B] font-semibold">{msg}</div>}
          <button type="submit" className="w-full py-3 rounded-xl bg-[#1F5E3B] text-white font-semibold text-sm">
            Ingest &amp; Index
          </button>
        </form>

        <section className="bg-white rounded-2xl border border-[#E0DDD2] p-4 space-y-2">
          <h2 className="font-bold text-base">Indexed Knowledge Sources ({sources.length})</h2>
          {sources.map((s) => (
            <div key={s.id} className="p-2.5 rounded-xl bg-[#FAF8F3] border border-[#E0DDD2] text-xs">
              <div className="font-semibold">{s.title}</div>
              <div className="text-[#526056]">{s.organization} • {s.language.toUpperCase()} • v{s.document_version}</div>
            </div>
          ))}
        </section>
      </div>
    </MobileShell>
  );
}
