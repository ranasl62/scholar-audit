"use client";

import { AuditReport } from "@/lib/api";

function pct(value?: number | null) {
  if (value === null || value === undefined) return "—";
  return `${Math.round(value * 1000) / 10}%`;
}

export default function NetworkPanel({ report }: { report: AuditReport }) {
  const collaboration = report.collaboration;
  const topics = report.topics || [];
  if (!collaboration && topics.length === 0) return null;

  const items = collaboration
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
    <section className="card p-6">
      <h2 className="font-serif text-xl">Collaboration and topic map</h2>
      <p className="mt-1 text-sm text-ink/60">
        Field focus, co-author structure, and ORCID coverage help judge whether the publication list is coherent.
      </p>
      {report.fingerprint?.primary_field && (
        <p className="mt-2 text-sm text-ink/70">Primary field: {report.fingerprint.primary_field}</p>
      )}
      {items.length > 0 && (
        <dl className="mt-4 grid grid-cols-2 gap-3 text-sm md:grid-cols-3">
          {items.map(([label, value]) => (
            <div key={String(label)} className="rounded-xl bg-ink/5 p-3">
              <dt className="text-ink/50">{label}</dt>
              <dd className="mt-1 text-lg font-medium">{value}</dd>
            </div>
          ))}
        </dl>
      )}
      {collaboration?.top_coauthors?.length ? (
        <p className="mt-3 text-sm text-ink/70">Most frequent co-authors: {collaboration.top_coauthors.join(", ")}</p>
      ) : null}
      {topics.length > 0 && (
        <div className="mt-5 space-y-2">
          <h3 className="text-sm font-medium">Top topics</h3>
          {topics.map((topic) => (
            <div key={topic.name}>
              <div className="mb-1 flex justify-between text-sm">
                <span>
                  {topic.name}
                  {topic.field ? ` · ${topic.field}` : ""}
                </span>
                <span className="font-medium">{pct(topic.share)}</span>
              </div>
              <div className="h-2 overflow-hidden rounded-full bg-ink/10">
                <div className="h-full bg-pine" style={{ width: `${Math.max(0, Math.min(100, topic.share * 100))}%` }} />
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
