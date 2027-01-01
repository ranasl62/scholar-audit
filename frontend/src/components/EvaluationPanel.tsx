"use client";

import { AuditReport } from "@/lib/api";
import { SectionHead } from "@/components/ui";

const LEVEL_STYLES: Record<string, string> = {
  ELEVATED_REVIEW: "bg-clay/10 text-clay",
  FOCUSED_REVIEW: "bg-[#F8F1E6] text-brass",
  ROUTINE_REVIEW: "bg-pine/10 text-pine",
};

const TONE: Record<string, string> = {
  HIGH: "text-clay",
  MEDIUM: "text-brass",
  LOW: "text-muted",
};

export default function EvaluationPanel({ report }: { report: AuditReport }) {
  const evaluation = report.evaluation;
  if (!evaluation) return null;
  return (
    <section id="evaluation" className="card scroll-mt-28 p-6 md:p-8">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <SectionHead title="Profile evaluation" description={evaluation.headline} />
        <span className={`rounded-full px-3 py-1 text-xs font-semibold ${LEVEL_STYLES[evaluation.review_level] || "bg-paper text-ink"}`}>
          {evaluation.review_level.replaceAll("_", " ")}
        </span>
      </div>
      {evaluation.career_stage_reading && (
        <p className="mt-4 rounded-xl border border-line bg-paper p-4 text-[15px] leading-7 text-ink">
          {evaluation.career_stage_reading}
        </p>
      )}
      {(evaluation.contribution_reading || evaluation.service_reading) && (
        <div className="mt-3 grid gap-3 md:grid-cols-2">
          {evaluation.contribution_reading && (
            <p className="rounded-xl border border-line bg-paper p-4 text-[15px] leading-7 text-ink">
              {evaluation.contribution_reading}
            </p>
          )}
          {evaluation.service_reading && (
            <p className="rounded-xl border border-line bg-paper p-4 text-[15px] leading-7 text-ink">
              {evaluation.service_reading}
            </p>
          )}
        </div>
      )}
      {(evaluation.quality_reading || evaluation.risk_reading) && (
        <div className="mt-4 grid gap-3 md:grid-cols-2">
          {evaluation.quality_reading && (
            <p className="rounded-xl border border-pine/20 bg-pine/5 p-4 text-[15px] leading-7 text-ink">
              {evaluation.quality_reading}
            </p>
          )}
          {evaluation.risk_reading && (
            <p className="rounded-xl border border-clay/20 bg-clay/5 p-4 text-[15px] leading-7 text-ink">
              {evaluation.risk_reading}
            </p>
          )}
        </div>
      )}
      <div className="mt-6 grid gap-5 md:grid-cols-3">
        <div>
          <h3 className="text-sm font-semibold text-ink">Strengths</h3>
          <ul className="mt-2 list-disc space-y-2 pl-5 text-[15px] leading-6 text-ink">
            {(evaluation.strengths.length
              ? evaluation.strengths
              : ["No strong positive signals were isolated from the current sample."]
            ).map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
        <div>
          <h3 className="text-sm font-semibold text-ink">Concerns</h3>
          <ul className="mt-2 list-disc space-y-2 pl-5 text-[15px] leading-6 text-ink">
            {(evaluation.concerns.length ? evaluation.concerns : ["No medium or high indicators were recorded."]).map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
        <div>
          <h3 className="text-sm font-semibold text-ink">Recommended checks</h3>
          <ul className="mt-2 list-disc space-y-2 pl-5 text-[15px] leading-6 text-ink">
            {evaluation.recommended_checks.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
      </div>
      {evaluation.review_queue && evaluation.review_queue.length > 0 && (
        <div className="mt-8">
          <h3 className="text-sm font-semibold">Priority review queue</h3>
          <p className="mt-1 text-sm text-muted">Inspect these works first. Each item is an indicator, not a misconduct finding.</p>
          <ul className="mt-3 space-y-3">
            {evaluation.review_queue.map((item, index) => (
              <li key={`${item.work_id || item.title}-${index}`} className="rounded-xl border border-line p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="font-semibold">{item.title}</p>
                  <span className={`text-xs font-semibold ${TONE[item.severity] || ""}`}>{item.severity}</span>
                </div>
                <p className="mt-1 text-sm text-muted">
                  {item.year ?? "Year unknown"}
                  {item.doi ? ` · ${item.doi}` : ""}
                </p>
                <p className="mt-2 text-[15px] leading-6 text-ink">{item.reason}</p>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
