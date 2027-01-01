"use client";

import { AuditReport } from "@/lib/api";
import { StatTile } from "@/components/ui";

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
      <div className="mb-1 flex justify-between text-sm font-medium">
        <span>{label}</span>
        <span className="tabular-nums">{value}</span>
      </div>
      <div className="h-2.5 overflow-hidden rounded-full bg-line">
        <div className={`h-full ${tone}`} style={{ width: `${Math.max(0, Math.min(100, value))}%` }} />
      </div>
    </div>
  );
}

export default function GradeCard({ report }: { report: AuditReport }) {
  const analyzed = report.works.length;
  const listed = report.fingerprint?.author_works_count || report.works_count;
  const worksLabel = analyzed !== listed ? `${analyzed} / ${listed}` : analyzed;
  const metrics: [string, string | number][] = [
    ["H-index", report.h_index ?? "—"],
    ["FWCI (mean)", report.score_breakdown.mean_fwci ?? "—"],
    ["Works analyzed", worksLabel],
    ["Citations", report.cited_by_count.toLocaleString()],
    ["i10-index", report.i10_index ?? "—"],
    ["Citations / work", report.fingerprint?.citations_per_work ?? "—"],
  ];

  return (
    <section id="summary" className="card grid scroll-mt-28 gap-6 p-6 md:grid-cols-[180px_1fr] md:p-8">
      <div className="flex flex-col items-center justify-center gap-3">
        <div
          className={`flex h-28 w-28 items-center justify-center rounded-full text-4xl font-semibold shadow-card ${
            GRADE_STYLES[report.overall_grade] || "bg-navy text-white"
          }`}
        >
          {report.overall_grade}
        </div>
        <p className="text-center text-xs font-semibold uppercase tracking-[0.16em] text-muted">Overall grade</p>
      </div>
      <div className="space-y-5">
        <div>
          <h1 className="font-serif text-3xl tracking-tight md:text-4xl">{report.full_name}</h1>
          <p className="mt-2 text-[15px] leading-7 text-muted">
            {report.affiliation || "Affiliation not listed"}
            {report.orcid ? ` · ORCID ${report.orcid}` : ""}
            {` · OpenAlex ${report.openalex_id}`}
          </p>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <Bar label="Quality score" value={report.quality_score} tone="bg-pine" />
          <Bar label="Risk score" value={report.risk_score} tone="bg-clay" />
        </div>
        <dl className="grid grid-cols-2 gap-3 text-sm sm:grid-cols-3">
          {metrics.map(([label, value]) => (
            <StatTile key={label} label={label} value={value} />
          ))}
        </dl>
        <p className="text-sm leading-6 text-muted">
          {report.framing}. Effective score {report.effective_score}.
          {report.fingerprint?.career_stage
            ? ` Career stage: ${report.fingerprint.career_stage.replaceAll("_", " ").toLowerCase()}.`
            : ""}
          {report.evaluation?.provisional
            ? report.report_source === "orcid_crossref"
              ? " Grade is provisional because OpenAlex works were unavailable."
              : " Grade is provisional because evidence coverage is limited."
            : ""}
        </p>
        {report.report_source === "orcid_crossref" && (
          <p className="rounded-xl border border-brass/30 bg-[#F8F1E6] px-4 py-3 text-sm leading-6 text-ink">
            OpenAlex works were temporarily unavailable. This report uses the public ORCID work list plus Crossref and
            DataCite DOI records. Treat the grade as provisional until OpenAlex works can be loaded.
          </p>
        )}
        {analyzed !== listed && report.report_source !== "orcid_crossref" && (
          <p className="rounded-xl border border-line bg-paper px-4 py-3 text-sm leading-6 text-ink">
            {analyzed} identity-confirmed works are used in this report. OpenAlex listed {listed} works on the author
            record.
          </p>
        )}
        {report.identity?.mixed_cluster && (
          <p className="rounded-xl border border-clay/30 bg-clay/5 px-4 py-3 text-sm leading-6 text-ink">
            {report.identity.summary} OpenAlex listed {report.identity.cluster_works_count} works and{" "}
            {report.identity.cluster_cited_by_count.toLocaleString()} citations for this author cluster.
          </p>
        )}
      </div>
    </section>
  );
}
