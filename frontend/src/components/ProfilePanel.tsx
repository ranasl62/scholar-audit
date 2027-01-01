"use client";

import { AuditReport } from "@/lib/api";

const STATUS_STYLES: Record<string, string> = {
  STRONG: "bg-pine/10 text-pine",
  MIXED: "bg-brass/15 text-brass",
  WEAK: "bg-clay/10 text-clay",
  INCOMPLETE: "bg-ink/10 text-ink/70",
};

function pct(value?: number | null) {
  if (value === null || value === undefined) return "—";
  return `${Math.round(value * 1000) / 10}%`;
}

function num(value?: number | null) {
  if (value === null || value === undefined) return "—";
  return String(value);
}

export default function ProfilePanel({ report }: { report: AuditReport }) {
  const fingerprint = report.fingerprint;
  const dimensions = report.evaluation?.dimensions || [];
  if (!fingerprint && dimensions.length === 0) return null;

  const items = fingerprint
    ? [
        ["Career span", fingerprint.career_start && fingerprint.career_end ? `${fingerprint.career_start}–${fingerprint.career_end}` : "—"],
        ["Papers / year", num(fingerprint.papers_per_year)],
        ["Citations / work", num(fingerprint.citations_per_work)],
        ["Median citations", num(fingerprint.median_citations)],
        ["Uncited share", pct(fingerprint.uncited_share)],
        ["Works in last 3 years", fingerprint.recent_3y_works],
        ["First/sole author", pct(fingerprint.first_or_sole_author_share)],
        ["Last author", pct(fingerprint.last_author_share)],
        ["Corresponding author", pct(fingerprint.corresponding_share)],
        ["Mean authors / work", num(fingerprint.mean_author_count)],
        ["Hyperauthored share", pct(fingerprint.hyperauthored_share)],
        ["Unique venues", fingerprint.unique_venues],
        ["Top venue share", pct(fingerprint.top_venue_share)],
        ["Preprint/repository share", pct(fingerprint.preprint_or_repo_share)],
        ["Sample h-index", num(fingerprint.computed_h_index)],
        ["Citation trend", fingerprint.citation_trend || "—"],
        ["Career stage", fingerprint.career_stage?.replaceAll("_", " ") || "—"],
        ["Primary field", fingerprint.primary_field || "—"],
        ["Unique co-authors", fingerprint.unique_coauthors ?? "—"],
        ["ORCID work groups", fingerprint.orcid_works_count ?? "—"],
        ["Lead contribution", pct(fingerprint.lead_contribution_share)],
        ["CRediT coverage", pct(fingerprint.credit_role_coverage)],
        ["ORCID on authorships", pct(fingerprint.authorship_orcid_share)],
      ]
    : [];

  return (
    <section className="card p-6">
      <h2 className="font-serif text-xl">Profile fingerprint</h2>
      <p className="mt-1 text-sm text-ink/60">
        Career structure, authorship role, and dimension scores used to evaluate the profile. These are descriptive indicators.
      </p>
      {fingerprint?.top_venue && (
        <p className="mt-2 text-sm text-ink/70">
          Most frequent venue: {fingerprint.top_venue}
          {fingerprint.author_works_count > fingerprint.works_analyzed
            ? ` · analyzed ${fingerprint.works_analyzed} of ${fingerprint.author_works_count} OpenAlex works`
            : ` · ${fingerprint.works_analyzed} works analyzed`}
        </p>
      )}
      {items.length > 0 && (
        <dl className="mt-4 grid grid-cols-2 gap-3 text-sm md:grid-cols-4">
          {items.map(([label, value]) => (
            <div key={String(label)} className="rounded-xl bg-ink/5 p-3">
              <dt className="text-ink/50">{label}</dt>
              <dd className="mt-1 text-lg font-medium">{value}</dd>
            </div>
          ))}
        </dl>
      )}
      {dimensions.length > 0 && (
        <div className="mt-6 space-y-3">
          <h3 className="text-sm font-medium">Dimension scores</h3>
          {dimensions.map((dimension) => (
            <div key={dimension.key}>
              <div className="mb-1 flex items-center justify-between gap-3 text-sm">
                <span>{dimension.label}</span>
                <span className="flex items-center gap-2">
                  <span className={`rounded-full px-2 py-0.5 text-xs ${STATUS_STYLES[dimension.status] || "bg-ink/10"}`}>
                    {dimension.status}
                  </span>
                  <span className="font-medium">{dimension.score}</span>
                </span>
              </div>
              <div className="h-2 overflow-hidden rounded-full bg-ink/10">
                <div className="h-full bg-pine" style={{ width: `${Math.max(0, Math.min(100, dimension.score))}%` }} />
              </div>
              <p className="mt-1 text-xs text-ink/55">{dimension.detail}</p>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
