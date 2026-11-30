"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { useI18n } from "@/lib/i18n";

const NAV_ITEMS = [
  { href: "/", key: "nav.map" },
  { href: "/compare", key: "nav.compare" },
  { href: "/rain", key: "nav.rain" },
  { href: "/prepare", key: "nav.prepare" },
  { href: "/report", key: "nav.report" },
  { href: "/downloads", key: "nav.downloads" },
  { href: "/method", key: "nav.method" },
] as const;

export function Header({ appName, appNameTamil }: { appName: string; appNameTamil: string }) {
  const { t, locale, setLocale } = useI18n();
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  return (
    <header className="sticky top-0 z-30 border-b border-black/10 bg-[var(--brand-bg)]/95 backdrop-blur supports-[backdrop-filter]:bg-[var(--brand-bg)]/80">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-2 px-4 py-2.5">
        <Link href="/" className="flex items-center gap-2 font-semibold text-[var(--brand)]" onClick={() => setOpen(false)}>
          <svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true" className="shrink-0">
            <path d="M12 2s6 7 6 11a6 6 0 0 1-12 0c0-4 6-11 6-11z" fill="currentColor" />
          </svg>
          <span className="text-base leading-tight">
            {locale === "ta" ? appNameTamil : appName}
          </span>
        </Link>

        <button
          type="button"
          className="rounded-md border border-black/10 px-3 py-1.5 text-sm font-medium md:hidden"
          onClick={() => setOpen((v) => !v)}
          aria-expanded={open}
          aria-label="Toggle navigation"
        >
          {open ? "✕" : "☰"}
        </button>

        <nav className="hidden items-center gap-1 md:flex">
          {NAV_ITEMS.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className={`rounded-md px-2.5 py-1.5 text-sm font-medium transition-colors ${
                pathname === item.href ? "bg-[var(--brand)] text-white" : "text-slate-700 hover:bg-black/5"
              }`}
            >
              {t(item.key)}
            </Link>
          ))}
          <button
            type="button"
            onClick={() => setLocale(locale === "en" ? "ta" : "en")}
            className="ml-1 rounded-md border border-[var(--brand)]/30 px-2.5 py-1.5 text-sm font-medium text-[var(--brand)] hover:bg-[var(--brand)]/10"
          >
            {t("nav.language")}
          </button>
        </nav>
      </div>

      {open && (
        <nav className="flex flex-col gap-1 border-t border-black/10 px-4 py-2 md:hidden">
          {NAV_ITEMS.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              onClick={() => setOpen(false)}
              className={`rounded-md px-2.5 py-2 text-sm font-medium ${
                pathname === item.href ? "bg-[var(--brand)] text-white" : "text-slate-700 hover:bg-black/5"
              }`}
            >
              {t(item.key)}
            </Link>
          ))}
          <button
            type="button"
            onClick={() => {
              setLocale(locale === "en" ? "ta" : "en");
              setOpen(false);
            }}
            className="mt-1 rounded-md border border-[var(--brand)]/30 px-2.5 py-2 text-left text-sm font-medium text-[var(--brand)]"
          >
            {t("nav.language")}
          </button>
        </nav>
      )}
    </header>
  );
}
