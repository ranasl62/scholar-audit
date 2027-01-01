import Link from "next/link";

export default function SiteFooter() {
  return (
    <footer className="mt-auto border-t border-navy/20 bg-navy text-white">
      <div className="mx-auto grid max-w-6xl gap-8 px-4 py-10 md:grid-cols-[1.4fr_1fr]">
        <div>
          <p className="font-serif text-xl">ScholarAudit</p>
          <p className="mt-3 max-w-xl text-sm leading-7 text-white/80">
            This site compiles public scholarly metadata from OpenAlex, Semantic Scholar, Crossref, DataCite, ORCID,
            DOI.org, SCImago, and DOAJ. It does not scrape Google Scholar. Reports are automated indicators, not findings of
            misconduct, and not a substitute for independent review.
          </p>
        </div>
        <div className="text-sm text-white/80">
          <p className="font-semibold text-white">No liability for claims</p>
          <p className="mt-2 leading-7">
            We are not responsible for any claim, decision, or interpretation based on these reports. Users must verify
            every indicator against the original public sources.
          </p>
          <p className="mt-4 flex gap-4 font-medium text-white">
            <Link href="/privacy" className="underline decoration-white/40 underline-offset-4 hover:decoration-white">
              Privacy policy
            </Link>
            <Link href="/terms" className="underline decoration-white/40 underline-offset-4 hover:decoration-white">
              Terms and disclaimer
            </Link>
          </p>
        </div>
      </div>
    </footer>
  );
}
