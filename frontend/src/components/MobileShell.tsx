"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Home,
  Sprout,
  FileCheck2,
  Camera,
  MessageCircle,
  UserCircle2,
  WifiOff,
  ShieldCheck,
} from "lucide-react";
import { useApp } from "@/components/AppProvider";

export function MobileShell({
  title,
  subtitle,
  children,
}: {
  title?: string;
  subtitle?: string;
  children: React.ReactNode;
}) {
  const pathname = usePathname();
  const { user, languages, lang, setLang, t, isOnline } = useApp();

  const navItems = [
    { href: "/dashboard", label: t("dashboard", "Home"), icon: Home },
    { href: "/farms", label: t("farms", "Farms"), icon: Sprout },
    { href: "/schemes", label: t("schemes", "Schemes"), icon: FileCheck2 },
    { href: "/crop-assistant", label: t("crop_ai", "Crop AI"), icon: Camera },
    { href: "/assistant", label: t("assistant", "Saathi"), icon: MessageCircle },
  ];

  return (
    <div className="min-h-screen flex flex-col bg-[#F9F7F1] text-[#18211B] pb-20">
      <header className="sticky top-0 z-30 bg-[#14452B] text-[#F9F7F1] border-b-2 border-[#0F3521] px-4 py-3.5">
        <div className="max-w-3xl mx-auto flex items-center justify-between gap-3">
          <Link href="/dashboard" className="flex items-center gap-2.5 min-w-0">
            <span className="inline-flex h-9 w-9 items-center justify-center rounded-lg bg-[#D97706] text-[#18211B] font-extrabold text-lg shrink-0">
              G
            </span>
            <div className="min-w-0">
              <div className="font-extrabold text-lg leading-tight tracking-tight truncate">
                {title || "GramSetu"}
              </div>
              {(subtitle === undefined
                ? user?.full_name || t("tagline", "Your Farm. Your Benefits. Your Language.")
                : subtitle) && (
                <div className="text-xs text-[#D5E6DC] truncate tabular-nums">
                  {subtitle === undefined
                    ? user?.full_name || t("tagline", "Your Farm. Your Benefits. Your Language.")
                    : subtitle}
                </div>
              )}
            </div>
          </Link>

          <div className="flex items-center gap-2 shrink-0">
            <select
              aria-label="Language"
              value={lang}
              onChange={(e) => setLang(e.target.value)}
              className="rounded-lg border border-[#3B7053] bg-[#1D5A39] px-2.5 py-2 text-xs font-bold text-[#F9F7F1]"
            >
              {(languages.length
                ? languages
                : [
                    { code: "en", name_native: "English" },
                    { code: "hi", name_native: "हिन्दी" },
                    { code: "mr", name_native: "मराठी" },
                  ]
              ).map((l) => (
                <option key={l.code} value={l.code}>
                  {l.name_native}
                </option>
              ))}
            </select>

            {user?.role === "admin" && (
              <Link
                href="/admin/schemes"
                className="p-2 rounded-lg bg-[#D97706] text-[#18211B]"
                title="Admin"
                aria-label="Admin"
              >
                <ShieldCheck className="w-5 h-5" />
              </Link>
            )}

            <Link
              href="/profile"
              className="p-2 rounded-lg border border-[#3B7053] bg-[#1D5A39] text-[#F9F7F1]"
              title={t("profile", "Profile")}
              aria-label={t("profile", "Profile")}
            >
              <UserCircle2 className="w-5 h-5" />
            </Link>
          </div>
        </div>
      </header>

      {!isOnline && (
        <div className="bg-[#FEF3C7] border-b-2 border-[#D97706] text-[#18211B] px-4 py-2.5 text-sm font-semibold flex items-center justify-center gap-2">
          <WifiOff className="w-4 h-4 shrink-0 text-[#B45309]" />
          <span>{t("offline_banner", "You are offline. Showing cached scheme records.")}</span>
        </div>
      )}

      <main className="flex-1 w-full max-w-3xl mx-auto px-4 py-5">{children}</main>

      <nav
        aria-label="Primary navigation"
        className="fixed bottom-0 inset-x-0 z-30 bg-[#14452B] text-[#F9F7F1] border-t-2 border-[#0F3521] px-1 py-1.5"
      >
        <div className="max-w-3xl mx-auto grid grid-cols-5 gap-1">
          {navItems.map((item) => {
            const active = pathname === item.href || pathname.startsWith(item.href + "/");
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex flex-col items-center justify-center py-1.5 px-1 rounded-lg text-xs font-bold transition-colors ${
                  active
                    ? "bg-[#D97706] text-[#18211B]"
                    : "text-[#D5E6DC] hover:bg-[#1D5A39]"
                }`}
              >
                <Icon className="w-5 h-5 mb-0.5" />
                <span className="truncate max-w-full">{item.label}</span>
              </Link>
            );
          })}
        </div>
      </nav>
    </div>
  );
}
