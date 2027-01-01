"use client";

import { AuditReport } from "@/lib/api";
import { SectionHead, StatGrid } from "@/components/ui";

function pct(value?: number | null) {
  if (value === null || value === undefined) return "—";
  return `${Math.round(value * 1000) / 10}%`;
}

function years(start?: number | null, end?: number | null) {
  if (!start && !end) return "";
  if (start && end) return ` (${start}–${end})`;
  if (start) return ` (${start}–)`;
  return ` (–${end})`;
}

export default function ContributionPanel({ report }: { report: AuditReport }) {
  const contribution = report.contribution;
  const service = report.service;
  if (!contribution && !service) return null;

  const items: [string, string | number][] = contribution
    ? [
        ["Lead contribution", pct(contribution.lead_contribution_share)],
        ["First / sole author", pct(contribution.first_or_sole_share)],
        ["Last author", pct(contribution.last_author_share)],
        ["Middle author", pct(contribution.middle_author_share)],
        ["Corresponding author", pct(contribution.corresponding_share)],
        ["CRediT coverage", pct(contribution.credit_role_coverage)],
        ["ORCID on authorships", pct(contribution.authorship_orcid_share)],
        ["Crossref ORCID match", pct(contribution.crossref_orcid_share)],
        ["Named open reviews", contribution.named_open_review_count],
      ]
    : [];

  const creditRoles = Object.entries(contribution?.credit_roles || {});

  return (
    <section id="contribution" className="card scroll-mt-28 p-6 md:p-8">
      <SectionHead
        title="Contribution and peer-review service"
        description="Authorship roles, CRediT contributor statements, and ORCID-deposited reviews or service records. Missing peer reviews are incomplete coverage, not a negative finding."
      />
      {items.length > 0 && <StatGrid items={items} columns="md:grid-cols-3" />}
      {creditRoles.length > 0 && (
        <p className="mt-4 text-[15px] leading-7 text-ink">
          CRediT roles: {creditRoles.map(([role, count]) => `${role} (${count})`).join(", ")}
        </p>
      )}
      {service && (
        <div className="mt-6 space-y-4">
          <StatGrid
            columns="md:grid-cols-4"
            items={[
              ["ORCID peer reviews", service.peer_review_count],
              ["Service roles", service.service_count],
              ["Employments", service.employment_count],
              ["Fundings", service.funding_count],
            ]}
          />
          <p className="text-[15px] leading-7 text-ink">{service.coverage_note}</p>
          {service.peer_reviews.length > 0 && (
            <div>
              <h3 className="text-sm font-semibold">Deposited peer reviews</h3>
              <ul className="mt-2 space-y-2 text-[15px] leading-6 text-ink">
                {service.peer_reviews.map((review, index) => (
                  <li key={`${review.review_group_id || review.organization}-${index}`}>
                    {review.year ?? "Year unknown"} · {review.organization || "Organization not listed"}
                    {review.role ? ` · ${review.role}` : ""}
                    {review.source ? ` · ${review.source}` : ""}
                  </li>
                ))}
              </ul>
            </div>
          )}
          {service.affiliations.length > 0 && (
            <div>
              <h3 className="text-sm font-semibold">ORCID affiliations and service</h3>
              <ul className="mt-2 space-y-2 text-[15px] leading-6 text-ink">
                {service.affiliations.map((item, index) => (
                  <li key={`${item.kind}-${item.organization}-${index}`}>
                    {item.kind.replaceAll("_", " ")} · {item.organization || "Organization not listed"}
                    {item.role ? ` · ${item.role}` : ""}
                    {years(item.start_year, item.end_year)}
                  </li>
                ))}
              </ul>
            </div>
          )}
          {service.named_open_reviews.length > 0 && (
            <div>
              <h3 className="text-sm font-semibold">Named open peer-review reports</h3>
              <ul className="mt-2 list-disc space-y-1 pl-5 text-[15px] leading-6 text-ink">
                {service.named_open_reviews.map((title) => (
                  <li key={title}>{title}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
