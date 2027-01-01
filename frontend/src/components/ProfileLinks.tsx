import { AuditReport } from "@/lib/api";
import { SectionHead } from "@/components/ui";

export default function ProfileLinks({ report }: { report: AuditReport }) {
  const links = report.profile_links || [];
  if (!links.length) return null;

  return (
    <section id="links" className="card scroll-mt-28 p-6 md:p-8">
      <SectionHead
        title="Public profile links"
        description="These links open the public records used to identify this profile. ScholarAudit does not fetch Google Scholar."
      />
      <ul className="mt-5 grid gap-3 sm:grid-cols-2">
        {links.map((link) => (
          <li key={`${link.source}-${link.url}`}>
            <a
              href={link.url}
              target="_blank"
              rel="noreferrer"
              className="block rounded-xl border border-line bg-paper px-4 py-3 transition hover:border-navy/30"
            >
              <div className="text-sm font-semibold text-navy">{link.label}</div>
              <div className="mt-1 break-all text-sm text-muted">{link.url}</div>
            </a>
          </li>
        ))}
      </ul>
    </section>
  );
}
