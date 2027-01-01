"use client";

import { AuditReport } from "@/lib/api";

function pct(value?: number | null) {
  if (value === null || value === undefined) return "—";
  return `${Math.round(value * 1000) / 10}%`;
}

export default function MetricsPanel({ report }: { report: AuditReport }) {
  const citation = report.citation_metrics;
  const coverage = report.coverage;
  const items = [
    ["Self-citation sample", pct(citation?.self_citation_rate)],
    ["Co-author citation share", pct(citation?.coauthor_citation_share)],
    ["Independent citation share", pct(citation?.independent_citation_rate)],
    ["Top-3 citation share", pct(citation?.citation_concentration_top3)],
    ["Early citation share", pct(citation?.early_citation_share)],
    ["Citation source-gap share", pct(citation?.citation_source_gap_share)],
    ["Citing works sampled", citation?.citing_sample_size ?? "—"],
    ["Frequent co-authors", citation?.frequent_coauthor_count ?? "—"],
    ["Evidence confidence", pct(coverage?.confidence)],
    ["DOIs found", coverage ? `${coverage.works_with_doi}/${coverage.works_analyzed}` : "—"],
    ["Crossref checked", coverage?.crossref_checked ?? "—"],
    ["Semantic Scholar matched", coverage?.semantic_scholar_matched ?? "—"],
    ["Indexed venues matched", coverage?.venue_matched ?? "—"],
    ["FWCI points", report.score_breakdown.fwci_points],
    ["Venue points", report.score_breakdown.venue_points],
  ];
  return (
    <section className="card p-6">
      <h2 className="font-serif text-xl">Integrity and coverage metrics</h2>
      <p className="mt-1 text-sm text-ink/60">
        These values explain how the quality and risk scores were produced. They are indicators, not a misconduct finding.
      </p>
      <dl className="mt-4 grid grid-cols-2 gap-3 text-sm md:grid-cols-4">
        {items.map(([label, value]) => (
          <div key={String(label)} className="rounded-xl bg-ink/5 p-3">
            <dt className="text-ink/50">{label}</dt>
            <dd className="mt-1 text-lg font-medium">{value}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
