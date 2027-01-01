"use client";

import { useMemo, useState } from "react";
import { WorkAudit } from "@/lib/api";
import { SectionHead } from "@/components/ui";

const FILTERS = ["All", "Needs review", "Q1", "Conference", "Backdated DOI", "Title mismatch", "Retracted", "Unindexed", "Repository"] as const;

export default function WorksTable({ works }: { works: WorkAudit[] }) {
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<(typeof FILTERS)[number]>("All");

  const rows = useMemo(() => {
    return works.filter((work) => {
      const haystack = `${work.title} ${work.venue_name || ""} ${work.doi || ""}`.toLowerCase();
      if (query && !haystack.includes(query.toLowerCase())) return false;
      if (filter === "All") return true;
      if (filter === "Retracted") return work.is_retracted;
      if (filter === "Repository") return work.venue_tier === "REPOSITORY" || work.badges.includes("Repository");
      if (filter === "Conference") return work.venue_tier === "CONFERENCE" || work.badges.includes("Conference");
      if (filter === "Needs review") return (work.review_priority || 0) >= 35 || work.badges.includes("Needs review");
      return work.badges.includes(filter);
    }).sort((left, right) => (right.review_priority || 0) - (left.review_priority || 0) || (right.publication_year || 0) - (left.publication_year || 0));
  }, [works, query, filter]);

  return (
    <section id="publications" className="card scroll-mt-28 overflow-hidden">
      <div className="flex flex-col gap-4 border-b border-line p-6 md:flex-row md:items-end md:justify-between md:p-8">
        <div>
          <SectionHead title="Publications" />
          <p className="mt-1 text-sm text-muted">
            {rows.length} of {works.length} identity-confirmed works shown
          </p>
        </div>
        <div className="flex flex-col gap-2 sm:flex-row">
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Filter by title, venue, or DOI"
            className="field py-2 text-sm"
          />
          <select
            value={filter}
            onChange={(event) => setFilter(event.target.value as (typeof FILTERS)[number])}
            className="field py-2 text-sm"
          >
            {FILTERS.map((item) => (
              <option key={item}>{item}</option>
            ))}
          </select>
        </div>
      </div>
      <div className="overflow-x-auto">
        <table className="min-w-full text-left text-sm">
          <thead className="bg-paper text-xs font-semibold uppercase tracking-[0.08em] text-muted">
            <tr>
              <th className="px-4 py-3">Year</th>
              <th className="px-4 py-3">Title</th>
              <th className="px-4 py-3">Venue</th>
              <th className="px-4 py-3">Role</th>
              <th className="px-4 py-3">Cites</th>
              <th className="px-4 py-3">FWCI</th>
              <th className="px-4 py-3">Review</th>
              <th className="px-4 py-3">Badges</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((work) => (
              <tr key={`${work.doi || ""}:${work.work_id}:${work.title}`} className="border-t border-line align-top transition hover:bg-paper/80">
                <td className="whitespace-nowrap px-4 py-4 tabular-nums">{work.publication_year ?? "—"}</td>
                <td className="px-4 py-4">
                  <div className="font-semibold text-ink">{work.title}</div>
                  <div className="mt-1 text-sm leading-6 text-muted">
                    {work.publication_kind || work.work_type || "type unknown"}
                    {work.oa_status ? ` · ${work.oa_status}` : ""}
                    {work.author_count ? ` · ${work.author_count} authors` : ""}
                    {work.crossref_created ? ` · Crossref ${work.crossref_created.slice(0, 10)}` : ""}
                    {work.primary_topic ? ` · ${work.primary_topic}` : ""}
                    {work.semantic_citation_count != null ? ` · S2 cites ${work.semantic_citation_count}` : ""}
                  </div>
                  {work.doi && (
                    <a className="mt-1 inline-block text-sm font-medium text-navy underline underline-offset-2" href={`https://doi.org/${work.doi}`} target="_blank" rel="noreferrer">
                      {work.doi}
                    </a>
                  )}
                </td>
                <td className="px-4 py-4 text-ink">{work.venue_name || "—"}</td>
                <td className="whitespace-nowrap px-4 py-4">
                  {work.author_position || "—"}
                  {work.is_corresponding ? " · corr." : ""}
                  {work.contributor_roles?.length ? (
                    <div className="mt-1 max-w-[10rem] text-sm text-muted">{work.contributor_roles.join(", ")}</div>
                  ) : null}
                </td>
                <td className="px-4 py-4 tabular-nums">{work.cited_by_count}</td>
                <td className="px-4 py-4 tabular-nums">{work.fwci == null ? "—" : work.fwci.toFixed(2)}</td>
                <td className="px-4 py-4 tabular-nums">{work.review_priority ?? 0}</td>
                <td className="px-4 py-4">
                  <div className="flex flex-wrap gap-1">
                    {work.badges.map((badge) => (
                      <span key={badge} className="rounded-full border border-line bg-paper px-2 py-0.5 text-xs font-medium text-ink">
                        {badge}
                      </span>
                    ))}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
