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

  const actions = [
    {
      href: "/schemes",
      title: t("schemes", "Yojana Mitra"),
      desc: matches.length
        ? `${potentialCount} potential scheme matches found`
        : "Check government scheme eligibility",
      icon: FileCheck2,
      accent: "bg-[#1F5E3B] text-white",
    },
    {
      href: "/crop-assistant",
      title: t("crop_ai", "Smart Krishi"),
      desc: "Check crop leaf photo & escalate to experts",
      icon: Camera,
      accent: "bg-amber-700 text-white",
    },
    {
      href: "/assistant",
      title: t("assistant", "GramSetu Saathi"),
      desc: "Ask questions by voice or text in Hindi, Marathi, English",
      icon: MessageCircle,
      accent: "bg-emerald-800 text-white",
    },
    {
      href: "/farms",
      title: t("farms", "My Farms"),
      desc: `${farms.length} registered farm(s)`,
      icon: Sprout,
      accent: "bg-[#355240] text-white",
    },
  ];

  return (
    <MobileShell title={t("dashboard", "Dashboard")}>
      <div className="space-y-5">
        <section className="bg-white rounded-2xl border border-[#E0DDD2] p-5">
          <h1 className="text-xl font-bold text-[#1C241E]">
            Namaste{user?.full_name ? `, ${user.full_name}` : ""}
          </h1>
          <p className="text-sm text-[#526056] mt-1">
            {t("tagline", "Your Farm. Your Benefits. Your Language.")}
          </p>
        </section>

        <section className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
          {actions.map((a) => {
            const Icon = a.icon;
            return (
              <Link
                key={a.href}
                href={a.href}
                className="bg-white rounded-2xl border border-[#E0DDD2] p-5 flex items-start gap-4 hover:border-[#1F5E3B] transition-colors"
              >
                <span className={`p-3 rounded-xl shrink-0 ${a.accent}`}>
                  <Icon className="w-6 h-6" />
                </span>
                <div className="flex-1 min-w-0">
                  <div className="font-bold text-base text-[#1C241E] flex items-center justify-between">
                    <span>{a.title}</span>
                    <ArrowRight className="w-4 h-4 text-[#526056]" />
                  </div>
                  <p className="text-sm text-[#526056] mt-1">{a.desc}</p>
                </div>
              </Link>
            );
          })}
        </section>
      </div>
    </MobileShell>
  );
}
