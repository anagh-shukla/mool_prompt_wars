"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { moolApi } from "@/lib/api/client";
import { useUi } from "@/lib/i18n/context";

export default function InterventionsPage() {
  const { locale, t } = useUi();
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const { data: list, isLoading } = useQuery({
    queryKey: ["interventions"],
    queryFn: moolApi.listInterventions,
    retry: false,
  });

  const activeId = selectedId ?? list?.[0]?.id ?? null;

  const { data: impact } = useQuery({
    queryKey: ["intervention-impact", activeId],
    queryFn: () => moolApi.getInterventionImpact(activeId!),
    enabled: Boolean(activeId),
    retry: false,
  });

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">{t("interventionsTitle")}</h1>

      {isLoading ? (
        <div className="p-6 border border-[var(--border)] rounded">Loading...</div>
      ) : !list || list.length === 0 ? (
        <div className="p-6 border border-[var(--border)] rounded text-sm text-[var(--muted)]">
          {t("emptyInterventions")}
        </div>
      ) : (
        <div className="overflow-x-auto border border-[var(--border)] rounded">
          <table className="w-full text-left border-collapse text-sm">
            <thead className="bg-[var(--surface)] border-b border-[var(--border)]">
              <tr>
                <th className="p-3 font-semibold">Action</th>
                <th className="p-3 font-semibold">{t("colDepartment")}</th>
                <th className="p-3 font-semibold">{t("colDistrict")}</th>
                <th className="p-3 font-semibold">Owner</th>
                <th className="p-3 font-semibold">{t("colStatus")}</th>
              </tr>
            </thead>
            <tbody>
              {list.map((iv) => (
                <tr key={iv.id} className="border-b border-[var(--border)] last:border-b-0">
                  <td className="p-3">
                    <button
                      type="button"
                      onClick={() => setSelectedId(iv.id)}
                      className="text-left text-[var(--accent)] underline min-h-[44px]"
                    >
                      {iv.action_title}
                    </button>
                  </td>
                  <td className="p-3">{iv.department}</td>
                  <td className="p-3">{iv.district}</td>
                  <td className="p-3">{iv.owner_role}</td>
                  <td className="p-3 capitalize">{iv.status.replace("_", " ")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {impact && (
        <section aria-label={t("impactHeading")} className="border border-[var(--border)] rounded p-5 space-y-4">
          <h2 className="text-lg font-semibold">{t("impactHeading")}</h2>
          <p className="text-sm font-medium p-3 border border-[var(--border)] rounded bg-[var(--surface)]">
            {locale === "hi" ? impact.verdict_hi : impact.verdict_en}
          </p>

          <div className="h-64 w-full" aria-label="Before and after weekly complaint trend chart">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={impact.series}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="week" />
                <YAxis />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="treated_count" name="Target district" stroke="#1d4ed8" strokeWidth={2} />
                <Line type="monotone" dataKey="control_count" name="Comparison district" stroke="#6b7280" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>

          {/* Accessible data table alternative for screen readers */}
          <div>
            <h3 className="text-sm font-semibold mb-2">{t("tableFallbackHeading")}</h3>
            <table className="w-full text-sm border-collapse border border-[var(--border)]">
              <thead className="bg-[var(--surface)]">
                <tr>
                  <th className="p-2 border border-[var(--border)] text-left">Week</th>
                  <th className="p-2 border border-[var(--border)] text-left">Period</th>
                  <th className="p-2 border border-[var(--border)] text-left">Target district</th>
                  <th className="p-2 border border-[var(--border)] text-left">Comparison district</th>
                </tr>
              </thead>
              <tbody>
                {impact.series.map((pt) => (
                  <tr key={pt.week}>
                    <td className="p-2 border border-[var(--border)]">{pt.week}</td>
                    <td className="p-2 border border-[var(--border)] capitalize">{pt.period}</td>
                    <td className="p-2 border border-[var(--border)] tabular-nums">{pt.treated_count}</td>
                    <td className="p-2 border border-[var(--border)] tabular-nums">{pt.control_count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
