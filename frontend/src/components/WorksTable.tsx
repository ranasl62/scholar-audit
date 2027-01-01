"use client";

import { useMemo, useState } from "react";
import { WorkAudit } from "@/lib/api";

const FILTERS = ["All", "Needs review", "Q1", "Backdated DOI", "Title mismatch", "Retracted", "Unindexed", "Repository"] as const;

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
      if (filter === "Needs review") return (work.review_priority || 0) >= 35 || work.badges.includes("Needs review");
      return work.badges.includes(filter);
    }).sort((left, right) => (right.review_priority || 0) - (left.review_priority || 0) || (right.publication_year || 0) - (left.publication_year || 0));
  }, [works, query, filter]);

  return (
    <section className="card overflow-hidden">
      <div className="flex flex-col gap-3 border-b border-ink/10 p-6 md:flex-row md:items-center md:justify-between">
        <div>
          <h2 className="font-serif text-xl">Publications</h2>
          <p className="text-sm text-ink/60">{rows.length} of {works.length} works shown</p>
        </div>
        <div className="flex flex-col gap-2 sm:flex-row">
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Filter by title, venue, or DOI"
            className="rounded-lg border border-ink/15 bg-white px-3 py-2 text-sm"
          />
          <select
            value={filter}
            onChange={(event) => setFilter(event.target.value as (typeof FILTERS)[number])}
            className="rounded-lg border border-ink/15 bg-white px-3 py-2 text-sm"
          >
            {FILTERS.map((item) => (
              <option key={item}>{item}</option>
            ))}
          </select>
        </div>
      </div>
      <div className="overflow-x-auto">
        <table className="min-w-full text-left text-sm">
          <thead className="bg-ink/5 text-xs uppercase tracking-wide text-ink/55">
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
              <tr key={work.work_id} className="border-t border-ink/10 align-top">
                <td className="px-4 py-3 whitespace-nowrap">{work.publication_year ?? "—"}</td>
                <td className="px-4 py-3">
                  <div className="font-medium">{work.title}</div>
                  <div className="text-xs text-ink/50">
                    {work.work_type || "type unknown"}
                    {work.author_count ? ` · ${work.author_count} authors` : ""}
                    {work.crossref_created ? ` · Crossref ${work.crossref_created.slice(0, 10)}` : ""}
                    {work.primary_topic ? ` · ${work.primary_topic}` : ""}
                    {work.semantic_citation_count != null ? ` · S2 cites ${work.semantic_citation_count}` : ""}
                  </div>
                  {work.doi && (
                    <a className="text-xs text-pine underline" href={`https://doi.org/${work.doi}`} target="_blank" rel="noreferrer">
                      {work.doi}
                    </a>
                  )}
                </td>
                <td className="px-4 py-3">{work.venue_name || "—"}</td>
                <td className="px-4 py-3 whitespace-nowrap">
                  {work.author_position || "—"}
                  {work.is_corresponding ? " · corr." : ""}
                  {work.contributor_roles?.length ? (
                    <div className="mt-1 max-w-[10rem] text-xs text-ink/50">{work.contributor_roles.join(", ")}</div>
                  ) : null}
                </td>
                <td className="px-4 py-3">{work.cited_by_count}</td>
                <td className="px-4 py-3">{work.fwci == null ? "—" : work.fwci.toFixed(2)}</td>
                <td className="px-4 py-3">{work.review_priority ?? 0}</td>
                <td className="px-4 py-3">
                  <div className="flex flex-wrap gap-1">
                    {work.badges.map((badge) => (
                      <span key={badge} className="rounded-full bg-ink/5 px-2 py-0.5 text-xs">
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
