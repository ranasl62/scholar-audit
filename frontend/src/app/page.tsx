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
    <main className="mx-auto flex max-w-6xl flex-col px-4 py-10">
      <section className="grid gap-8 lg:grid-cols-[1.15fr_0.85fr] lg:items-end">
        <header>
          <p className="text-xs uppercase tracking-[0.22em] text-brass">Open metadata audit</p>
          <h1 className="mt-3 max-w-2xl font-serif text-4xl leading-tight md:text-5xl">
            Review an academic profile from public scholarly records.
          </h1>
          <p className="mt-4 max-w-2xl text-base leading-7 text-ink/70">
            ScholarAudit evaluates research quality, journal indexing, citation patterns, DOI timestamps, authorship
            contribution, and ORCID service records. Google Scholar is never scraped. Findings are reported as
            Statistical, Temporal & Venue Risk Indicators.
          </p>
          <div className="mt-5 flex flex-wrap gap-2">
            {SOURCES.map((source) => (
              <span key={source} className="rounded-full border border-ink/10 bg-white/80 px-3 py-1 text-xs text-ink/70">
                {source}
              </span>
            ))}
          </div>
        </header>
        <Disclaimer />
      </section>

      <form onSubmit={onSubmit} className="card mt-8 space-y-4 p-6 md:p-8">
        <div>
          <h2 className="font-serif text-2xl">Find an author</h2>
          <p className="mt-1 text-sm text-ink/60">Confirm the OpenAlex match before the audit runs.</p>
        </div>
        <label className="block text-sm font-medium">Name, ORCID, or Google Scholar URL</label>
        <div className="flex flex-col gap-3 md:flex-row">
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Jane Researcher, 0000-0002-1825-0097, or https://scholar.google.com/citations?user=..."
            className="flex-1 rounded-xl border border-ink/15 bg-white px-4 py-3 outline-none ring-pine/30 focus:ring-2"
          />
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-ink px-5 py-3 text-white disabled:opacity-60"
          >
            <Search size={16} />
            {loading ? "Resolving…" : "Find author"}
          </button>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          <label className="block text-sm">
            <span className="mb-1 block font-medium">Name shown on the Scholar profile</span>
            <input
              value={name}
              onChange={(event) => setName(event.target.value)}
              placeholder="Required for Scholar URLs if the page name is not in the link"
              className="w-full rounded-xl border border-ink/15 bg-white px-4 py-3 outline-none ring-pine/30 focus:ring-2"
            />
          </label>
          <label className="block text-sm">
            <span className="mb-1 block font-medium">Google Scholar screenshot</span>
            <span className="flex items-center gap-2 rounded-xl border border-dashed border-ink/20 bg-white px-4 py-3">
              <FileImage size={16} />
              <input
                type="file"
                accept="image/png,image/jpeg,image/webp"
                onChange={(event) => setFile(event.target.files?.[0] || null)}
              />
            </span>
          </label>
        </div>
        {file && <p className="text-xs text-ink/55">Screenshot selected: {file.name}. Text is read locally with OCR.</p>}
        {error && <p className="text-sm text-clay">{error}</p>}
        <p className="text-xs leading-5 text-ink/55">
          By searching, you acknowledge the{" "}
          <Link href="/privacy" className="underline">
            privacy policy
          </Link>{" "}
          and{" "}
          <Link href="/terms" className="underline">
            terms
          </Link>
          . We are not responsible for any claim made from public-data reports.
        </p>
      </form>

      {result && (
        <section className="mt-8 space-y-4">
          {result.message && <p className="text-sm text-ink/70">{result.message}</p>}
          {result.extracted_titles.length > 0 && (
            <p className="text-xs text-ink/55">Titles read from screenshot: {result.extracted_titles.slice(0, 3).join(" · ")}</p>
          )}
          {result.needs_name && (
            <p className="text-sm text-brass">Enter the researcher name from the Scholar page, then search again.</p>
          )}
          <div className="grid gap-3">
            {result.candidates.map((candidate) => (
              <Link
                key={candidate.openalex_id}
                href={`/audit/${candidate.openalex_id}`}
                className="card flex items-center justify-between p-4 text-left transition hover:-translate-y-0.5 hover:border-brass/40"
              >
                <div>
                  <div className="font-medium">{candidate.display_name}</div>
                  <div className="text-sm text-ink/60">
                    {candidate.institution || candidate.hint || "Institution not listed"}
                    {candidate.orcid ? ` · ${candidate.orcid}` : ""}
                  </div>
                </div>
                <div className="text-right text-sm text-ink/60">
                  <div>{candidate.works_count} works</div>
                  <div>{candidate.cited_by_count.toLocaleString()} citations</div>
                </div>
              </Link>
            ))}
          </div>
        </section>
      )}
    </main>
  );
}
