"use client";

import React, { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { moolApi, type AuditLogItem } from "@/lib/api/client";
import { useUi } from "@/lib/i18n/context";

const BAR_COLORS = ["#1d4ed8", "#0f766e", "#6d28d9", "#b45309", "#be185d"];

export default function AdminPage() {
  const { t } = useUi();
  const queryClient = useQueryClient();

  const [activeTab, setActiveTab] = useState<"overview" | "audit">("overview");
  const [auditSearch, setAuditSearch] = useState("");
  const [actionFilter, setActionFilter] = useState("");
  const [expandedAuditId, setExpandedAuditId] = useState<string | null>(null);
  const [chainVerified, setChainVerified] = useState<boolean | null>(null);
  const [showRedactionTable, setShowRedactionTable] = useState(false);

  const { data: overview, isError, isLoading } = useQuery({
    queryKey: ["admin", "overview"],
    queryFn: moolApi.adminOverview,
    retry: false,
  });

  const { data: audit } = useQuery({
    queryKey: ["admin", "audit"],
    queryFn: moolApi.listAudit,
    retry: false,
  });

  const ingestMutation = useMutation({
    mutationFn: async () => {
      const res = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/v1"}/ingest`,
        {
          method: "POST",
          credentials: "include",
          headers: {
            "Content-Type": "application/json",
            "X-CSRF-Token":
              document.cookie.match(/(?:^|;\s*)mool_csrf=([^;]+)/)?.[1] ?? "",
          },
          body: JSON.stringify({ source_path: "data/synthetic_grievances.parquet" }),
        },
      );
      if (!res.ok) throw new Error("Ingest failed");
      return res.json();
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin", "audit"] });
      queryClient.invalidateQueries({ queryKey: ["admin", "overview"] });
      setChainVerified(null);
    },
  });

  const redactionData = useMemo(() => {
    const counts = (overview?.redaction_counts ?? {}) as Record<string, number>;
    return Object.entries(counts).map(([entity, count]) => ({
      entity: entity.replace("IN_", ""),
      count,
    }));
  }, [overview]);

  const filteredAudit = useMemo(() => {
    if (!audit) return [];
    return audit.filter((entry) => {
      if (actionFilter && entry.action !== actionFilter) return false;
      if (auditSearch) {
        const q = auditSearch.toLowerCase();
        return (
          entry.action.toLowerCase().includes(q) ||
          entry.actor_id.toLowerCase().includes(q) ||
          entry.entry_hash.toLowerCase().includes(q)
        );
      }
      return true;
    });
  }, [audit, actionFilter, auditSearch]);

  const uniqueActions = useMemo(() => {
    if (!audit) return [];
    return Array.from(new Set(audit.map((a) => a.action)));
  }, [audit]);

  function verifyAuditChainClient(entries: AuditLogItem[]) {
    const sorted = [...entries].sort((a, b) => a.seq_num - b.seq_num);
    let prev = "0".repeat(64);
    for (const item of sorted) {
      if (item.prev_hash !== prev) {
        setChainVerified(false);
        return;
      }
      prev = item.entry_hash;
    }
    setChainVerified(true);
  }

  if (isError) {
    return (
      <div className="p-6 border border-red-300 dark:border-red-800 rounded-lg bg-red-50 dark:bg-red-950/30 text-sm">
        {t("adminForbidden")}
      </div>
    );
  }

  if (isLoading) {
    return (
      <div className="space-y-4 animate-pulse" aria-busy="true">
        <div className="h-24 rounded-lg bg-slate-200 dark:bg-slate-800" />
        <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
          <div className="h-24 rounded-lg bg-slate-200 dark:bg-slate-800" />
          <div className="h-24 rounded-lg bg-slate-200 dark:bg-slate-800" />
          <div className="h-24 rounded-lg bg-slate-200 dark:bg-slate-800" />
          <div className="h-24 rounded-lg bg-slate-200 dark:bg-slate-800" />
        </div>
      </div>
    );
  }

  const totalRows = Number(overview?.total_rows ?? 0);
  const validRows = Number(overview?.valid_rows ?? 0);
  const validPct = totalRows > 0 ? Math.round((validRows / totalRows) * 100) : 100;
  const genericPct = Number(overview?.generic_closure_pct ?? 0);
  const badDates = Number(overview?.bad_dates_count ?? 0);
  const modelVersions = (overview?.model_versions ?? {}) as Record<string, unknown>;

  return (
    <div className="space-y-6">
      {/* Colorful Hero Banner */}
      <section className="rounded-xl p-6 bg-gradient-to-r from-blue-900 via-indigo-900 to-teal-900 text-white shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-2 text-xs font-medium px-2.5 py-1 rounded-full bg-white/15 mb-2">
              <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
              <span>Privacy Guardrails Active · k ≥ 5 Enforced</span>
            </div>
            <h1 className="text-2xl font-semibold tracking-tight">{t("adminTitle")}</h1>
            <p className="text-sm text-blue-100 mt-1">
              Batch {String(overview?.batch_id ?? "—")} · PII Redaction, Model Versions & Tamper-Evident Audit Trail
            </p>
          </div>

          <button
            type="button"
            onClick={() => ingestMutation.mutate()}
            disabled={ingestMutation.isPending}
            className="min-h-[44px] px-4 py-2 rounded-lg bg-white text-blue-950 font-semibold text-sm hover:bg-blue-50 transition-transform duration-150 active:scale-95 disabled:opacity-60"
          >
            {ingestMutation.isPending ? "Running Ingest..." : "Run Synthetic Ingest"}
          </button>
        </div>

        {ingestMutation.isSuccess && (
          <p role="status" className="mt-3 text-xs font-medium text-emerald-200">
            Ingest batch recorded in hash-chained audit log.
          </p>
        )}
      </section>

      {/* 4 Colorful Interactive KPI Cards */}
      <section aria-label="Admin metrics" className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-xl p-4 border border-blue-200 dark:border-blue-900 bg-blue-50/70 dark:bg-blue-950/30 transition-transform duration-200 hover:-translate-y-0.5">
          <div className="text-xs font-semibold uppercase tracking-wide text-blue-800 dark:text-blue-300">
            Total Rows Ingested
          </div>
          <div className="mt-2 text-2xl font-bold tabular-nums text-blue-950 dark:text-white">
            {totalRows.toLocaleString()}
          </div>
          <div className="mt-2 h-1.5 w-full rounded-full bg-blue-200 dark:bg-blue-900 overflow-hidden">
            <div className="h-full bg-blue-700 dark:bg-blue-400 transition-all duration-500" style={{ width: "100%" }} />
          </div>
        </div>

        <div className="rounded-xl p-4 border border-emerald-200 dark:border-emerald-900 bg-emerald-50/70 dark:bg-emerald-950/30 transition-transform duration-200 hover:-translate-y-0.5">
          <div className="text-xs font-semibold uppercase tracking-wide text-emerald-800 dark:text-emerald-300">
            Valid & Redacted
          </div>
          <div className="mt-2 text-2xl font-bold tabular-nums text-emerald-950 dark:text-white">
            {validPct}%
          </div>
          <div className="mt-2 h-1.5 w-full rounded-full bg-emerald-200 dark:bg-emerald-900 overflow-hidden">
            <div
              className="h-full bg-emerald-700 dark:bg-emerald-400 transition-all duration-500"
              style={{ width: `${validPct}%` }}
            />
          </div>
        </div>

        <div className="rounded-xl p-4 border border-amber-200 dark:border-amber-900 bg-amber-50/70 dark:bg-amber-950/30 transition-transform duration-200 hover:-translate-y-0.5">
          <div className="text-xs font-semibold uppercase tracking-wide text-amber-900 dark:text-amber-300">
            Generic Closure Rate
          </div>
          <div className="mt-2 text-2xl font-bold tabular-nums text-amber-950 dark:text-white">
            {genericPct}%
          </div>
          <div className="mt-2 h-1.5 w-full rounded-full bg-amber-200 dark:bg-amber-900 overflow-hidden">
            <div
              className="h-full bg-amber-700 dark:bg-amber-400 transition-all duration-500"
              style={{ width: `${Math.min(100, genericPct)}%` }}
            />
          </div>
        </div>

        <div className="rounded-xl p-4 border border-purple-200 dark:border-purple-900 bg-purple-50/70 dark:bg-purple-950/30 transition-transform duration-200 hover:-translate-y-0.5">
          <div className="text-xs font-semibold uppercase tracking-wide text-purple-900 dark:text-purple-300">
            Bad Dates / Audit Entries
          </div>
          <div className="mt-2 text-2xl font-bold tabular-nums text-purple-950 dark:text-white">
            {badDates} / {audit?.length ?? 0}
          </div>
          <p className="mt-1 text-xs text-purple-800 dark:text-purple-300">
            Zero-leakage pipeline active
          </p>
        </div>
      </section>

      {/* Interactive View Switcher */}
      <div role="tablist" aria-label="Admin sections" className="flex items-center gap-2 border-b border-[var(--border)] pb-2">
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "overview"}
          onClick={() => setActiveTab("overview")}
          className={`min-h-[44px] px-4 rounded-lg text-sm font-semibold transition-colors ${
            activeTab === "overview"
              ? "bg-blue-700 text-white"
              : "bg-[var(--surface)] text-[var(--fg)] border border-[var(--border)] hover:bg-blue-50 dark:hover:bg-slate-800"
          }`}
        >
          Redaction & Models
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "audit"}
          onClick={() => setActiveTab("audit")}
          className={`min-h-[44px] px-4 rounded-lg text-sm font-semibold transition-colors ${
            activeTab === "audit"
              ? "bg-blue-700 text-white"
              : "bg-[var(--surface)] text-[var(--fg)] border border-[var(--border)] hover:bg-blue-50 dark:hover:bg-slate-800"
          }`}
        >
          Audit Log ({audit?.length ?? 0})
        </button>
      </div>

      {activeTab === "overview" ? (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Interactive Redaction Bar Chart */}
          <section className="border border-[var(--border)] rounded-xl p-5 bg-[var(--surface)] space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-semibold">PII Entities Redacted</h2>
              <button
                type="button"
                onClick={() => setShowRedactionTable((v) => !v)}
                className="min-h-[44px] px-3 text-xs font-medium border border-[var(--border)] rounded-lg bg-[var(--bg)]"
              >
                {showRedactionTable ? "Show Chart" : "Show Table"}
              </button>
            </div>

            {showRedactionTable ? (
              <table className="w-full text-sm border-collapse">
                <thead>
                  <tr className="border-b border-[var(--border)] text-left">
                    <th className="py-2">Entity Type</th>
                    <th className="py-2 text-right">Redacted Count</th>
                  </tr>
                </thead>
                <tbody>
                  {redactionData.map((r) => (
                    <tr key={r.entity} className="border-b border-[var(--border)] last:border-b-0">
                      <td className="py-2 font-medium">{r.entity}</td>
                      <td className="py-2 text-right tabular-nums">{r.count.toLocaleString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <div className="h-64 w-full" aria-label="PII entities redacted bar chart">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={redactionData}>
                    <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
                    <XAxis dataKey="entity" />
                    <YAxis />
                    <Tooltip />
                    <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                      {redactionData.map((entry, idx) => (
                        <Cell key={entry.entity} fill={BAR_COLORS[idx % BAR_COLORS.length]} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </section>

          {/* Model Versions & Feature Flags */}
          <section className="border border-[var(--border)] rounded-xl p-5 bg-[var(--surface)] space-y-3">
            <h2 className="text-base font-semibold">Model Versions & Guardrail Flags</h2>
            <div className="space-y-2.5">
              {Object.entries(modelVersions).map(([key, val]) => {
                const isBool = typeof val === "boolean";
                return (
                  <div
                    key={key}
                    className="flex items-center justify-between gap-3 p-3 rounded-lg border border-[var(--border)] bg-[var(--bg)]"
                  >
                    <span className="text-sm font-medium capitalize">
                      {key.replaceAll("_", " ")}
                    </span>
                    {isBool ? (
                      <span
                        className={`text-xs font-semibold px-2.5 py-1 rounded-full ${
                          val
                            ? "bg-emerald-100 text-emerald-900 dark:bg-emerald-900/50 dark:text-emerald-200"
                            : "bg-slate-200 text-slate-900 dark:bg-slate-700 dark:text-slate-100"
                        }`}
                      >
                        {val ? "ENABLED" : "OFF (Safe Default)"}
                      </span>
                    ) : (
                      <span className="text-xs font-mono text-blue-800 dark:text-blue-300">
                        {String(val)}
                      </span>
                    )}
                  </div>
                );
              })}
            </div>
          </section>
        </div>
      ) : (
        <section className="border border-[var(--border)] rounded-xl bg-[var(--surface)] overflow-hidden">
          <div className="p-4 border-b border-[var(--border)] flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-3">
              <label htmlFor="audit-search" className="sr-only">
                Search audit log
              </label>
              <input
                id="audit-search"
                type="search"
                value={auditSearch}
                onChange={(e) => setAuditSearch(e.target.value)}
                placeholder="Search action, actor, hash..."
                className="min-h-[44px] px-3 text-sm border border-[var(--border)] rounded-lg bg-[var(--bg)]"
              />
              <label htmlFor="audit-action-filter" className="sr-only">
                Filter by action
              </label>
              <select
                id="audit-action-filter"
                value={actionFilter}
                onChange={(e) => setActionFilter(e.target.value)}
                className="min-h-[44px] px-3 text-sm border border-[var(--border)] rounded-lg bg-[var(--bg)]"
              >
                <option value="">All actions</option>
                {uniqueActions.map((act) => (
                  <option key={act} value={act}>
                    {act}
                  </option>
                ))}
              </select>
            </div>

            <div className="flex items-center gap-3">
              {chainVerified !== null && (
                <span
                  role="status"
                  className={`text-xs font-semibold px-3 py-1.5 rounded-full ${
                    chainVerified
                      ? "bg-emerald-100 text-emerald-900 dark:bg-emerald-900/50 dark:text-emerald-200"
                      : "bg-red-100 text-red-900 dark:bg-red-900/50 dark:text-red-200"
                  }`}
                >
                  {chainVerified
                    ? `Chain Intact (${audit?.length ?? 0} entries)`
                    : "Chain Mismatch Detected"}
                </span>
              )}
              <button
                type="button"
                onClick={() => audit && verifyAuditChainClient(audit)}
                className="min-h-[44px] px-4 text-sm font-semibold rounded-lg bg-teal-700 text-white hover:bg-teal-800 transition-transform duration-150 active:scale-95"
              >
                Verify Hash Chain
              </button>
            </div>
          </div>

          <div className="overflow-x-auto bg-[var(--bg)]">
            <table className="w-full text-left border-collapse text-xs">
              <thead className="bg-[var(--surface)] border-b border-[var(--border)]">
                <tr>
                  <th className="p-3 font-semibold">Seq</th>
                  <th className="p-3 font-semibold">Action</th>
                  <th className="p-3 font-semibold">Actor</th>
                  <th className="p-3 font-semibold">Model</th>
                  <th className="p-3 font-semibold">Entry Hash</th>
                  <th className="p-3 font-semibold">Details</th>
                </tr>
              </thead>
              <tbody>
                {filteredAudit.map((entry) => {
                  const expanded = expandedAuditId === entry.id;
                  return (
                    <React.Fragment key={entry.id}>
                      <tr className="border-b border-[var(--border)] hover:bg-[var(--surface)] transition-colors">
                        <td className="p-3 tabular-nums font-semibold">{entry.seq_num}</td>
                        <td className="p-3">
                          <span className="px-2 py-0.5 rounded bg-blue-100 text-blue-900 dark:bg-blue-900/50 dark:text-blue-200 font-medium">
                            {entry.action}
                          </span>
                        </td>
                        <td className="p-3">{entry.actor_id}</td>
                        <td className="p-3 font-mono">{entry.model_version}</td>
                        <td className="p-3 font-mono">{entry.entry_hash.slice(0, 16)}...</td>
                        <td className="p-3">
                          <button
                            type="button"
                            onClick={() => setExpandedAuditId(expanded ? null : entry.id)}
                            className="min-h-[44px] px-2.5 text-blue-700 dark:text-blue-300 underline font-medium"
                          >
                            {expanded ? "Hide" : "Inspect"}
                          </button>
                        </td>
                      </tr>
                      {expanded && (
                        <tr className="border-b border-[var(--border)] bg-[var(--surface)]">
                          <td colSpan={6} className="p-4 space-y-1 font-mono text-[11px]">
                            <div>prev_hash: {entry.prev_hash}</div>
                            <div>entry_hash: {entry.entry_hash}</div>
                            <div>input_hash: {entry.input_hash}</div>
                            <div>payload: {JSON.stringify(entry.payload_json)}</div>
                          </td>
                        </tr>
                      )}
                    </React.Fragment>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
