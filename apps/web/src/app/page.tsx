"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { moolApi } from "@/lib/api/client";
import { useUi } from "@/lib/i18n/context";

const DEPARTMENTS = [
  "Public Health Engineering",
  "Food & Civil Supplies",
  "Panchayat & Rural Development",
];
const DISTRICTS = ["Sehore", "Vidisha", "Raisen", "Rajgarh", "Hoshangabad"];

export default function IssuesPage() {
  const { locale, t } = useUi();
  const [search, setSearch] = useState("");
  const [department, setDepartment] = useState("");
  const [district, setDistrict] = useState("");

  const { data, isLoading, isError } = useQuery({
    queryKey: ["issues", department, district, search],
    queryFn: () => moolApi.listIssues({ department, district, search }),
    retry: false,
  });

  if (isError) {
    return (
      <div className="border border-[var(--border)] rounded p-6 bg-[var(--surface)]">
        <p className="text-sm">{t("signIn")} to view recurring issues for your department.</p>
        <Link
          href="/login"
          className="inline-flex items-center mt-4 px-4 min-h-[44px] rounded bg-[var(--accent)] text-[var(--accent-fg)] text-sm font-medium"
        >
          {t("signIn")}
        </Link>
      </div>
    );
  }

  const trendLabel = (dir: "up" | "down" | "flat") => {
    if (dir === "up") return t("trendUp");
    if (dir === "down") return t("trendDown");
    return t("trendFlat");
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold">{t("navIssues")}</h1>
      </div>

      {/* 4 Plain-language KPIs with tooltips */}
      <section aria-label="Key metrics" className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          {
            label: t("kpiRepeat"),
            tip: t("kpiRepeatTip"),
            value: data ? `${data.kpis.repeat_complaints_pct}%` : "—",
          },
          {
            label: t("kpiAlerts"),
            tip: t("kpiAlertsTip"),
            value: data ? String(data.kpis.new_alerts_count) : "—",
          },
          {
            label: t("kpiActions"),
            tip: t("kpiActionsTip"),
            value: data ? String(data.kpis.actions_in_progress_count) : "—",
          },
          {
            label: t("kpiAccepted"),
            tip: t("kpiAcceptedTip"),
            value: data ? `${data.kpis.suggestions_accepted_pct}%` : "—",
          },
        ].map((kpi) => (
          <div
            key={kpi.label}
            title={kpi.tip}
            className="border border-[var(--border)] rounded p-4 bg-[var(--surface)]"
          >
            <div className="text-xs font-medium text-[var(--muted)] flex items-center justify-between gap-2">
              <span>{kpi.label}</span>
              <span aria-label={kpi.tip} title={kpi.tip} className="cursor-help border border-[var(--border)] rounded-full px-1.5 text-[11px]">
                ?
              </span>
            </div>
            <div className="mt-2 text-2xl font-semibold tabular-nums">{kpi.value}</div>
          </div>
        ))}
      </section>

      {/* Search + 2 filters only */}
      <section aria-label="Filters" className="grid grid-cols-1 md:grid-cols-3 gap-3">
        <div>
          <label htmlFor="issue-search" className="sr-only">
            {t("searchPlaceholder")}
          </label>
          <input
            id="issue-search"
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder={t("searchPlaceholder")}
            className="w-full min-h-[44px] px-3 border border-[var(--border)] rounded bg-[var(--bg)] text-sm"
          />
        </div>
        <div>
          <label htmlFor="filter-dept" className="sr-only">
            {t("filterDept")}
          </label>
          <select
            id="filter-dept"
            value={department}
            onChange={(e) => setDepartment(e.target.value)}
            className="w-full min-h-[44px] px-3 border border-[var(--border)] rounded bg-[var(--bg)] text-sm"
          >
            <option value="">{t("allDepartments")}</option>
            {DEPARTMENTS.map((d) => (
              <option key={d} value={d}>
                {d}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="filter-district" className="sr-only">
            {t("filterDistrict")}
          </label>
          <select
            id="filter-district"
            value={district}
            onChange={(e) => setDistrict(e.target.value)}
            className="w-full min-h-[44px] px-3 border border-[var(--border)] rounded bg-[var(--bg)] text-sm"
          >
            <option value="">{t("allDistricts")}</option>
            {DISTRICTS.map((d) => (
              <option key={d} value={d}>
                {d}
              </option>
            ))}
          </select>
        </div>
      </section>

      {/* Issues Table */}
      {isLoading ? (
        <div className="border border-[var(--border)] rounded p-6 space-y-3" aria-busy="true">
          <div className="h-6 bg-[var(--surface)] rounded w-1/3" />
          <div className="h-10 bg-[var(--surface)] rounded" />
          <div className="h-10 bg-[var(--surface)] rounded" />
        </div>
      ) : data && data.items.length === 0 ? (
        <div className="border border-[var(--border)] rounded p-6 text-sm text-[var(--muted)]">
          {t("emptyIssues")}
        </div>
      ) : (
        <div className="overflow-x-auto border border-[var(--border)] rounded">
          <table className="w-full text-left border-collapse text-sm">
            <thead className="bg-[var(--surface)] border-b border-[var(--border)]">
              <tr>
                <th className="p-3 font-semibold">{t("colIssue")}</th>
                <th className="p-3 font-semibold">{t("colDepartment")}</th>
                <th className="p-3 font-semibold">{t("colDistrict")}</th>
                <th className="p-3 font-semibold">{t("colComplaints")}</th>
                <th className="p-3 font-semibold">{t("colRepeat")}</th>
                <th className="p-3 font-semibold">{t("colTrend")}</th>
                <th className="p-3 font-semibold">{t("colStatus")}</th>
              </tr>
            </thead>
            <tbody>
              {data?.items.map((row) => (
                <tr key={row.cluster_id} className="border-b border-[var(--border)] last:border-b-0">
                  <td className="p-3 font-medium">
                    <Link
                      href={`/issues/${row.cluster_id}`}
                      className="text-[var(--accent)] underline underline-offset-2 inline-flex items-center min-h-[44px]"
                    >
                      {locale === "hi" ? row.issue_title_hi : row.issue_title_en}
                    </Link>
                  </td>
                  <td className="p-3">{row.department}</td>
                  <td className="p-3">{row.district}</td>
                  <td className="p-3 tabular-nums">{row.complaint_count}</td>
                  <td className="p-3 tabular-nums">{row.repeat_pct}%</td>
                  <td className="p-3 whitespace-nowrap">{trendLabel(row.trend_direction)}</td>
                  <td className="p-3 capitalize">{row.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
