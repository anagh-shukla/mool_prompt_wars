"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { moolApi } from "@/lib/api/client";
import { useUi } from "@/lib/i18n/context";

export default function LoginPage() {
  const { t } = useUi();
  const router = useRouter();
  const queryClient = useQueryClient();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await moolApi.login(username, password);
      await queryClient.invalidateQueries({ queryKey: ["auth", "me"] });
      router.push("/");
    } catch {
      setError("Invalid username or password. Please check and try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="max-w-md mx-auto mt-8 border border-[var(--border)] rounded p-6 bg-[var(--surface)]">
      <h1 className="text-xl font-semibold">{t("signIn")}</h1>
      <p className="text-sm text-[var(--muted)] mt-1">{t("appSubtitle")}</p>

      <form onSubmit={onSubmit} className="mt-6 space-y-4" noValidate>
        <div>
          <label htmlFor="username" className="block text-sm font-medium mb-1">
            Username
          </label>
          <input
            id="username"
            name="username"
            type="text"
            required
            autoComplete="username"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            aria-describedby={error ? "login-error" : undefined}
            className="w-full min-h-[44px] px-3 border border-[var(--border)] rounded bg-[var(--bg)]"
          />
        </div>

        <div>
          <label htmlFor="password" className="block text-sm font-medium mb-1">
            Password
          </label>
          <input
            id="password"
            name="password"
            type="password"
            required
            autoComplete="current-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            aria-describedby={error ? "login-error" : undefined}
            className="w-full min-h-[44px] px-3 border border-[var(--border)] rounded bg-[var(--bg)]"
          />
        </div>

        {error && (
          <p id="login-error" role="alert" className="text-sm font-medium text-red-700 dark:text-red-400">
            {error}
          </p>
        )}

        <button
          type="submit"
          disabled={loading}
          className="w-full min-h-[44px] px-4 font-medium rounded bg-[var(--accent)] text-[var(--accent-fg)]"
        >
          {loading ? "..." : t("signIn")}
        </button>
      </form>

      {process.env.NEXT_PUBLIC_DEMO_MODE !== "false" && (
        <div className="mt-6 pt-4 border-t border-[var(--border)] text-xs text-[var(--muted)] space-y-1">
          <p className="font-medium text-[var(--fg)]">Synthetic Pilot Demo Accounts:</p>
          <p>Officer (PHE): <code>phe_officer</code> / <code>mool-officer-demo!</code></p>
          <p>Admin: <code>admin</code> / <code>mool-admin-demo!</code></p>
        </div>
      )}
    </div>
  );
}
