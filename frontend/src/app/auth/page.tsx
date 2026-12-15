"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Sprout, Languages, ArrowRight, ArrowLeft, Phone, Lock, User } from "lucide-react";
import { useApp } from "@/components/AppProvider";
import { apiFetch } from "@/lib/api";

function AuthFormInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { user, loadingUser, languages, lang, setLang, t, refreshUser } = useApp();

  const initialMode = searchParams.get("mode") === "register" ? "register" : "login";
  const [mode, setMode] = useState<"login" | "register">(initialMode);
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    setMode(searchParams.get("mode") === "register" ? "register" : "login");
  }, [searchParams]);

  useEffect(() => {
    if (!loadingUser && user) {
      if (user.role === "admin") router.replace("/admin/schemes");
      else if (!user.onboarding_completed) router.replace("/onboarding");
      else router.replace("/dashboard");
    }
  }, [loadingUser, user, router]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      if (mode === "register") {
        await apiFetch("/api/v1/auth/register", {
          method: "POST",
          body: JSON.stringify({
            phone: identifier.trim(),
            password,
            full_name: fullName.trim(),
            preferred_language: lang,
          }),
        });
        await refreshUser();
        router.push("/onboarding");
      } else {
        const loggedIn = await apiFetch<{ role: string; onboarding_completed: boolean }>(
          "/api/v1/auth/login",
          {
            method: "POST",
            body: JSON.stringify({ identifier: identifier.trim(), password }),
          }
        );
        await refreshUser();
        if (loggedIn.role === "admin") router.push("/admin/schemes");
        else if (!loggedIn.onboarding_completed) router.push("/onboarding");
        else router.push("/dashboard");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#F9F7F1] text-[#18211B] flex flex-col">
      <header className="bg-[#14452B] text-[#F9F7F1] px-4 py-5 border-b-2 border-[#0F3521]">
        <div className="max-w-md mx-auto flex items-center justify-between gap-3">
          <Link href="/" className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-lg bg-[#D97706] text-[#18211B] flex items-center justify-center shrink-0">
              <Sprout className="w-6 h-6" />
            </div>
            <div>
              <div className="text-xl font-extrabold tracking-tight">GramSetu</div>
              <div className="text-xs text-[#D5E6DC]">
                {t("tagline", "Your Farm. Your Benefits. Your Language.")}
              </div>
            </div>
          </Link>
          <Link
            href="/"
            className="inline-flex items-center gap-1 text-xs font-bold text-[#F9F7F1] bg-[#1D5A39] px-3 py-2 rounded-lg border border-[#3B7053]"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>{t("home", "Home")}</span>
          </Link>
        </div>
      </header>

      <main className="flex-1 px-4 py-6">
        <div className="max-w-md mx-auto space-y-5">
          <section aria-label={t("language_label", "Language")} className="bg-white rounded-xl border-2 border-[#D4CEC0] p-4 space-y-2">
            <label htmlFor="auth-language" className="flex items-center gap-2 text-sm font-bold text-[#14452B]">
              <Languages className="w-4 h-4" />
              <span>{t("language_label", "Language")} / भाषा</span>
            </label>
            <select
              id="auth-language"
              value={lang}
              onChange={(e) => setLang(e.target.value)}
              className="w-full min-h-[46px] px-3.5 py-2.5 rounded-lg border border-[#D4CEC0] bg-[#F9F7F1] text-base font-bold text-[#18211B]"
            >
              {(languages.length
                ? languages
                : [
                    { code: "hi", name_native: "हिन्दी", name_english: "Hindi" },
                    { code: "mr", name_native: "मराठी", name_english: "Marathi" },
                    { code: "en", name_native: "English", name_english: "English" },
                  ]
              ).map((l) => (
                <option key={l.code} value={l.code}>
                  {l.name_native} ({l.name_english})
                </option>
              ))}
            </select>
          </section>

          <section className="bg-white rounded-xl border-2 border-[#D4CEC0] p-5 space-y-4">
            <div className="grid grid-cols-2 gap-2 bg-[#EFECE3] p-1 rounded-lg">
              <button
                type="button"
                onClick={() => setMode("login")}
                className={`py-2.5 rounded-md text-sm font-bold ${
                  mode === "login" ? "bg-[#14452B] text-[#F9F7F1]" : "text-[#46544B]"
                }`}
              >
                {t("sign_in", "Sign In")}
              </button>
              <button
                type="button"
                onClick={() => setMode("register")}
                className={`py-2.5 rounded-md text-sm font-bold ${
                  mode === "register" ? "bg-[#14452B] text-[#F9F7F1]" : "text-[#46544B]"
                }`}
              >
                {t("sign_up_short", "Sign Up")}
              </button>
            </div>

            <form onSubmit={handleSubmit} className="space-y-4">
              {mode === "register" && (
                <div>
                  <label htmlFor="full-name" className="block text-sm font-bold mb-1">
                    {t("full_name", "Full Name")}
                  </label>
                  <div className="relative">
                    <User className="w-4 h-4 text-[#46544B] absolute left-3.5 top-3.5" />
                    <input
                      id="full-name"
                      type="text"
                      required
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                      placeholder="Sunita Devi"
                      className="w-full pl-10 pr-3 py-3 rounded-lg border border-[#D4CEC0] bg-[#F9F7F1] text-base"
                    />
                  </div>
                </div>
              )}

              <div>
                <label htmlFor="identifier" className="block text-sm font-bold mb-1">
                  {mode === "register"
                    ? t("mobile_number", "Mobile Number (10 digits)")
                    : t("mobile_or_email", "Mobile Number or Email")}
                </label>
                <div className="relative">
                  <Phone className="w-4 h-4 text-[#46544B] absolute left-3.5 top-3.5" />
                  <input
                    id="identifier"
                    type="text"
                    required
                    value={identifier}
                    onChange={(e) => setIdentifier(e.target.value)}
                    placeholder="9999900001"
                    className="w-full pl-10 pr-3 py-3 rounded-lg border border-[#D4CEC0] bg-[#F9F7F1] text-base tabular-nums"
                  />
                </div>
              </div>

              <div>
                <label htmlFor="password" className="block text-sm font-bold mb-1">
                  {t("password", "Password")}
                </label>
                <div className="relative">
                  <Lock className="w-4 h-4 text-[#46544B] absolute left-3.5 top-3.5" />
                  <input
                    id="password"
                    type="password"
                    required
                    minLength={8}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••"
                    className="w-full pl-10 pr-3 py-3 rounded-lg border border-[#D4CEC0] bg-[#F9F7F1] text-base"
                  />
                </div>
              </div>

              {error && (
                <div
                  role="alert"
                  className="rounded-lg bg-red-50 border border-red-300 text-red-900 px-3.5 py-2.5 text-sm font-semibold"
                >
                  {error}
                </div>
              )}

              <button
                type="submit"
                disabled={submitting}
                className="w-full min-h-[48px] py-3.5 px-4 rounded-xl bg-[#14452B] hover:bg-[#0F3521] text-[#F9F7F1] font-extrabold text-base flex items-center justify-center gap-2 disabled:opacity-60"
              >
                <span>
                  {submitting
                    ? t("please_wait", "Please wait...")
                    : mode === "register"
                    ? t("create_account", "Create Farmer Account")
                    : t("sign_in_dashboard", "Sign In to Dashboard")}
                </span>
                <ArrowRight className="w-5 h-5" />
              </button>
            </form>
          </section>
        </div>
      </main>
    </div>
  );
}

export default function AuthPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[#F9F7F1]" />}>
      <AuthFormInner />
    </Suspense>
  );
}
