"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { LogOut, ShieldCheck } from "lucide-react";
import { MobileShell } from "@/components/MobileShell";
import { useApp } from "@/components/AppProvider";
import { apiFetch } from "@/lib/api";

interface ProfileData {
  full_name: string;
  preferred_language: string;
  state: string | null;
  district: string | null;
  village: string | null;
  total_land_acres: number | null;
  farmer_category: string | null;
  irrigation_access: boolean | null;
}

export default function ProfilePage() {
  const { user, setLang, logout, refreshUser, t } = useApp();
  const [form, setForm] = useState<ProfileData | null>(null);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<ProfileData>("/api/v1/farmers/me")
      .then(setForm)
      .catch(() => setForm(null));
  }, []);

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    if (!form) return;
    setSavedMsg(null);
    setError(null);
    try {
      const updated = await apiFetch<ProfileData>("/api/v1/farmers/me", {
        method: "PUT",
        body: JSON.stringify(form),
      });
      setForm(updated);
      setLang(updated.preferred_language);
      await refreshUser();
      setSavedMsg("Profile updated.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update profile");
    }
  }

  return (
    <MobileShell title={t("profile", "Farmer Profile")}>
      <div className="space-y-4">
        {user?.role === "admin" && (
          <div className="bg-[#E6F2EB] border border-[#C6DFD0] rounded-2xl p-4 flex items-center justify-between">
            <div className="flex items-center gap-2 text-sm font-semibold text-[#1F5E3B]">
              <ShieldCheck className="w-5 h-5" />
              <span>Administrator Account</span>
            </div>
            <div className="flex gap-2">
              <Link href="/admin/schemes" className="px-3 py-1.5 rounded-lg bg-[#1F5E3B] text-white text-xs font-semibold">
                Manage Schemes
              </Link>
              <Link href="/admin/models-knowledge" className="px-3 py-1.5 rounded-lg bg-white border border-[#1F5E3B] text-[#1F5E3B] text-xs font-semibold">
                Models &amp; RAG
              </Link>
            </div>
          </div>
        )}

        {form ? (
          <form onSubmit={handleSave} className="bg-white rounded-2xl border border-[#E0DDD2] p-5 space-y-4">
            <div>
              <label className="block text-sm font-medium mb-1">Full Name</label>
              <input
                type="text"
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                className="w-full px-3.5 py-2.5 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3]"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-sm font-medium mb-1">State</label>
                <input
                  type="text"
                  value={form.state || ""}
                  onChange={(e) => setForm({ ...form, state: e.target.value })}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3]"
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">District</label>
                <input
                  type="text"
                  value={form.district || ""}
                  onChange={(e) => setForm({ ...form, district: e.target.value })}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3]"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-sm font-medium mb-1">Village</label>
                <input
                  type="text"
                  value={form.village || ""}
                  onChange={(e) => setForm({ ...form, village: e.target.value })}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3]"
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Landholding (Acres)</label>
                <input
                  type="number"
                  step="0.1"
                  value={form.total_land_acres ?? ""}
                  onChange={(e) =>
                    setForm({ ...form, total_land_acres: e.target.value ? Number(e.target.value) : null })
                  }
                  className="w-full px-3.5 py-2.5 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3]"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-sm font-medium mb-1">Preferred Language</label>
                <select
                  value={form.preferred_language}
                  onChange={(e) => setForm({ ...form, preferred_language: e.target.value })}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3]"
                >
                  <option value="hi">हिन्दी (Hindi)</option>
                  <option value="mr">मराठी (Marathi)</option>
                  <option value="en">English</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Category</label>
                <select
                  value={form.farmer_category || "small"}
                  onChange={(e) => setForm({ ...form, farmer_category: e.target.value })}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3]"
                >
                  <option value="marginal">Marginal</option>
                  <option value="small">Small</option>
                  <option value="semi_medium">Semi-Medium</option>
                  <option value="medium">Medium</option>
                  <option value="large">Large</option>
                  <option value="tenant">Tenant</option>
                </select>
              </div>
            </div>

            {savedMsg && <div className="text-sm text-[#1F5E3B] bg-[#E6F2EB] p-3 rounded-xl">{savedMsg}</div>}
            {error && <div className="text-sm text-red-700 bg-red-50 p-3 rounded-xl">{error}</div>}

            <button
              type="submit"
              className="w-full py-3 rounded-xl bg-[#1F5E3B] text-white font-semibold"
            >
              {t("save_profile", "Save Profile")}
            </button>
          </form>
        ) : (
          <div className="bg-white rounded-2xl border border-[#E0DDD2] p-5 text-sm text-[#526056]">
            {user ? "No farmer profile attached to this account." : "Sign in to view your profile."}
          </div>
        )}

        <button
          type="button"
          onClick={logout}
          className="w-full py-3 rounded-xl border border-red-200 bg-white text-red-700 font-semibold flex items-center justify-center gap-2"
        >
          <LogOut className="w-4 h-4" />
          <span>{t("sign_out", "Sign Out")}</span>
        </button>
      </div>
    </MobileShell>
  );
}
