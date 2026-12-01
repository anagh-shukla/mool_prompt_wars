"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { moolApi } from "@/lib/api/client";
import { useUi } from "@/lib/i18n/context";

export default function IssueDetailPage() {
  const params = useParams<{ id: string }>();
  const clusterId = params.id;
  const router = useRouter();
  const queryClient = useQueryClient();
  const { locale, t } = useUi();
  const [editNote, setEditNote] = useState("");
  const [showEditBox, setShowEditBox] = useState(false);

  const { data: issue, isLoading } = useQuery({
    queryKey: ["issue", clusterId],
    queryFn: () => moolApi.getIssue(clusterId),
  });

  const feedbackMutation = useMutation({
    mutationFn: (vars: { hypothesis_id: string; decision: "accept" | "reject" | "edit"; comment?: string }) =>
      moolApi.submitFeedback(clusterId, vars),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["issue", clusterId] });
      queryClient.invalidateQueries({ queryKey: ["issues"] });
      setShowEditBox(false);
    },
  });

  const startActionMutation = useMutation({
    mutationFn: (vars: { hypothesis_id: string; action_title: string; owner_role: string; review_days: number }) =>
      moolApi.createIntervention(vars),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["interventions"] });
      router.push("/interventions");
    },
  });

  if (isLoading) {
    return <div className="p-6 border border-[var(--border)] rounded">Loading...</div>;
  }
  if (!issue) {
    return (
      <div className="p-6 border border-[var(--border)] rounded">
        <p className="text-sm">Issue not found.</p>
        <Link href="/" className="underline text-sm mt-2 inline-block">{t("backToIssues")}</Link>
      </div>
    );
  }

  const topHyp = issue.hypotheses[0];

  return (
    <div className="space-y-6">
      <div>
        <Link href="/" className="text-sm underline text-[var(--accent)] min-h-[44px] inline-flex items-center">
          ← {t("backToIssues")}
        </Link>
        <h1 className="text-2xl font-semibold mt-1">
          {locale === "hi" ? issue.issue_title_hi : issue.issue_title_en}
        </h1>
        <p className="text-sm text-[var(--muted)] mt-1">
          {issue.department} · {issue.district} · {issue.complaint_count} complaints ({issue.repeat_pct}% repeat)
        </p>
      </div>

      {/* 3-sentence plain-language summary with sources */}
      <section className="border border-[var(--border)] rounded p-5 bg-[var(--surface)]">
        <h2 className="text-base font-semibold">{t("summaryHeading")}</h2>
        <p className="mt-2 text-sm leading-relaxed">
          {locale === "hi" ? issue.summary_hi : issue.summary_en}
        </p>
        <p className="mt-3 text-xs text-[var(--muted)]">
          <strong>{t("sourcesLabel")}:</strong> {issue.cited_complaint_ids.join(", ")}
        </p>
      </section>

      {topHyp && (
        <div className="space-y-6">
          {/* What we found */}
          <section className="border border-[var(--border)] rounded p-5">
            <h2 className="text-base font-semibold">{t("whatWeFound")}</h2>
            <table className="w-full text-sm mt-3 border-collapse">
              <thead>
                <tr className="border-b border-[var(--border)] text-left">
                  <th className="py-2 pr-4 font-medium">Signal</th>
                  <th className="py-2 pr-4 font-medium">Measured Value</th>
                  <th className="py-2 font-medium">Weight</th>
                </tr>
              </thead>
              <tbody>
                {topHyp.evidence.map((ev) => (
                  <tr key={ev.signal} className="border-b border-[var(--border)] last:border-b-0">
                    <td className="py-2 pr-4">{ev.signal.replaceAll("_", " ")}</td>
                    <td className="py-2 pr-4 tabular-nums">{(ev.value * 100).toFixed(0)}%</td>
                    <td className="py-2 tabular-nums">{(ev.weight * 100).toFixed(0)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          {/* Likely cause + counter-evidence */}
          <section className="border border-[var(--border)] rounded p-5">
            <h2 className="text-base font-semibold">{t("likelyCause")}</h2>
            <p className="mt-2 text-sm font-medium">
              {locale === "hi" ? topHyp.label_hi : topHyp.label_en} ({Math.round(topHyp.score * 100)}%)
            </p>
            <div className="mt-4">
              <h3 className="text-sm font-semibold">{t("arguesAgainst")}</h3>
              <ul className="list-disc list-inside text-sm text-[var(--muted)] mt-1 space-y-1">
                {topHyp.counter_evidence.map((c) => (
                  <li key={c}>{c}</li>
                ))}
              </ul>
            </div>
            <div className="mt-4">
              <h3 className="text-sm font-semibold">{t("whatConfirms")}</h3>
              <ul className="list-disc list-inside text-sm text-[var(--muted)] mt-1 space-y-1">
                {topHyp.confirm_data.map((d) => (
                  <li key={d}>{d}</li>
                ))}
              </ul>
            </div>
          </section>

          {/* Suggested action + Officer feedback + Primary Start action */}
          <section className="border border-[var(--border)] rounded p-5 bg-[var(--surface)] space-y-4">
            <h2 className="text-base font-semibold">{t("suggestedAction")}</h2>
            <p className="text-sm">
              {locale === "hi" ? topHyp.recommended_action_hi : topHyp.recommended_action_en}
            </p>
            <p className="text-xs text-[var(--muted)]">
              Owner: {topHyp.owner_role} · Expected indicator: {topHyp.expected_indicator}
            </p>

            <div className="flex flex-wrap items-center gap-3 pt-2">
              <button
                type="button"
                onClick={() => feedbackMutation.mutate({ hypothesis_id: topHyp.id, decision: "accept" })}
                className="px-4 min-h-[44px] text-sm font-medium border border-[var(--border)] rounded bg-[var(--bg)]"
              >
                {t("btnAccept")}
              </button>
              <button
                type="button"
                onClick={() => feedbackMutation.mutate({ hypothesis_id: topHyp.id, decision: "reject" })}
                className="px-4 min-h-[44px] text-sm font-medium border border-[var(--border)] rounded bg-[var(--bg)]"
              >
                {t("btnNotUseful")}
              </button>
              <button
                type="button"
                onClick={() => setShowEditBox((v) => !v)}
                className="px-4 min-h-[44px] text-sm font-medium border border-[var(--border)] rounded bg-[var(--bg)]"
              >
                {t("btnEdit")}
              </button>
              <button
                type="button"
                onClick={() =>
                  startActionMutation.mutate({
                    hypothesis_id: topHyp.id,
                    action_title: topHyp.recommended_action_en.slice(0, 120),
                    owner_role: topHyp.owner_role,
                    review_days: topHyp.review_days,
                  })
                }
                className="ml-auto px-5 min-h-[44px] text-sm font-semibold rounded bg-[var(--accent)] text-[var(--accent-fg)]"
              >
                {t("btnStartAction")}
              </button>
            </div>

            {showEditBox && (
              <div className="pt-3 space-y-2">
                <label htmlFor="edit-note" className="block text-sm font-medium">
                  Officer note
                </label>
                <textarea
                  id="edit-note"
                  rows={2}
                  value={editNote}
                  onChange={(e) => setEditNote(e.target.value)}
                  className="w-full p-2 border border-[var(--border)] rounded bg-[var(--bg)] text-sm"
                />
                <button
                  type="button"
                  onClick={() =>
                    feedbackMutation.mutate({
                      hypothesis_id: topHyp.id,
                      decision: "edit",
                      comment: editNote,
                    })
                  }
                  className="px-4 min-h-[44px] text-sm font-medium border border-[var(--border)] rounded bg-[var(--bg)]"
                >
                  Save edit
                </button>
              </div>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
