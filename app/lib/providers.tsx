"use client";

import { createContext, useContext, useEffect } from "react";
import { I18nProvider } from "@/lib/i18n";
import type { AppConfig } from "@/lib/config";

function ServiceWorkerRegister() {
  useEffect(() => {
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(() => {
        // offline-first is a nice-to-have, not a hard requirement -- fail silently
      });
    }
  }, []);
  return null;
}

// The app name/tagline/disclaimer live in exactly one file,
// config/app.config.json. The root layout (a Server Component) reads it
// via lib/config.ts and passes it in here once; every client component
// below reads it back out with useAppConfig() instead of importing the
// fs-based config module directly (which would break client bundling).
const AppConfigContext = createContext<AppConfig | null>(null);

export function useAppConfig(): AppConfig {
  const ctx = useContext(AppConfigContext);
  if (!ctx) throw new Error("useAppConfig must be used within Providers");
  return ctx;
}

export function Providers({ appConfig, children }: { appConfig: AppConfig; children: React.ReactNode }) {
  return (
    <AppConfigContext.Provider value={appConfig}>
      <I18nProvider>
        <ServiceWorkerRegister />
        {children}
      </I18nProvider>
    </AppConfigContext.Provider>
  );
}
