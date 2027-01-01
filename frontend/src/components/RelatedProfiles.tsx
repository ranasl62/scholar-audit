import Link from "next/link";
import { AuditReport } from "@/lib/api";
import { SectionHead } from "@/components/ui";

export default function RelatedProfiles({ report }: { report: AuditReport }) {
  const profiles = report.related_profiles || [];
  if (!profiles.length) return null;

  return (
    <section id="related" className="card scroll-mt-28 p-6 md:p-8">
      <SectionHead
        title="Other OpenAlex profiles with a similar name"
        description="These public OpenAlex records share a similar display name. Open them only to confirm identity. They are not scored as this profile."
      />
      <div className="mt-5 grid gap-3">
        {profiles.map((candidate) => (
          <Link
            key={candidate.openalex_id}
            href={`/audit/${candidate.openalex_id}`}
            className="flex items-center justify-between gap-4 rounded-xl border border-line bg-paper px-4 py-3 transition hover:border-navy/30"
          >
            <div>
              <div className="font-semibold text-ink">{candidate.display_name}</div>
              <div className="mt-1 text-sm leading-6 text-muted">
                {candidate.institution || "Institution not listed"}
                {candidate.orcid ? ` · ${candidate.orcid}` : ""}
                {` · ${candidate.openalex_id}`}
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
  );
}
