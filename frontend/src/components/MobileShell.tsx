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

export function MobileShell({ title, children }: { title?: string; children: React.ReactNode }) {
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
    <div className="min-h-screen flex flex-col bg-[#FAF8F3] text-[#1C241E] pb-20">
      <header className="sticky top-0 z-30 bg-[#FAF8F3]/95 backdrop-blur border-b border-[#E0DDD2] px-4 py-3">
        <div className="max-w-3xl mx-auto flex items-center justify-between gap-2">
          <Link href="/dashboard" className="flex items-center gap-2 min-w-0">
            <span className="inline-flex h-9 w-9 items-center justify-center rounded-xl bg-[#1F5E3B] text-white font-bold text-lg shrink-0">
              G
            </span>
            <div className="truncate">
              <div className="font-bold text-base leading-tight text-[#1F5E3B] truncate">
                {title || "GramSetu"}
              </div>
              <div className="text-xs text-[#526056] truncate">
                {user?.full_name || t("tagline", "Your Farm. Your Benefits. Your Language.")}
              </div>
            </div>
          </Link>

          <div className="flex items-center gap-2 shrink-0">
            <select
              aria-label="Language"
              value={lang}
              onChange={(e) => setLang(e.target.value)}
              className="rounded-lg border border-[#E0DDD2] bg-white px-2 py-1.5 text-sm font-medium text-[#1C241E]"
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
                className="p-2 rounded-lg bg-[#E6F2EB] text-[#1F5E3B]"
                title="Admin"
              >
                <ShieldCheck className="w-5 h-5" />
              </Link>
            )}

            <Link
              href="/profile"
              className="p-2 rounded-lg border border-[#E0DDD2] bg-white text-[#1C241E]"
              title={t("profile", "Profile")}
            >
              <UserCircle2 className="w-5 h-5" />
            </Link>
          </div>
        </div>
      </header>

      {!isOnline && (
        <div className="bg-amber-100 border-b border-amber-300 text-amber-950 px-4 py-2 text-sm flex items-center justify-center gap-2">
          <WifiOff className="w-4 h-4 shrink-0" />
          <span>{t("offline_banner", "You are offline. Showing cached scheme records.")}</span>
        </div>
      )}

      <main className="flex-1 w-full max-w-3xl mx-auto px-4 py-5">{children}</main>

      <nav className="fixed bottom-0 inset-x-0 z-30 bg-white border-t border-[#E0DDD2] px-1 py-1.5">
        <div className="max-w-3xl mx-auto grid grid-cols-5 gap-1">
          {navItems.map((item) => {
            const active = pathname === item.href || pathname.startsWith(item.href + "/");
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex flex-col items-center justify-center py-1.5 px-1 rounded-xl text-xs font-medium transition-colors ${
                  active ? "bg-[#E6F2EB] text-[#1F5E3B]" : "text-[#526056] hover:bg-[#F2EFE6]"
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
