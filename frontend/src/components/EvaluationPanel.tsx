"use client";

import { AuditReport } from "@/lib/api";

const LEVEL_STYLES: Record<string, string> = {
  ELEVATED_REVIEW: "bg-clay/10 text-clay",
  FOCUSED_REVIEW: "bg-brass/15 text-brass",
  ROUTINE_REVIEW: "bg-pine/10 text-pine",
};

const TONE: Record<string, string> = {
  HIGH: "text-clay",
  MEDIUM: "text-brass",
  LOW: "text-ink/70",
};

export default function EvaluationPanel({ report }: { report: AuditReport }) {
  const evaluation = report.evaluation;
  if (!evaluation) return null;
  return (
    <section className="card p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="font-serif text-xl">Profile evaluation</h2>
        <span className={`rounded-full px-3 py-1 text-xs font-medium ${LEVEL_STYLES[evaluation.review_level] || "bg-ink/10"}`}>
          {evaluation.review_level.replaceAll("_", " ")}
        </span>
      </div>
      <p className="mt-3 text-sm text-ink/75">{evaluation.headline}</p>
      {evaluation.career_stage_reading && (
        <p className="mt-3 rounded-xl bg-ink/5 p-3 text-sm text-ink/75">{evaluation.career_stage_reading}</p>
      )}
      {(evaluation.contribution_reading || evaluation.service_reading) && (
        <div className="mt-3 grid gap-3 md:grid-cols-2">
          {evaluation.contribution_reading && (
            <p className="rounded-xl bg-ink/5 p-3 text-sm text-ink/75">{evaluation.contribution_reading}</p>
          )}
          {evaluation.service_reading && (
            <p className="rounded-xl bg-ink/5 p-3 text-sm text-ink/75">{evaluation.service_reading}</p>
          )}
        </div>
      )}
      {(evaluation.quality_reading || evaluation.risk_reading) && (
        <div className="mt-4 grid gap-3 md:grid-cols-2">
          {evaluation.quality_reading && (
            <p className="rounded-xl bg-pine/5 p-3 text-sm text-ink/75">{evaluation.quality_reading}</p>
          )}
          {evaluation.risk_reading && (
            <p className="rounded-xl bg-clay/5 p-3 text-sm text-ink/75">{evaluation.risk_reading}</p>
          )}
        </div>
      )}
      <div className="mt-5 grid gap-5 md:grid-cols-3">
        <div>
          <h3 className="text-sm font-medium">Strengths</h3>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-ink/70">
            {(evaluation.strengths.length ? evaluation.strengths : ["No strong positive signals were isolated from the current sample."]).map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
        <div>
          <h3 className="text-sm font-medium">Concerns</h3>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-ink/70">
            {(evaluation.concerns.length ? evaluation.concerns : ["No medium or high indicators were recorded."]).map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
        <div>
          <h3 className="text-sm font-medium">Recommended checks</h3>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-ink/70">
            {evaluation.recommended_checks.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
      </div>
      {evaluation.review_queue && evaluation.review_queue.length > 0 && (
        <div className="mt-6">
          <h3 className="text-sm font-medium">Priority review queue</h3>
          <p className="mt-1 text-xs text-ink/55">Inspect these works first. Each item is an indicator, not a misconduct finding.</p>
          <ul className="mt-3 space-y-3">
            {evaluation.review_queue.map((item, index) => (
              <li key={`${item.work_id || item.title}-${index}`} className="rounded-xl border border-ink/10 p-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="font-medium">{item.title}</p>
                  <span className={`text-xs font-medium ${TONE[item.severity] || ""}`}>{item.severity}</span>
                </div>
                <p className="mt-1 text-xs text-ink/50">{item.year ?? "Year unknown"}{item.doi ? ` · ${item.doi}` : ""}</p>
                <p className="mt-2 text-sm text-ink/70">{item.reason}</p>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
