"use client";

import React from "react";
import { useUi } from "@/lib/i18n/context";

export default function HelpPage() {
  const { t } = useUi();
  return (
    <div className="max-w-3xl space-y-6">
      <h1 className="text-2xl font-semibold">{t("helpTitle")}</h1>
      <section className="border border-[var(--border)] rounded p-5 space-y-3 text-sm">
        <h2 className="text-base font-semibold">1. Review recurring issues</h2>
        <p>
          MOOL groups similar complaints and flags repeat patterns (such as the same hand pump
          breaking repeatedly or a ration shop running out of stock). Small groups with fewer than
          5 complaints are automatically hidden to protect citizen privacy.
        </p>
      </section>
      <section className="border border-[var(--border)] rounded p-5 space-y-3 text-sm">
        <h2 className="text-base font-semibold">2. Accept, reject, or edit suggestions</h2>
        <p>
          Every root-cause suggestion is a draft. Officers review the supporting evidence and
          counter-evidence before accepting, rejecting, or editing it. No automated action is ever
          taken against citizens or officers.
        </p>
      </section>
      <section className="border border-[var(--border)] rounded p-5 space-y-3 text-sm">
        <h2 className="text-base font-semibold">3. Track preventive interventions</h2>
        <p>
          When you start an action, MOOL compares weekly complaints before and after the
          intervention against a comparison district and reports when data is still too thin to be
          certain.
        </p>
      </section>
    </div>
  );
}
