"use client";

import { useState } from "react";
import { AuditFlag } from "@/lib/api";

const TONE: Record<string, string> = {
  HIGH: "border-clay/30 bg-clay/5 text-clay",
  MEDIUM: "border-brass/30 bg-brass/10 text-brass",
  LOW: "border-ink/15 bg-ink/5 text-ink",
};

export default function RiskFlagList({ flags }: { flags: AuditFlag[] }) {
  const [open, setOpen] = useState<string | null>(flags[0]?.flag_code ?? null);

  return (
    <section className="card p-6">
      <h2 className="font-serif text-xl">Statistical, Temporal & Venue Risk Indicators</h2>
      <p className="mt-1 text-sm text-ink/60">
        These indicators describe measurable anomalies. They are not a finding of misconduct.
      </p>
      {flags.length === 0 ? (
        <p className="mt-4 text-sm text-pine">No elevated indicators were recorded for this sample.</p>
      ) : (
        <div className="mt-4 divide-y divide-ink/10">
          {flags.map((flag, index) => {
            const key = `${flag.flag_code}-${index}`;
            const expanded = open === key;
            return (
              <div key={key} className="py-3">
                <button
                  type="button"
                  className="flex w-full items-center justify-between gap-3 text-left"
                  onClick={() => setOpen(expanded ? null : key)}
                >
                  <span className="font-medium">{flag.flag_code.replaceAll("_", " ")}</span>
                  <span className={`rounded-full border px-2 py-0.5 text-xs ${TONE[flag.severity]}`}>{flag.severity}</span>
                </button>
                {expanded && (
                  <div className="mt-2 space-y-2 text-sm text-ink/75">
                    <p>{flag.evidence}</p>
                    {flag.affected_dois.length > 0 && (
                      <p className="break-all text-xs text-ink/55">DOI evidence: {flag.affected_dois.join(", ")}</p>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
