"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { Search } from "lucide-react";

export default function HeaderSearch({ compact = false }: { compact?: boolean }) {
  const router = useRouter();
  const [query, setQuery] = useState("");

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    const next = query.trim();
    if (!next) return;
    router.push(`/?q=${encodeURIComponent(next)}`);
  }

  return (
    <form onSubmit={onSubmit} className="flex w-full items-center gap-2">
      <label className="sr-only" htmlFor={compact ? "header-search-mobile" : "header-search"}>
        Find an author
      </label>
      <input
        id={compact ? "header-search-mobile" : "header-search"}
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        placeholder="Name, ORCID, or Scholar URL"
        className="field py-2 text-sm"
      />
      <button type="submit" className="btn shrink-0 px-3 py-2">
        <Search size={16} />
        <span className={compact ? "sr-only" : ""}>Find</span>
      </button>
    </form>
  );
}
