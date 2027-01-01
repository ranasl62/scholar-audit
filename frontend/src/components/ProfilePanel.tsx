"use client";

import { AuditReport } from "@/lib/api";
import { SectionHead, StatGrid } from "@/components/ui";

const STATUS_STYLES: Record<string, string> = {
  STRONG: "bg-pine/10 text-pine",
  MIXED: "bg-[#F8F1E6] text-brass",
  WEAK: "bg-clay/10 text-clay",
  INCOMPLETE: "bg-paper text-muted",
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

  const items: [string, string | number][] = fingerprint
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
        ["Conference share", pct(fingerprint.conference_share)],
        ["Open-access share", pct(fingerprint.oa_share)],
        ["ORCID DOI overlap", fingerprint.orcid_listed_doi_count == null ? "—" : `${fingerprint.orcid_doi_overlap ?? 0}/${fingerprint.orcid_listed_doi_count}`],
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
    <section id="profile" className="card scroll-mt-28 p-6 md:p-8">
      <SectionHead
        title="Profile fingerprint"
        description="Career structure, authorship role, and dimension scores used to evaluate the profile. These are descriptive indicators."
      />
      {fingerprint?.top_venue && (
        <p className="mt-3 text-[15px] leading-7 text-ink">
          Most frequent venue: {fingerprint.top_venue}
          {fingerprint.author_works_count > fingerprint.works_analyzed
            ? ` · analyzed ${fingerprint.works_analyzed} of ${fingerprint.author_works_count} OpenAlex works`
            : ` · ${fingerprint.works_analyzed} works analyzed`}
        </p>
      )}
      {items.length > 0 && <StatGrid items={items} />}
      {dimensions.length > 0 && (
        <div className="mt-8 space-y-4">
          <h3 className="text-sm font-semibold">Dimension scores</h3>
          {dimensions.map((dimension) => (
            <div key={dimension.key}>
              <div className="mb-1 flex items-center justify-between gap-3 text-sm">
                <span className="font-medium">{dimension.label}</span>
                <span className="flex items-center gap-2">
                  <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${STATUS_STYLES[dimension.status] || "bg-paper"}`}>
                    {dimension.status}
                  </span>
                  <span className="font-semibold tabular-nums">{dimension.score}</span>
                </span>
              </div>
              <div className="h-2.5 overflow-hidden rounded-full bg-line">
                <div className="h-full bg-navy" style={{ width: `${Math.max(0, Math.min(100, dimension.score))}%` }} />
              </div>
              <p className="mt-1 text-sm leading-6 text-muted">{dimension.detail}</p>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
