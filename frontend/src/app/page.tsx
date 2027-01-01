"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import { FileImage, Search } from "lucide-react";
import Disclaimer from "@/components/Disclaimer";
import { SearchResponse, resolveScreenshot, searchAuthors } from "@/lib/api";

const SOURCES = ["OpenAlex", "Semantic Scholar", "Crossref", "ORCID", "DOI.org", "SCImago", "DOAJ"];

export default function HomePage() {
  const [query, setQuery] = useState("");
  const [name, setName] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<SearchResponse | null>(null);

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

      <div className="mx-auto flex max-w-6xl flex-col px-4 py-10">
        <form onSubmit={onSubmit} className="card space-y-5 p-6 md:p-8">
          <div>
            <h2 className="font-serif text-2xl">Find an author</h2>
            <p className="mt-1 text-[15px] leading-7 text-muted">Confirm the OpenAlex match before the audit runs.</p>
          </div>
          <div>
            <label htmlFor="author-query" className="mb-2 block text-sm font-semibold">
              Name, ORCID, or Google Scholar URL
            </label>
            <div className="flex flex-col gap-3 md:flex-row">
              <input
                id="author-query"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Jane Researcher, 0000-0002-1825-0097, or https://scholar.google.com/citations?user=..."
                className="field flex-1"
              />
              <button type="submit" disabled={loading} className="btn">
                <Search size={16} />
                {loading ? "Resolving…" : "Find author"}
              </button>
            </div>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            <label className="block text-sm" htmlFor="scholar-name">
              <span className="mb-2 block font-semibold">Name shown on the Scholar profile</span>
              <input
                id="scholar-name"
                value={name}
                onChange={(event) => setName(event.target.value)}
                placeholder="Required for Scholar URLs if the page name is not in the link"
                className="field"
              />
            </label>
            <label className="block text-sm" htmlFor="scholar-screenshot">
              <span className="mb-2 block font-semibold">Google Scholar screenshot</span>
              <span className="flex items-center gap-3 rounded-xl border border-dashed border-line bg-paper px-4 py-3 text-muted">
                <FileImage size={16} className="shrink-0 text-navy" />
                <input
                  id="scholar-screenshot"
                  type="file"
                  accept="image/png,image/jpeg,image/webp"
                  onChange={(event) => setFile(event.target.files?.[0] || null)}
                  className="w-full text-sm text-ink file:mr-3 file:rounded-lg file:border-0 file:bg-navy file:px-3 file:py-1.5 file:text-sm file:font-medium file:text-white"
                />
              </span>
            </label>
          </div>
          {file && <p className="text-sm text-muted">Screenshot selected: {file.name}. Text is read locally with OCR.</p>}
          {error && <p className="rounded-xl border border-clay/20 bg-clay/5 px-3 py-2 text-sm font-medium text-clay">{error}</p>}
          <p className="text-sm leading-6 text-muted">
            By searching, you acknowledge the{" "}
            <Link href="/privacy" className="font-medium text-navy underline underline-offset-2">
              privacy policy
            </Link>{" "}
            and{" "}
            <Link href="/terms" className="font-medium text-navy underline underline-offset-2">
              terms
            </Link>
            . We are not responsible for any claim made from public-data reports.
          </p>
        </form>

        {result && (
          <section className="mt-8 space-y-4">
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
    </main>
  );
}
