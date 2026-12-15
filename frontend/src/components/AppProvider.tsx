"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";

export interface LanguageItem {
  id: string;
  code: string;
  name_english: string;
  name_native: string;
  script: string;
  ui_strings: Record<string, string>;
  speech_supported: boolean;
}

export interface AuthUser {
  id: string;
  phone: string | null;
  email: string | null;
  role: string;
  is_demo: boolean;
  farmer_profile_id: string | null;
  preferred_language: string | null;
  full_name: string | null;
  onboarding_completed: boolean;
}

interface AppContextValue {
  user: AuthUser | null;
  loadingUser: boolean;
  languages: LanguageItem[];
  lang: string;
  setLang: (code: string) => void;
  t: (key: string, fallback?: string) => string;
  isOnline: boolean;
  refreshUser: () => Promise<AuthUser | null>;
  logout: () => Promise<void>;
}

const AppContext = createContext<AppContextValue | undefined>(undefined);

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [loadingUser, setLoadingUser] = useState(true);
  const [languages, setLanguages] = useState<LanguageItem[]>([]);
  const [lang, setLangState] = useState<string>("en");
  const [isOnline, setIsOnline] = useState<boolean>(true);

  const refreshUser = useCallback(async () => {
    try {
      const me = await apiFetch<AuthUser>("/api/v1/auth/me");
      setUser(me);
      if (me.preferred_language) {
        setLangState(me.preferred_language);
      }
      return me;
    } catch {
      setUser(null);
      return null;
    } finally {
      setLoadingUser(false);
    }
  }, []);

  useEffect(() => {
    setIsOnline(typeof navigator !== "undefined" ? navigator.onLine : true);
    const onOnline = () => setIsOnline(true);
    const onOffline = () => setIsOnline(false);
    window.addEventListener("online", onOnline);
    window.addEventListener("offline", onOffline);

    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(() => undefined);
    }

    apiFetch<LanguageItem[]>("/api/v1/languages")
      .then((list) => setLanguages(list))
      .catch(() => undefined);

    refreshUser();

    return () => {
      window.removeEventListener("online", onOnline);
      window.removeEventListener("offline", onOffline);
    };
  }, [refreshUser]);

  const setLang = useCallback(
    (code: string) => {
      setLangState(code);
      if (typeof document !== "undefined") {
        document.documentElement.lang = code;
      }
      if (user?.farmer_profile_id) {
        apiFetch("/api/v1/farmers/me", {
          method: "PUT",
          body: JSON.stringify({ preferred_language: code }),
        }).catch(() => undefined);
      }
    },
    [user?.farmer_profile_id]
  );

  const t = useCallback(
    (key: string, fallback?: string) => {
      const active = languages.find((l) => l.code === lang) || languages.find((l) => l.code === "en");
      return active?.ui_strings?.[key] || fallback || key;
    },
    [languages, lang]
  );

  const logout = useCallback(async () => {
    await apiFetch("/api/v1/auth/logout", { method: "POST" }).catch(() => undefined);
    setUser(null);
    window.location.href = "/";
  }, []);

  return (
    <AppContext.Provider
      value={{ user, loadingUser, languages, lang, setLang, t, isOnline, refreshUser, logout }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useApp must be used within AppProvider");
  return ctx;
}
