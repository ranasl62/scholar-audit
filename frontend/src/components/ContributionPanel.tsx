"use client";

import { AuditReport } from "@/lib/api";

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

  const items = contribution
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
    <section className="card p-6">
      <h2 className="font-serif text-xl">Contribution and peer-review service</h2>
      <p className="mt-1 text-sm text-ink/60">
        Authorship roles, CRediT contributor statements, and ORCID-deposited reviews or service records.
        Missing peer reviews are incomplete coverage, not a negative finding.
      </p>
      {items.length > 0 && (
        <dl className="mt-4 grid grid-cols-2 gap-3 text-sm md:grid-cols-3">
          {items.map(([label, value]) => (
            <div key={String(label)} className="rounded-xl bg-ink/5 p-3">
              <dt className="text-ink/50">{label}</dt>
              <dd className="mt-1 text-lg font-medium">{value}</dd>
            </div>
          ))}
        </dl>
      )}
      {creditRoles.length > 0 && (
        <p className="mt-3 text-sm text-ink/70">
          CRediT roles: {creditRoles.map(([role, count]) => `${role} (${count})`).join(", ")}
        </p>
      )}
      {service && (
        <div className="mt-6 space-y-4">
          <div className="grid grid-cols-2 gap-3 text-sm md:grid-cols-4">
            {[
              ["ORCID peer reviews", service.peer_review_count],
              ["Service roles", service.service_count],
              ["Employments", service.employment_count],
              ["Fundings", service.funding_count],
            ].map(([label, value]) => (
              <div key={String(label)} className="rounded-xl bg-ink/5 p-3">
                <p className="text-ink/50">{label}</p>
                <p className="mt-1 text-lg font-medium">{value}</p>
              </div>
            ))}
          </div>
          <p className="text-sm text-ink/70">{service.coverage_note}</p>
          {service.peer_reviews.length > 0 && (
            <div>
              <h3 className="text-sm font-medium">Deposited peer reviews</h3>
              <ul className="mt-2 space-y-2 text-sm text-ink/70">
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
              <h3 className="text-sm font-medium">ORCID affiliations and service</h3>
              <ul className="mt-2 space-y-2 text-sm text-ink/70">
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
              <h3 className="text-sm font-medium">Named open peer-review reports</h3>
              <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-ink/70">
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
