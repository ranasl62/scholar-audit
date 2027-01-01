"use client";

import { AuditReport } from "@/lib/api";
import { SectionHead, StatGrid } from "@/components/ui";

function pct(value?: number | null) {
  if (value === null || value === undefined) return "—";
  return `${Math.round(value * 1000) / 10}%`;
}

export default function NetworkPanel({ report }: { report: AuditReport }) {
  const collaboration = report.collaboration;
  const topics = report.topics || [];
  if (!collaboration && topics.length === 0) return null;

  const items: [string, string | number][] = collaboration
    ? [
        ["Unique co-authors", collaboration.unique_coauthors],
        ["Top co-author share", pct(collaboration.top_coauthor_share)],
        ["Small-team share", pct(collaboration.closed_team_share)],
        ["International share", pct(collaboration.international_share)],
        ["ORCID work groups", report.fingerprint?.orcid_works_count ?? "—"],
        ["Name alternatives", report.fingerprint?.name_alternative_count ?? "—"],
      ]
    : [];

  return (
    <section id="network" className="card scroll-mt-28 p-6 md:p-8">
      <SectionHead
        title="Collaboration and topic map"
        description="Field focus, co-author structure, and ORCID coverage help judge whether the publication list is coherent."
      />
      {report.fingerprint?.primary_field && (
        <p className="mt-3 text-[15px] text-ink">Primary field: {report.fingerprint.primary_field}</p>
      )}
      {items.length > 0 && <StatGrid items={items} columns="md:grid-cols-3" />}
      {collaboration?.top_coauthors?.length ? (
        <p className="mt-4 text-[15px] leading-7 text-ink">Most frequent co-authors: {collaboration.top_coauthors.join(", ")}</p>
      ) : null}
      {topics.length > 0 && (
        <div className="mt-6 space-y-3">
          <h3 className="text-sm font-semibold">Top topics</h3>
          {topics.map((topic) => (
            <div key={topic.name}>
              <div className="mb-1 flex justify-between gap-3 text-sm">
                <span>
                  {topic.name}
                  {topic.field ? ` · ${topic.field}` : ""}
                </span>
                <span className="font-semibold tabular-nums">{pct(topic.share)}</span>
              </div>
              <div className="h-2.5 overflow-hidden rounded-full bg-line">
                <div className="h-full bg-navy" style={{ width: `${Math.max(0, Math.min(100, topic.share * 100))}%` }} />
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
