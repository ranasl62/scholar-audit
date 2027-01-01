"use client";

import { FormEvent } from "react";
import Link from "next/link";
import { FileImage, Search } from "lucide-react";

type AuthorSearchFormProps = {
  query: string;
  name: string;
  file: File | null;
  loading: boolean;
  error: string | null;
  onQueryChange: (value: string) => void;
  onNameChange: (value: string) => void;
  onFileChange: (file: File | null) => void;
  onSubmit: (event: FormEvent) => void;
};

export default function AuthorSearchForm({
  query,
  name,
  file,
  loading,
  error,
  onQueryChange,
  onNameChange,
  onFileChange,
  onSubmit,
}: AuthorSearchFormProps) {
  return (
    <form onSubmit={onSubmit} className="card space-y-5 p-5 md:p-8">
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
            onChange={(event) => onQueryChange(event.target.value)}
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
            onChange={(event) => onNameChange(event.target.value)}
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
              onChange={(event) => onFileChange(event.target.files?.[0] || null)}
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
  );
}
