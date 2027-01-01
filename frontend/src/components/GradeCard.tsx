"use client";

import { AuditReport } from "@/lib/api";

const GRADE_STYLES: Record<string, string> = {
  A: "bg-pine text-white",
  "A+": "bg-pine text-white",
  B: "bg-emerald-700 text-white",
  C: "bg-brass text-white",
  D: "bg-orange-700 text-white",
  F: "bg-clay text-white",
};

function Bar({ label, value, tone }: { label: string; value: number; tone: string }) {
  return (
    <div>
      <div className="mb-1 flex justify-between text-sm">
        <span>{label}</span>
        <span className="font-medium">{value}</span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-ink/10">
        <div className={`h-full ${tone}`} style={{ width: `${Math.max(0, Math.min(100, value))}%` }} />
      </div>
    </div>
  );
}

export default function GradeCard({ report }: { report: AuditReport }) {
  return (
    <section className="card grid gap-6 p-6 md:grid-cols-[180px_1fr]">
      <div className="flex flex-col items-center justify-center gap-3">
        <div className={`flex h-28 w-28 items-center justify-center rounded-full text-4xl font-semibold ${GRADE_STYLES[report.overall_grade] || "bg-ink text-white"}`}>
          {report.overall_grade}
        </div>
        <p className="text-center text-xs uppercase tracking-[0.18em] text-ink/60">Overall grade</p>
      </div>
      <div className="space-y-4">
        <div>
          <h1 className="font-serif text-3xl">{report.full_name}</h1>
          <p className="mt-1 text-sm text-ink/70">
            {report.affiliation || "Affiliation not listed"}
            {report.orcid ? ` · ORCID ${report.orcid}` : ""}
            {` · OpenAlex ${report.openalex_id}`}
          </p>
        </div>
        <div className="grid gap-3 sm:grid-cols-2">
          <Bar label="Quality score" value={report.quality_score} tone="bg-pine" />
          <Bar label="Risk score" value={report.risk_score} tone="bg-clay" />
        </div>
        <dl className="grid grid-cols-2 gap-3 text-sm sm:grid-cols-4">
          <div>
            <dt className="text-ink/50">H-index</dt>
            <dd className="text-lg font-medium">{report.h_index ?? "—"}</dd>
          </div>
          <div>
            <dt className="text-ink/50">FWCI (mean)</dt>
            <dd className="text-lg font-medium">{report.score_breakdown.mean_fwci ?? "—"}</dd>
          </div>
          <div>
            <dt className="text-ink/50">Works</dt>
            <dd className="text-lg font-medium">{report.works_count}</dd>
          </div>
          <div>
            <dt className="text-ink/50">Citations</dt>
            <dd className="text-lg font-medium">{report.cited_by_count.toLocaleString()}</dd>
          </div>
          <div>
            <dt className="text-ink/50">i10-index</dt>
            <dd className="text-lg font-medium">{report.i10_index ?? "—"}</dd>
          </div>
          <div>
            <dt className="text-ink/50">Citations / work</dt>
            <dd className="text-lg font-medium">{report.fingerprint?.citations_per_work ?? "—"}</dd>
          </div>
        </dl>
        <p className="text-xs text-ink/55">
          {report.framing}. Effective score {report.effective_score}.
          {report.fingerprint?.career_stage ? ` Career stage: ${report.fingerprint.career_stage.replaceAll("_", " ").toLowerCase()}.` : ""}
          {report.evaluation?.provisional ? " Grade is provisional because evidence coverage is limited." : ""}
        </p>
      </div>
    </section>
  );
}
