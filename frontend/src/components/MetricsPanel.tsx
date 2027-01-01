"use client";

import { AuditReport } from "@/lib/api";
import { SectionHead, StatGrid } from "@/components/ui";

function pct(value?: number | null) {
  if (value === null || value === undefined) return "—";
  return `${Math.round(value * 1000) / 10}%`;
}

export default function MetricsPanel({ report }: { report: AuditReport }) {
  const citation = report.citation_metrics;
  const coverage = report.coverage;
  const items: [string, string | number][] = [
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
    ["Indexed or conference venues", coverage?.venue_matched ?? "—"],
    ["Conference papers", report.quartile_distribution.Conference ?? 0],
    ["Open-access share", pct(report.fingerprint?.oa_share)],
    ["FWCI points", report.score_breakdown.fwci_points],
    ["Venue points", report.score_breakdown.venue_points],
  ];
  return (
    <section id="metrics" className="card scroll-mt-28 p-6 md:p-8">
      <SectionHead
        title="Integrity and coverage metrics"
        description="These values explain how the quality and risk scores were produced. They are indicators, not a misconduct finding."
      />
      <StatGrid items={items} />
    </section>
  );
}
