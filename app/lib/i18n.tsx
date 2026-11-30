"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import en from "@/messages/en.json";
import ta from "@/messages/ta.json";

export type Locale = "en" | "ta";

const MESSAGES: Record<Locale, Record<string, unknown>> = { en, ta };
const STORAGE_KEY = "neer-nokku-locale";

function getByPath(obj: Record<string, unknown>, keyPath: string): unknown {
  return keyPath.split(".").reduce<unknown>((acc, key) => {
    if (acc && typeof acc === "object" && key in (acc as Record<string, unknown>)) {
      return (acc as Record<string, unknown>)[key];
    }
    return undefined;
  }, obj);
}

interface I18nContextValue {
  locale: Locale;
  setLocale: (locale: Locale) => void;
  t: (key: string, vars?: Record<string, string | number>) => string;
  tList: (key: string) => string[];
}

const I18nContext = createContext<I18nContextValue | null>(null);

export function I18nProvider({ children }: { children: React.ReactNode }) {
  const [locale, setLocaleState] = useState<Locale>("en");

  useEffect(() => {
    // Deliberately restoring the persisted locale AFTER mount (not via a
    // lazy useState initializer) so the server-rendered HTML always
    // matches the client's first render -- reading localStorage during
    // the initial render would mismatch whenever the stored locale isn't
    // the "en" default, breaking hydration.
    try {
      const stored = window.localStorage.getItem(STORAGE_KEY);
      // eslint-disable-next-line react-hooks/set-state-in-effect
      if (stored === "en" || stored === "ta") setLocaleState(stored);
    } catch {
      // localStorage unavailable (private mode, etc.) -- fall back to default
    }
  }, []);

  const setLocale = useCallback((next: Locale) => {
    setLocaleState(next);
    try {
      window.localStorage.setItem(STORAGE_KEY, next);
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    document.documentElement.lang = locale;
  }, [locale]);

  const t = useCallback(
    (key: string, vars?: Record<string, string | number>) => {
      const value = getByPath(MESSAGES[locale], key) ?? getByPath(MESSAGES.en, key);
      let text = typeof value === "string" ? value : key;
      if (vars) {
        for (const [k, v] of Object.entries(vars)) {
          text = text.replace(new RegExp(`\\{${k}\\}`, "g"), String(v));
        }
      }
      return text;
    },
    [locale],
  );

  const tList = useCallback(
    (key: string) => {
      const value = getByPath(MESSAGES[locale], key) ?? getByPath(MESSAGES.en, key);
      return Array.isArray(value) ? (value as string[]) : [];
    },
    [locale],
  );

  const contextValue = useMemo(() => ({ locale, setLocale, t, tList }), [locale, setLocale, t, tList]);

  return <I18nContext.Provider value={contextValue}>{children}</I18nContext.Provider>;
}

export function useI18n(): I18nContextValue {
  const ctx = useContext(I18nContext);
  if (!ctx) throw new Error("useI18n must be used within I18nProvider");
  return ctx;
}
