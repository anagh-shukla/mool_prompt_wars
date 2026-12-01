"use client";

import React from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { moolApi } from "@/lib/api/client";
import { useUi } from "@/lib/i18n/context";

export function AppShell({ children }: { children: React.ReactNode }) {
  const { t, toggleLocale, theme, toggleTheme } = useUi();
  const pathname = usePathname();
  const router = useRouter();
  const queryClient = useQueryClient();

  const { data: user } = useQuery({
    queryKey: ["auth", "me"],
    queryFn: moolApi.me,
    retry: false,
  });

  const navItems = [
    { href: "/", label: t("navIssues"), active: pathname === "/" || pathname.startsWith("/issues") },
    { href: "/interventions", label: t("navInterventions"), active: pathname.startsWith("/interventions") },
    { href: "/help", label: t("navHelp"), active: pathname.startsWith("/help") },
  ];
  if (user?.role === "admin") {
    navItems.push({ href: "/admin", label: t("navAdmin"), active: pathname.startsWith("/admin") });
  }

  async function handleLogout() {
    await moolApi.logout();
    queryClient.clear();
    router.push("/login");
  }

  return (
    <div className="min-h-screen flex flex-col bg-[var(--bg)] text-[var(--fg)]">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:px-4 focus:py-2 focus:bg-[var(--accent)] focus:text-[var(--accent-fg)] focus:rounded"
      >
        {t("skipToMain")}
      </a>

      <header className="border-b border-[var(--border)] bg-[var(--surface)]">
        <div className="max-w-6xl mx-auto px-4 py-3 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <Link href="/" className="text-lg font-semibold tracking-tight min-h-[44px] flex items-center">
              {t("appTitle")}
            </Link>
            <span className="text-xs font-medium px-2 py-1 border border-[var(--border)] rounded bg-[var(--bg)]">
              {t("syntheticBadge")}
            </span>
          </div>

          <nav aria-label="Primary" className="flex items-center gap-1">
            {navItems.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                aria-current={item.active ? "page" : undefined}
                className={`px-3 min-h-[44px] flex items-center text-sm font-medium rounded border ${
                  item.active
                    ? "border-[var(--accent)] text-[var(--accent)] bg-[var(--bg)]"
                    : "border-transparent hover:border-[var(--border)]"
                }`}
              >
                {item.label}
              </Link>
            ))}
          </nav>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={toggleLocale}
              className="px-3 min-h-[44px] text-sm font-medium border border-[var(--border)] rounded bg-[var(--bg)]"
            >
              {t("langToggle")}
            </button>
            <button
              type="button"
              onClick={toggleTheme}
              title="Toggle color theme"
              className="px-3 min-h-[44px] text-sm font-medium border border-[var(--border)] rounded bg-[var(--bg)]"
            >
              {theme === "light" ? t("themeDark") : t("themeLight")}
            </button>
            {user ? (
              <button
                type="button"
                onClick={handleLogout}
                className="px-3 min-h-[44px] text-sm font-medium border border-[var(--border)] rounded bg-[var(--bg)]"
              >
                {t("signOut")}
              </button>
            ) : (
              <Link
                href="/login"
                className="px-3 min-h-[44px] flex items-center text-sm font-medium border border-[var(--border)] rounded bg-[var(--bg)]"
              >
                {t("signIn")}
              </Link>
            )}
          </div>
        </div>
      </header>

      <main id="main-content" className="flex-1 max-w-6xl w-full mx-auto px-4 py-6">
        {children}
      </main>
    </div>
  );
}
