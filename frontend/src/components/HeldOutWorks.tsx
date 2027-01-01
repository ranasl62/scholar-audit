import { AuditReport } from "@/lib/api";
import { SectionHead } from "@/components/ui";

export default function HeldOutWorks({ report }: { report: AuditReport }) {
  const works = report.held_out_works || [];
  if (!works.length) return null;

  return (
    <section id="held-out" className="card scroll-mt-28 overflow-hidden">
      <div className="border-b border-line p-6 md:p-8">
        <SectionHead
          title="Works held out of this profile"
          description={
            report.identity?.summary ||
            "These OpenAlex works were not scored because the published author name or ORCID does not confirm the searched profile."
          }
        />
      </div>
      <div className="overflow-x-auto">
        <table className="min-w-full text-left text-sm">
          <thead className="bg-paper text-xs font-semibold uppercase tracking-[0.08em] text-muted">
            <tr>
              <th className="px-4 py-3">Year</th>
              <th className="px-4 py-3">Title</th>
              <th className="px-4 py-3">Published name</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Cites</th>
            </tr>
          </thead>
          <tbody>
            {works.map((work) => (
              <tr key={`${work.doi || ""}:${work.work_id}:${work.title}`} className="border-t border-line align-top">
                <td className="whitespace-nowrap px-4 py-4 tabular-nums">{work.publication_year ?? "—"}</td>
                <td className="px-4 py-4">
                  <div className="font-semibold text-ink">{work.title}</div>
                  <div className="mt-1 text-sm leading-6 text-muted">{work.reason}</div>
                  {work.doi && (
                    <a
                      className="mt-1 inline-block text-sm font-medium text-navy underline underline-offset-2"
                      href={`https://doi.org/${work.doi}`}
                      target="_blank"
                      rel="noreferrer"
                    >
                      {work.doi}
                    </a>
                  )}
                </td>
                <td className="px-4 py-4 text-ink">{work.crossref_name || work.published_name || "—"}</td>
                <td className="px-4 py-4 capitalize text-ink">{work.status}</td>
                <td className="px-4 py-4 tabular-nums">{work.cited_by_count}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
