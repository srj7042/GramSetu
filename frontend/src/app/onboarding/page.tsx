"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { MobileShell } from "@/components/MobileShell";
import { useApp } from "@/components/AppProvider";
import { apiFetch } from "@/lib/api";

export default function OnboardingPage() {
  const router = useRouter();
  const { lang, refreshUser } = useApp();

  const [state, setState] = useState("");
  const [district, setDistrict] = useState("");
  const [village, setVillage] = useState("");
  const [totalLandAcres, setTotalLandAcres] = useState("");
  const [farmerCategory, setFarmerCategory] = useState("small");
  const [irrigationAccess, setIrrigationAccess] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSaving(true);
    try {
      await apiFetch("/api/v1/farmers/me", {
        method: "PUT",
        body: JSON.stringify({
          preferred_language: lang,
          state: state.trim() || null,
          district: district.trim() || null,
          village: village.trim() || null,
          total_land_acres: totalLandAcres ? Number(totalLandAcres) : null,
          farmer_category: farmerCategory,
          irrigation_access: irrigationAccess,
          onboarding_completed: true,
        }),
      });
      await refreshUser();
      router.push("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save profile");
    } finally {
      setSaving(false);
    }
  }

  return (
    <MobileShell title="Farmer Onboarding">
      <div className="space-y-4">
        <div className="bg-[#E6F2EB] border border-[#C6DFD0] rounded-2xl p-4">
          <h1 className="text-xl font-bold text-[#1F5E3B]">Tell us about your farm</h1>
          <p className="text-sm text-[#355240] mt-1">
            No Aadhaar or bank details required. Your location and land size help Yojana Mitra find eligible schemes.
          </p>
        </div>

        <form onSubmit={handleSave} className="bg-white rounded-2xl border border-[#E0DDD2] p-5 space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium mb-1">State</label>
              <input
                type="text"
                required
                value={state}
                onChange={(e) => setState(e.target.value)}
                placeholder="e.g. Maharashtra"
                className="w-full px-3.5 py-3 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3]"
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">District</label>
              <input
                type="text"
                required
                value={district}
                onChange={(e) => setDistrict(e.target.value)}
                placeholder="e.g. Nashik"
                className="w-full px-3.5 py-3 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3]"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium mb-1">Village / Taluka</label>
              <input
                type="text"
                value={village}
                onChange={(e) => setVillage(e.target.value)}
                placeholder="e.g. Niphad"
                className="w-full px-3.5 py-3 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3]"
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Total Landholding (Acres)</label>
              <input
                type="number"
                step="0.1"
                min="0"
                required
                value={totalLandAcres}
                onChange={(e) => setTotalLandAcres(e.target.value)}
                placeholder="e.g. 2.5"
                className="w-full px-3.5 py-3 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3]"
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium mb-1">Farmer Category</label>
            <select
              value={farmerCategory}
              onChange={(e) => setFarmerCategory(e.target.value)}
              className="w-full px-3.5 py-3 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3]"
            >
              <option value="marginal">Marginal (&lt; 2.5 acres)</option>
              <option value="small">Small (2.5 - 5 acres)</option>
              <option value="semi_medium">Semi-Medium (5 - 10 acres)</option>
              <option value="medium">Medium (10 - 25 acres)</option>
              <option value="large">Large (&gt; 25 acres)</option>
              <option value="tenant">Tenant / Sharecropper</option>
            </select>
          </div>

          <div className="flex items-center justify-between py-2">
            <span className="text-sm font-medium">Irrigation access available?</span>
            <div className="flex gap-2">
              {[true, false].map((val) => (
                <button
                  key={String(val)}
                  type="button"
                  onClick={() => setIrrigationAccess(val)}
                  className={`px-4 py-2 rounded-xl border text-sm font-semibold ${
                    irrigationAccess === val
                      ? "bg-[#1F5E3B] text-white border-[#1F5E3B]"
                      : "bg-[#FAF8F3] border-[#E0DDD2]"
                  }`}
                >
                  {val ? "Yes" : "No"}
                </button>
              ))}
            </div>
          </div>

          {error && <div className="text-sm text-red-700 bg-red-50 p-3 rounded-xl">{error}</div>}

          <button
            type="submit"
            disabled={saving}
            className="w-full py-3.5 rounded-xl bg-[#1F5E3B] hover:bg-[#17492D] text-white font-semibold text-base"
          >
            {saving ? "Saving..." : "Save & Open Dashboard"}
          </button>
        </form>
      </div>
    </MobileShell>
  );
}
