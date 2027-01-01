"use client";

import { useState } from "react";
import { AuditFlag } from "@/lib/api";
import { SectionHead } from "@/components/ui";

const TONE: Record<string, string> = {
  HIGH: "border-clay/30 bg-clay/10 text-clay",
  MEDIUM: "border-brass/30 bg-[#F8F1E6] text-brass",
  LOW: "border-line bg-paper text-ink",
};

export default function RiskFlagList({ flags }: { flags: AuditFlag[] }) {
  const [open, setOpen] = useState<string | null>(flags[0] ? `${flags[0].flag_code}-0` : null);

  return (
    <section id="indicators" className="card scroll-mt-28 p-6 md:p-8">
      <SectionHead
        title="Statistical, Temporal & Venue Risk Indicators"
        description="These indicators describe measurable anomalies. They are not a finding of misconduct."
      />
      {flags.length === 0 ? (
        <p className="mt-4 text-[15px] font-medium text-pine">No elevated indicators were recorded for this sample.</p>
      ) : (
        <div className="mt-5 divide-y divide-line">
          {flags.map((flag, index) => {
            const key = `${flag.flag_code}-${index}`;
            const expanded = open === key;
            return (
              <div key={key} className="py-4">
                <button
                  type="button"
                  className="flex w-full items-center justify-between gap-3 text-left"
                  onClick={() => setOpen(expanded ? null : key)}
                >
                  <span className="font-semibold">{flag.flag_code.replaceAll("_", " ")}</span>
                  <span className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold ${TONE[flag.severity]}`}>
                    {flag.severity}
                  </span>
                </button>
                {expanded && (
                  <div className="mt-3 space-y-2 text-[15px] leading-7 text-ink">
                    <p>{flag.evidence}</p>
                    {flag.affected_dois.length > 0 && (
                      <p className="break-all text-sm text-muted">DOI evidence: {flag.affected_dois.join(", ")}</p>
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
