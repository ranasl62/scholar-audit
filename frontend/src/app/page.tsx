"use client";

import { FormEvent, Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import AuthorSearchForm from "@/components/AuthorSearchForm";
import Disclaimer from "@/components/Disclaimer";
import { SearchResponse, resolveScreenshot, searchAuthors } from "@/lib/api";
import { RecentAudit, readRecentAudits, rememberAudit } from "@/lib/recent";

const SOURCES = ["OpenAlex", "Semantic Scholar", "Crossref", "DataCite", "ORCID", "DOI.org", "SCImago", "DOAJ"];

function HomePage() {
  const searchParams = useSearchParams();
  const initialQuery = searchParams.get("q") || "";
  const [query, setQuery] = useState(initialQuery);
  const [name, setName] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<SearchResponse | null>(null);
  const [recent, setRecent] = useState<RecentAudit[]>([]);

  useEffect(() => {
    setRecent(readRecentAudits());
  }, []);

  async function runSearch(nextQuery = query, nextName = name) {
    setLoading(true);
    setError(null);
    try {
      const payload = file
        ? await resolveScreenshot(file, nextName || undefined)
        : await searchAuthors(nextQuery, nextName || undefined);
      setResult(payload);
      if (payload.needs_name && payload.extracted_name) setName(payload.extracted_name);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Search failed");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (!initialQuery.trim()) return;
    setQuery(initialQuery);
    void runSearch(initialQuery, name);
    // Header search should resolve the query from the URL once it changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialQuery]);

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (!file && !query.trim()) {
      setError("Enter a name, ORCID, or Google Scholar URL, or upload a Scholar screenshot.");
      return;
    }
    void runSearch();
  }

  return (
    <main>
      <div className="mx-auto flex max-w-6xl flex-col px-4 py-6 md:py-8">
        <AuthorSearchForm
          query={query}
          name={name}
          file={file}
          loading={loading}
          error={error}
          onQueryChange={setQuery}
          onNameChange={setName}
          onFileChange={setFile}
          onSubmit={onSubmit}
        />

        {!result && recent.length > 0 && (
          <section className="mt-6 space-y-3">
            <p className="text-xs font-semibold uppercase tracking-[0.16em] text-muted">Recent audits</p>
            <div className="flex flex-wrap gap-2">
              {recent.map((item) => (
                <Link
                  key={item.openalex_id}
                  href={`/audit/${item.openalex_id}`}
                  className="rounded-full border border-line bg-white px-3 py-1.5 text-sm text-ink hover:border-navy/30"
                >
                  {item.display_name}
                </Link>
              ))}
            </div>
          </section>
        )}

        {result && (
          <section className="mt-6 space-y-4">
            {result.message && <p className="text-[15px] leading-7 text-muted">{result.message}</p>}
            {result.extracted_titles.length > 0 && (
              <p className="text-sm text-muted">Titles read from screenshot: {result.extracted_titles.slice(0, 3).join(" · ")}</p>
            )}
            {result.needs_name && (
              <p className="rounded-xl border border-brass/25 bg-[#F8F1E6] px-3 py-2 text-sm font-medium text-brass">
                Enter the researcher name from the Scholar page, then search again.
              </p>
            )}
            <div className="grid gap-3">
              {result.candidates.map((candidate) => (
                <Link
                  key={candidate.openalex_id}
                  href={`/audit/${candidate.openalex_id}`}
                  onClick={() =>
                    rememberAudit({
                      openalex_id: candidate.openalex_id,
                      display_name: candidate.display_name,
                      institution: candidate.institution,
                    })
                  }
                  className="card flex items-center justify-between gap-4 p-5 transition hover:-translate-y-0.5 hover:border-navy/30"
                >
                  <div>
                    <div className="text-lg font-semibold text-ink">{candidate.display_name}</div>
                    <div className="mt-1 text-sm leading-6 text-muted">
                      {candidate.institution || candidate.hint || "Institution not listed"}
                      {candidate.orcid ? ` · ${candidate.orcid}` : ""}
                    </div>
                  </div>
                  <div className="text-right text-sm text-muted">
                    <div className="font-semibold text-ink">{candidate.works_count} works</div>
                    <div>{candidate.cited_by_count.toLocaleString()} citations</div>
                  </div>
                </Link>
              ))}
            </div>
          </section>
        )}
      </div>

      <section className="bg-navy text-white">
        <div className="mx-auto grid max-w-6xl gap-8 px-4 py-12 lg:grid-cols-[1.2fr_0.8fr] lg:items-end">
          <header>
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[#E4C48A]">Open metadata audit</p>
            <h1 className="mt-4 max-w-2xl font-serif text-4xl leading-tight md:text-5xl">
              Review an academic profile from public scholarly records.
            </h1>
            <p className="mt-4 max-w-2xl text-[17px] leading-8 text-white/85">
              ScholarAudit evaluates research quality, journal and conference venues, citation patterns, DOI timestamps,
              authorship contribution, and ORCID service records. Google Scholar is never scraped. Findings are reported
              as Statistical, Temporal & Venue Risk Indicators.
            </p>
            <div className="mt-6 flex flex-wrap gap-2">
              {SOURCES.map((source) => (
                <span key={source} className="rounded-full border border-white/15 bg-white/10 px-3 py-1 text-xs font-medium text-white">
                  {source}
                </span>
              ))}
            </div>
          </header>
          <Disclaimer tone="dark" />
        </div>
      </section>
    </main>
  );
}

export default function Page() {
  return (
    <Suspense fallback={<main className="mx-auto max-w-6xl px-4 py-8 text-sm text-muted">Loading search…</main>}>
      <HomePage />
    </Suspense>
  );
}
