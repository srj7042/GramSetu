"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Sprout, Languages, ArrowRight, Phone, Lock, User } from "lucide-react";
import { useApp } from "@/components/AppProvider";
import { apiFetch } from "@/lib/api";

export default function WelcomePage() {
  const router = useRouter();
  const { user, loadingUser, languages, lang, setLang, t, refreshUser } = useApp();

  const [mode, setMode] = useState<"login" | "register">("login");
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!loadingUser && user) {
      if (user.role === "admin") {
        router.replace("/admin/schemes");
      } else if (!user.onboarding_completed) {
        router.replace("/onboarding");
      } else {
        router.replace("/dashboard");
      }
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
    <div className="min-h-screen bg-[#FAF8F3] flex flex-col items-center justify-center px-4 py-8">
      <div className="w-full max-w-md space-y-6">
        <div className="text-center space-y-2">
          <div className="inline-flex h-16 w-16 items-center justify-center rounded-2xl bg-[#1F5E3B] text-white shadow-sm">
            <Sprout className="w-9 h-9" />
          </div>
          <h1 className="text-3xl font-bold tracking-tight text-[#1F5E3B]">GramSetu</h1>
          <p className="text-base text-[#526056]">
            {t("tagline", "Your Farm. Your Benefits. Your Language.")}
          </p>
        </div>

        {/* Dynamic Language Selection from DB */}
        <section className="bg-white rounded-2xl border border-[#E0DDD2] p-4 space-y-3">
          <div className="flex items-center gap-2 text-sm font-semibold text-[#1C241E]">
            <Languages className="w-4 h-4 text-[#1F5E3B]" />
            <span>{t("welcome_title", "Choose your language")}</span>
          </div>
          <div className="grid grid-cols-3 gap-2">
            {(languages.length
              ? languages
              : [
                  { code: "hi", name_native: "हिन्दी", name_english: "Hindi" },
                  { code: "en", name_native: "English", name_english: "English" },
                  { code: "mr", name_native: "मराठी", name_english: "Marathi" },
                ]
            ).map((l) => (
              <button
                key={l.code}
                type="button"
                onClick={() => setLang(l.code)}
                className={`py-3 px-2 rounded-xl border text-center font-semibold transition-colors ${
                  lang === l.code
                    ? "bg-[#1F5E3B] text-white border-[#1F5E3B]"
                    : "bg-[#FAF8F3] text-[#1C241E] border-[#E0DDD2] hover:bg-[#E6F2EB]"
                }`}
              >
                <div className="text-base">{l.name_native}</div>
                <div className="text-[11px] opacity-80">{l.name_english}</div>
              </button>
            ))}
          </div>
        </section>

        {/* Auth Form */}
        <section className="bg-white rounded-2xl border border-[#E0DDD2] p-5 space-y-4">
          <div className="grid grid-cols-2 gap-2 bg-[#F2EFE6] p-1 rounded-xl">
            <button
              type="button"
              onClick={() => setMode("login")}
              className={`py-2.5 rounded-lg text-sm font-semibold ${
                mode === "login" ? "bg-white text-[#1F5E3B] shadow-sm" : "text-[#526056]"
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => setMode("register")}
              className={`py-2.5 rounded-lg text-sm font-semibold ${
                mode === "register" ? "bg-white text-[#1F5E3B] shadow-sm" : "text-[#526056]"
              }`}
            >
              New Farmer
            </button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-3.5">
            {mode === "register" && (
              <div>
                <label className="block text-sm font-medium mb-1">Full Name</label>
                <div className="relative">
                  <User className="w-4 h-4 text-[#526056] absolute left-3.5 top-3.5" />
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="e.g. Sunita Devi"
                    className="w-full pl-10 pr-3 py-3 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3] text-base"
                  />
                </div>
              </div>
            )}

            <div>
              <label className="block text-sm font-medium mb-1">
                {mode === "register" ? "Mobile Number (10 digits)" : "Mobile Number or Email"}
              </label>
              <div className="relative">
                <Phone className="w-4 h-4 text-[#526056] absolute left-3.5 top-3.5" />
                <input
                  type="text"
                  required
                  value={identifier}
                  onChange={(e) => setIdentifier(e.target.value)}
                  placeholder="9876543210"
                  className="w-full pl-10 pr-3 py-3 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3] text-base"
                />
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium mb-1">Password</label>
              <div className="relative">
                <Lock className="w-4 h-4 text-[#526056] absolute left-3.5 top-3.5" />
                <input
                  type="password"
                  required
                  minLength={8}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Minimum 8 characters"
                  className="w-full pl-10 pr-3 py-3 rounded-xl border border-[#E0DDD2] bg-[#FAF8F3] text-base"
                />
              </div>
            </div>

            {error && (
              <div className="rounded-xl bg-red-50 border border-red-200 text-red-800 px-3 py-2.5 text-sm">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="w-full py-3.5 px-4 rounded-xl bg-[#1F5E3B] hover:bg-[#17492D] text-white font-semibold text-base flex items-center justify-center gap-2 disabled:opacity-60"
            >
              <span>{submitting ? "Please wait..." : t("continue_btn", "Continue")}</span>
              <ArrowRight className="w-5 h-5" />
            </button>
          </form>
        </section>
      </div>
    </div>
  );
}
