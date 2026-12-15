"use client";

import Link from "next/link";
import {
  Sprout,
  FileCheck2,
  Camera,
  MessageCircle,
  ShieldCheck,
  ArrowRight,
  UserPlus,
  LogIn,
} from "lucide-react";
import { useApp } from "@/components/AppProvider";

export default function LandingPage() {
  const { user, languages, lang, setLang, t } = useApp();

  const capabilities = [
    {
      title: t("cap_yojana_title", "Yojana Mitra — Scheme Discovery"),
      desc: t(
        "cap_yojana_desc",
        "Deterministic rule-based eligibility checks across Central and State schemes, with missing-information alerts, document checklists, and official portal links."
      ),
      icon: FileCheck2,
      tag: t("cap_yojana_tag", "Rule-Verified"),
    },
    {
      title: t("cap_krishi_title", "Smart Krishi — Crop Photo Check"),
      desc: t(
        "cap_krishi_desc",
        "Upload crop leaf photos for automated OpenCV quality checks and validated model screening, with honest uncertainty warnings and direct expert escalation."
      ),
      icon: Camera,
      tag: t("cap_krishi_tag", "Expert Escalation"),
    },
    {
      title: t("cap_saathi_title", "GramSetu Saathi — Multilingual Assistant"),
      desc: t(
        "cap_saathi_desc",
        "Ask questions in Hindi, Marathi, or English by voice or text, grounded in verified ICAR and Ministry of Agriculture advisories."
      ),
      icon: MessageCircle,
      tag: t("cap_saathi_tag", "HI • MR • EN"),
    },
    {
      title: t("cap_farms_title", "Farm & Crop Records + Offline PWA"),
      desc: t(
        "cap_farms_desc",
        "Manage multiple farm plots, soil and irrigation details, and active crops—with offline access to cached public scheme catalogues."
      ),
      icon: Sprout,
      tag: t("cap_farms_tag", "Android PWA"),
    },
  ];

  return (
    <div className="min-h-screen bg-[#F9F7F1] text-[#18211B] flex flex-col">
      <header className="bg-[#14452B] text-[#F9F7F1] px-4 py-4 border-b-2 border-[#0F3521]">
        <div className="max-w-4xl mx-auto flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-lg bg-[#D97706] text-[#18211B] flex items-center justify-center shrink-0">
              <Sprout className="w-6 h-6" />
            </div>
            <div>
              <div className="text-xl font-extrabold tracking-tight leading-none">GramSetu</div>
              <div className="text-xs text-[#D5E6DC] mt-0.5">
                {t("tagline", "Your Farm. Your Benefits. Your Language.")}
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <select
              aria-label={t("language_label", "Language")}
              value={lang}
              onChange={(e) => setLang(e.target.value)}
              className="rounded-lg border border-[#3B7053] bg-[#1D5A39] px-2.5 py-2 text-xs font-bold text-[#F9F7F1]"
            >
              {(languages.length
                ? languages
                : [
                    { code: "hi", name_native: "हिन्दी" },
                    { code: "mr", name_native: "मराठी" },
                    { code: "en", name_native: "English" },
                  ]
              ).map((l) => (
                <option key={l.code} value={l.code}>
                  {l.name_native}
                </option>
              ))}
            </select>

            {user ? (
              <Link
                href={user.role === "admin" ? "/admin/schemes" : "/dashboard"}
                className="px-3.5 py-2 rounded-lg bg-[#D97706] text-[#18211B] text-xs font-extrabold"
              >
                {t("open_dashboard", "Open Dashboard")}
              </Link>
            ) : (
              <Link
                href="/auth?mode=login"
                className="px-3.5 py-2 rounded-lg bg-[#1D5A39] border border-[#3B7053] text-[#F9F7F1] text-xs font-extrabold"
              >
                {t("sign_in", "Sign In")}
              </Link>
            )}
          </div>
        </div>
      </header>

      <div className="bg-[#D97706] text-[#18211B] px-4 py-2.5 border-b border-[#B45309]">
        <div className="max-w-4xl mx-auto flex items-center justify-between gap-2 text-xs sm:text-sm font-extrabold">
          <span>
            {t(
              "hero_banner",
              "Multilingual, voice-first agricultural & government-benefit platform for Indian farmers"
            )}
          </span>
          <ArrowRight className="w-4 h-4 shrink-0" />
        </div>
      </div>

      <main className="flex-1 px-4 py-8">
        <div className="max-w-4xl mx-auto space-y-8">
          <section className="bg-white rounded-2xl border-2 border-[#14452B] p-6 sm:p-8 space-y-5">
            <h1 className="text-3xl sm:text-4xl font-extrabold tracking-tight text-[#14452B] leading-tight">
              {t("tagline", "Your Farm. Your Benefits. Your Language.")}
            </h1>
            <p className="text-base text-[#46544B] max-w-[65ch] leading-relaxed">
              {t(
                "hero_desc",
                "GramSetu helps farmers discover verified government schemes with transparent eligibility checks, screen crop photos with honest expert escalation, and get source-backed answers in Hindi, Marathi, or English. No Aadhaar or bank details required to start."
              )}
            </p>

            <div className="flex flex-col sm:flex-row gap-3 pt-1">
              {user ? (
                <Link
                  href={user.role === "admin" ? "/admin/schemes" : "/dashboard"}
                  className="min-h-[48px] px-6 py-3.5 rounded-xl bg-[#14452B] hover:bg-[#0F3521] text-[#F9F7F1] font-extrabold text-base inline-flex items-center justify-center gap-2"
                >
                  <span>{t("go_dashboard", "Go to My Dashboard")}</span>
                  <ArrowRight className="w-5 h-5" />
                </Link>
              ) : (
                <>
                  <Link
                    href="/auth?mode=register"
                    className="min-h-[48px] px-6 py-3.5 rounded-xl bg-[#14452B] hover:bg-[#0F3521] text-[#F9F7F1] font-extrabold text-base inline-flex items-center justify-center gap-2"
                  >
                    <UserPlus className="w-5 h-5" />
                    <span>{t("sign_up", "Sign Up (New Farmer)")}</span>
                  </Link>
                  <Link
                    href="/auth?mode=login"
                    className="min-h-[48px] px-6 py-3.5 rounded-xl bg-[#F9F7F1] hover:bg-[#EFECE3] text-[#14452B] border-2 border-[#14452B] font-extrabold text-base inline-flex items-center justify-center gap-2"
                  >
                    <LogIn className="w-5 h-5" />
                    <span>{t("sign_in", "Sign In")}</span>
                  </Link>
                </>
              )}
            </div>
          </section>

          <section aria-label={t("what_we_provide", "What GramSetu Provides")} className="space-y-4">
            <h2 className="text-xl font-extrabold text-[#18211B] border-b-2 border-[#D4CEC0] pb-2">
              {t("what_we_provide", "What GramSetu Provides")}
            </h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {capabilities.map((cap) => {
                const Icon = cap.icon;
                return (
                  <div
                    key={cap.title}
                    className="bg-white rounded-xl border-2 border-[#D4CEC0] p-5 space-y-2.5 flex flex-col justify-between"
                  >
                    <div className="space-y-2">
                      <div className="flex items-center justify-between gap-2">
                        <span className="h-10 w-10 rounded-lg bg-[#14452B] text-[#F9F7F1] flex items-center justify-center">
                          <Icon className="w-5 h-5" />
                        </span>
                        <span className="px-2.5 py-1 rounded text-xs font-extrabold bg-[#E3F1E8] text-[#14452B] border border-[#14452B]">
                          {cap.tag}
                        </span>
                      </div>
                      <h3 className="font-extrabold text-base text-[#18211B]">{cap.title}</h3>
                      <p className="text-sm text-[#46544B] leading-relaxed">{cap.desc}</p>
                    </div>
                  </div>
                );
              })}
            </div>
          </section>

          <section className="bg-[#EFECE3] rounded-xl border border-[#D4CEC0] p-5 flex items-start gap-3.5">
            <ShieldCheck className="w-6 h-6 text-[#14452B] shrink-0 mt-0.5" />
            <div className="text-sm text-[#18211B] space-y-1 max-w-[68ch]">
              <div className="font-extrabold">{t("trust_title", "Transparent & Source-Backed")}</div>
              <p className="text-[#46544B]">
                {t(
                  "trust_desc",
                  "Every scheme links directly to its official government portal, eligibility is computed deterministically without AI guesswork, and crop checks never fabricate diagnoses."
                )}
              </p>
            </div>
          </section>
        </div>
      </main>
    </div>
  );
}
