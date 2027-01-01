import Link from "next/link";

export default function SiteFooter() {
  return (
    <footer className="mt-auto border-t border-ink/10 bg-white/50">
      <div className="mx-auto grid max-w-6xl gap-6 px-4 py-8 md:grid-cols-[1.4fr_1fr]">
        <div>
          <p className="font-serif text-lg">ScholarAudit</p>
          <p className="mt-2 max-w-xl text-sm leading-6 text-ink/65">
            This site compiles public scholarly metadata from OpenAlex, Semantic Scholar, Crossref, ORCID, DOI.org,
            SCImago, and DOAJ. It does not scrape Google Scholar. Reports are automated indicators, not findings of
            misconduct, and not a substitute for independent review.
          </p>
        </div>
        <div className="text-sm text-ink/65">
          <p className="font-medium text-ink">No liability for claims</p>
          <p className="mt-2 leading-6">
            We are not responsible for any claim, decision, or interpretation based on these reports. Users must verify
            every indicator against the original public sources.
          </p>
          <p className="mt-3 flex gap-4">
            <Link href="/privacy" className="underline">
              Privacy policy
            </Link>
            <Link href="/terms" className="underline">
              Terms and disclaimer
            </Link>
          </p>
        </div>
      </div>
    </footer>
  );
}
