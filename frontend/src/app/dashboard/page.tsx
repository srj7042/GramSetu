"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { FileCheck2, Camera, MessageCircle, Sprout, ArrowRight } from "lucide-react";
import { MobileShell } from "@/components/MobileShell";
import { useApp } from "@/components/AppProvider";
import { apiFetch } from "@/lib/api";

interface FarmSummary {
  id: string;
  name: string;
  area_acres: number;
  crops: { id: string; crop_code: string | null }[];
}

interface EligibilitySummary {
  scheme_id: string;
  scheme_code: string;
  status: string;
}

export default function DashboardPage() {
  const { user, t } = useApp();
  const [farms, setFarms] = useState<FarmSummary[]>([]);
  const [matches, setMatches] = useState<EligibilitySummary[]>([]);

  useEffect(() => {
    apiFetch<FarmSummary[]>("/api/v1/farms").then(setFarms).catch(() => undefined);
    apiFetch<EligibilitySummary[]>("/api/v1/schemes/eligibility-results")
      .then(setMatches)
      .catch(() => undefined);
  }, []);

  const potentialCount = matches.filter((m) => m.status === "potential_match").length;
  const needsInfoCount = matches.filter((m) => m.status === "needs_information").length;
  const totalAcres = farms.reduce((acc, f) => acc + (f.area_acres || 0), 0);

  const nextStepHref =
    farms.length === 0 ? "/farms" : matches.length === 0 || needsInfoCount > 0 ? "/schemes" : "/schemes";
  const nextStepTitle =
    farms.length === 0
      ? "Next Step: Register your first farm plot"
      : matches.length === 0
      ? "Next Step: Run Yojana Mitra eligibility check"
      : `Next Step: Review ${potentialCount} matched scheme(s)`;
  const nextStepSub =
    farms.length === 0
      ? "Add landholding & crops so schemes can match automatically"
      : matches.length === 0
      ? "Deterministic check against verified Central & State schemes"
      : needsInfoCount > 0
      ? `${needsInfoCount} scheme(s) need additional profile details`
      : "Open verified scheme details and document checklists";

  const bands = [
    {
      href: "/schemes",
      title: t("schemes", "Yojana Mitra"),
      desc: matches.length ? `${potentialCount} potential match(es)` : "Check government scheme eligibility",
      metric: matches.length ? `${potentialCount}/${matches.length}` : "Check",
      icon: FileCheck2,
    },
    {
      href: "/crop-assistant",
      title: t("crop_ai", "Smart Krishi"),
      desc: "Inspect crop leaf photo & escalate to KVK experts",
      metric: "Photo",
      icon: Camera,
    },
    {
      href: "/assistant",
      title: t("assistant", "GramSetu Saathi"),
      desc: "Ask by voice or text in Hindi, Marathi, English",
      metric: "Voice",
      icon: MessageCircle,
    },
    {
      href: "/farms",
      title: t("farms", "My Farms"),
      desc: `${farms.length} registered farm plot(s)`,
      metric: `${totalAcres.toFixed(1)} ac`,
      icon: Sprout,
    },
  ];

  return (
    <MobileShell
      title="GramSetu"
      subtitle={user?.full_name ? `${user.full_name} • ${totalAcres.toFixed(1)} acres` : undefined}
    >
      <div className="space-y-4">
        {/* Signature Move: Marigold Directional Signpost Band */}
        <Link
          href={nextStepHref}
          className="block rounded-xl bg-[#D97706] text-[#18211B] p-4 border-2 border-[#B45309] hover:bg-[#E08212] transition-colors"
        >
          <div className="flex items-center justify-between gap-3">
            <div className="min-w-0">
              <div className="font-extrabold text-base leading-snug">{nextStepTitle}</div>
              <div className="text-xs font-semibold text-[#2A1D06] mt-0.5">{nextStepSub}</div>
            </div>
            <span className="h-10 w-10 rounded-lg bg-[#18211B] text-[#F9F7F1] flex items-center justify-center shrink-0">
              <ArrowRight className="w-5 h-5" />
            </span>
          </div>
        </Link>

        {/* Wayfinder Action Bands with Tabular Right-Aligned Metrics */}
        <section aria-label="Core farmer tools" className="space-y-3">
          {bands.map((b) => {
            const Icon = b.icon;
            return (
              <Link
                key={b.href}
                href={b.href}
                className="bg-white rounded-xl border-2 border-[#14452B] p-4 flex items-center justify-between gap-3 hover:bg-[#E3F1E8]/40 transition-colors"
              >
                <div className="flex items-center gap-3.5 min-w-0">
                  <span className="h-11 w-11 rounded-lg bg-[#14452B] text-[#F9F7F1] flex items-center justify-center shrink-0">
                    <Icon className="w-5 h-5" />
                  </span>
                  <div className="min-w-0">
                    <div className="font-extrabold text-base text-[#14452B] truncate">{b.title}</div>
                    <div className="text-xs text-[#46544B] mt-0.5 truncate">{b.desc}</div>
                  </div>
                </div>
                <span className="font-extrabold text-base text-[#14452B] tabular-nums shrink-0">
                  {b.metric}
                </span>
              </Link>
            );
          })}
        </section>
      </div>
    </MobileShell>
  );
}
