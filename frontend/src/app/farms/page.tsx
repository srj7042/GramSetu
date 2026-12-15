"use client";

import { useEffect, useState } from "react";
import { Plus, Trash2, Sprout } from "lucide-react";
import { MobileShell } from "@/components/MobileShell";
import { useApp } from "@/components/AppProvider";
import { apiFetch } from "@/lib/api";

interface CropCatalogItem {
  id: string;
  code: string;
  name_translations: Record<string, string>;
  season: string | null;
}

interface FarmCropItem {
  id: string;
  crop_id: string;
  crop_code: string | null;
  crop_names: Record<string, string> | null;
  growth_stage: string | null;
  area_acres: number | null;
}

interface FarmItem {
  id: string;
  name: string;
  area_acres: number;
  soil_type: string | null;
  irrigation_type: string | null;
  crops: FarmCropItem[];
}

export default function FarmsPage() {
  const { lang, t } = useApp();
  const [farms, setFarms] = useState<FarmItem[]>([]);
  const [catalog, setCatalog] = useState<CropCatalogItem[]>([]);
  const [name, setName] = useState("");
  const [area, setArea] = useState("");
  const [soil, setSoil] = useState("");
  const [irrigation, setIrrigation] = useState("Drip");
  const [selectedCropByFarm, setSelectedCropByFarm] = useState<Record<string, string>>({});
  const [stageByFarm, setStageByFarm] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);

  async function loadAll() {
    try {
      const [f, c] = await Promise.all([
        apiFetch<FarmItem[]>("/api/v1/farms"),
        apiFetch<CropCatalogItem[]>("/api/v1/crops"),
      ]);
      setFarms(f);
      setCatalog(c);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load farms");
    }
  }

  useEffect(() => {
    loadAll();
  }, []);

  async function handleAddFarm(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await apiFetch("/api/v1/farms", {
        method: "POST",
        body: JSON.stringify({
          name: name.trim(),
          area_acres: Number(area),
          soil_type: soil.trim() || null,
          irrigation_type: irrigation || null,
        }),
      });
      setName("");
      setArea("");
      setSoil("");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add farm");
    }
  }

  async function handleAddCrop(farmId: string) {
    const cropId = selectedCropByFarm[farmId] || catalog[0]?.id;
    if (!cropId) return;
    try {
      await apiFetch(`/api/v1/farms/${farmId}/crops`, {
        method: "POST",
        body: JSON.stringify({
          crop_id: cropId,
          growth_stage: stageByFarm[farmId] || "vegetative",
        }),
      });
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add crop");
    }
  }

  async function handleDeleteFarm(farmId: string) {
    await apiFetch(`/api/v1/farms/${farmId}`, { method: "DELETE" });
    await loadAll();
  }

  return (
    <MobileShell title={t("farms", "My Farms")}>
      <div className="space-y-5">
        <form onSubmit={handleAddFarm} className="bg-white rounded-2xl border border-[#E0DDD2] p-4 space-y-3">
          <h2 className="font-bold text-base">{t("register_farm", "Register a New Farm Plot")}</h2>
          <div className="grid grid-cols-2 gap-3">
            <input
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Plot name (e.g. East Plot)"
              className="px-3 py-2.5 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3] text-sm"
            />
            <input
              type="number"
              step="0.1"
              min="0.1"
              required
              value={area}
              onChange={(e) => setArea(e.target.value)}
              placeholder="Area (acres)"
              className="px-3 py-2.5 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3] text-sm"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <input
              type="text"
              value={soil}
              onChange={(e) => setSoil(e.target.value)}
              placeholder="Soil (e.g. Black / Alluvial)"
              className="px-3 py-2.5 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3] text-sm"
            />
            <select
              value={irrigation}
              onChange={(e) => setIrrigation(e.target.value)}
              className="px-3 py-2.5 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3] text-sm"
            >
              <option value="Drip">Drip Irrigation</option>
              <option value="Sprinkler">Sprinkler</option>
              <option value="Canal">Canal</option>
              <option value="Borewell">Borewell</option>
              <option value="Rainfed">Rainfed</option>
            </select>
          </div>
          <button
            type="submit"
            className="w-full py-3 rounded-xl bg-[#1F5E3B] text-white font-semibold text-sm flex items-center justify-center gap-2"
          >
            <Plus className="w-4 h-4" />
            <span>{t("add_farm", "Add Farm")}</span>
          </button>
        </form>

        {error && <div className="text-sm text-red-700 bg-red-50 p-3 rounded-xl">{error}</div>}

        <div className="space-y-4">
          {farms.map((farm) => (
            <div key={farm.id} className="bg-white rounded-2xl border border-[#E0DDD2] p-4 space-y-3">
              <div className="flex items-start justify-between">
                <div>
                  <h3 className="font-bold text-base text-[#1C241E]">{farm.name}</h3>
                  <p className="text-xs text-[#526056]">
                    {farm.area_acres} acres • {farm.soil_type || "Soil unspecified"} •{" "}
                    {farm.irrigation_type || "Irrigation unspecified"}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => handleDeleteFarm(farm.id)}
                  className="p-2 rounded-lg text-red-600 hover:bg-red-50"
                  title="Delete farm"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>

              <div className="space-y-1.5">
                <div className="text-xs font-semibold text-[#526056]">{t("active_crops", "Active Crops")}</div>
                {farm.crops.length === 0 ? (
                  <p className="text-xs text-[#526056]">No crops added yet.</p>
                ) : (
                  <div className="flex flex-wrap gap-2">
                    {farm.crops.map((fc) => (
                      <span
                        key={fc.id}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-[#E6F2EB] text-[#1F5E3B] text-xs font-semibold"
                      >
                        <Sprout className="w-3.5 h-3.5" />
                        <span>
                          {fc.crop_names?.[lang] || fc.crop_names?.en || fc.crop_code} (
                          {fc.growth_stage || "active"})
                        </span>
                      </span>
                    ))}
                  </div>
                )}
              </div>

              <div className="pt-2 border-t border-[#E0DDD2] flex flex-wrap gap-2">
                <select
                  value={selectedCropByFarm[farm.id] || catalog[0]?.id || ""}
                  onChange={(e) =>
                    setSelectedCropByFarm({ ...selectedCropByFarm, [farm.id]: e.target.value })
                  }
                  className="flex-1 min-w-[130px] px-3 py-2 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3] text-sm"
                >
                  {catalog.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name_translations[lang] || c.name_translations.en || c.code}
                    </option>
                  ))}
                </select>
                <select
                  value={stageByFarm[farm.id] || "vegetative"}
                  onChange={(e) => setStageByFarm({ ...stageByFarm, [farm.id]: e.target.value })}
                  className="px-3 py-2 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3] text-sm"
                >
                  <option value="sowing">Sowing</option>
                  <option value="vegetative">Vegetative</option>
                  <option value="flowering">Flowering</option>
                  <option value="harvest">Harvest</option>
                </select>
                <button
                  type="button"
                  onClick={() => handleAddCrop(farm.id)}
                  className="px-4 py-2 rounded-xl bg-[#1F5E3B] text-white text-sm font-semibold"
                >
                  {t("add_crop", "Add Crop")}
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </MobileShell>
  );
}
