import type { Metadata } from "next";
import Disclaimer from "@/components/Disclaimer";

export const metadata: Metadata = {
  title: "Privacy policy · ScholarAudit",
  description: "How ScholarAudit handles search queries, screenshots, and public metadata.",
};

export default function PrivacyPage() {
  return (
    <main className="mx-auto max-w-3xl space-y-6 px-4 py-12">
      <p className="text-xs font-semibold uppercase tracking-[0.2em] text-brass">Privacy</p>
      <h1 className="font-serif text-4xl tracking-tight">Privacy policy</h1>
      <p className="text-muted">Last updated: 1 January 2027</p>
      <Disclaimer />
      <section className="card space-y-3 p-6 text-[15px] leading-7 text-ink">
        <h2 className="font-serif text-xl text-ink">What this service does</h2>
        <p>
          ScholarAudit is a public-metadata review tool. It looks up researcher names, ORCID iDs, OpenAlex author IDs, and
          optional Google Scholar screenshots so it can assemble an automated profile report from public sources.
        </p>
      </section>
      <section className="card space-y-3 p-6 text-[15px] leading-7 text-ink">
        <h2 className="font-serif text-xl text-ink">Information you submit</h2>
        <ul className="list-disc space-y-2 pl-5">
          <li>A researcher name, ORCID, OpenAlex ID, or Google Scholar URL.</li>
          <li>An optional name to help disambiguate a Scholar URL or screenshot.</li>
          <li>An optional screenshot. The image is used only to read visible text such as a name, ORCID, or titles.</li>
        </ul>
        <p>
          Google Scholar pages are never fetched or scraped. A Scholar URL is used only to extract identifiers already
          present in the link.
        </p>
      </section>
      <section className="card space-y-3 p-6 text-[15px] leading-7 text-ink">
        <h2 className="font-serif text-xl text-ink">Public sources queried</h2>
        <p>
          The service requests public records from OpenAlex, Semantic Scholar, Crossref, DataCite, ORCID, DOI.org, and
          locally loaded SCImago and DOAJ journal tables. Those providers receive the identifiers needed to answer the
          query.
        </p>
      </section>
      <section className="card space-y-3 p-6 text-[15px] leading-7 text-ink">
        <h2 className="font-serif text-xl text-ink">Storage and hosting</h2>
        <ul className="list-disc space-y-2 pl-5">
          <li>Audit reports may be cached for up to 30 days to avoid repeating the same public lookups.</li>
          <li>If a database is not configured, cache and journal matching stay on the application host.</li>
          <li>The site is prepared for hosting on Render. The host may keep standard server logs such as IP address and request time.</li>
          <li>We do not sell personal information and we do not create advertising profiles.</li>
        </ul>
      </section>
      <section className="card space-y-3 p-6 text-[15px] leading-7 text-ink">
        <h2 className="font-serif text-xl text-ink">Your choices</h2>
        <p>
          You can use the service without uploading a screenshot. Do not submit confidential documents. Public scholarly
          records remain available from the original sources even if a cached report expires.
        </p>
      </section>
    </main>
  );
}
