import type { Metadata } from "next";
import Disclaimer from "@/components/Disclaimer";

export const metadata: Metadata = {
  title: "Terms and disclaimer · ScholarAudit",
  description: "ScholarAudit terms, public-data limits, and no-liability notice.",
};

export default function TermsPage() {
  return (
    <main className="mx-auto max-w-3xl space-y-6 px-4 py-12">
      <p className="text-xs font-semibold uppercase tracking-[0.2em] text-brass">Terms</p>
      <h1 className="font-serif text-4xl tracking-tight">Terms and disclaimer</h1>
      <p className="text-muted">Last updated: 1 January 2027</p>
      <Disclaimer />
      <section className="card space-y-3 p-6 text-[15px] leading-7 text-ink">
        <h2 className="font-serif text-xl text-ink">Public data only</h2>
        <p>
          ScholarAudit retrieves and summarizes publicly available scholarly metadata. It does not investigate people,
          access private records, or scrape Google Scholar. Reports can be incomplete, delayed, duplicated, or attached
          to the wrong author profile.
        </p>
      </section>
      <section className="card space-y-3 p-6 text-[15px] leading-7 text-ink">
        <h2 className="font-serif text-xl text-ink">Not a finding of misconduct</h2>
        <p>
          Grades, scores, and flags are Statistical, Temporal & Venue Risk Indicators. They are not evidence of fraud,
          fabrication, plagiarism, or any other misconduct. A delayed DOI deposit, unmatched journal, or citation gap can
          have ordinary technical causes.
        </p>
      </section>
      <section className="card space-y-3 p-6 text-[15px] leading-7 text-ink">
        <h2 className="font-serif text-xl text-ink">No responsibility for claims</h2>
        <p>
          We are not responsible for any claim, accusation, hiring decision, funding decision, visa or immigration
          decision, publication decision, or other action taken from these reports. Anyone using the site must verify
          names, papers, venues, dates, and citations against the original public sources before relying on a result.
        </p>
      </section>
      <section className="card space-y-3 p-6 text-[15px] leading-7 text-ink">
        <h2 className="font-serif text-xl text-ink">No warranty</h2>
        <p>
          The service is provided as-is, without warranty of accuracy, completeness, or fitness for a particular purpose.
          Third-party APIs may rate-limit, omit records, or change without notice. Continued use means you accept these
          limits.
        </p>
      </section>
    </main>
  );
}
