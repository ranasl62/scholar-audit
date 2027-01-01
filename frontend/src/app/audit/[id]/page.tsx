"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import ContributionPanel from "@/components/ContributionPanel";
import Disclaimer from "@/components/Disclaimer";
import EvaluationPanel from "@/components/EvaluationPanel";
import GradeCard from "@/components/GradeCard";
import HeldOutWorks from "@/components/HeldOutWorks";
import MetricsPanel from "@/components/MetricsPanel";
import NetworkPanel from "@/components/NetworkPanel";
import ProfileLinks from "@/components/ProfileLinks";
import ProfilePanel from "@/components/ProfilePanel";
import RelatedProfiles from "@/components/RelatedProfiles";
import QuartileChart from "@/components/QuartileChart";
import RiskFlagList from "@/components/RiskFlagList";
import TimelineChart from "@/components/TimelineChart";
import WorksTable from "@/components/WorksTable";
import { AuditReport, fetchAudit } from "@/lib/api";
import { rememberAudit } from "@/lib/recent";

const SECTIONS = [
  { id: "summary", label: "Summary" },
  { id: "links", label: "Links" },
  { id: "related", label: "Same name" },
  { id: "evaluation", label: "Evaluation" },
  { id: "profile", label: "Profile" },
  { id: "contribution", label: "Contribution" },
  { id: "network", label: "Network" },
  { id: "metrics", label: "Metrics" },
  { id: "charts", label: "Charts" },
  { id: "indicators", label: "Indicators" },
  { id: "publications", label: "Publications" },
  { id: "held-out", label: "Held out" },
];

export default function AuditPage() {
  const params = useParams<{ id: string }>();
  const [report, setReport] = useState<AuditReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [copied, setCopied] = useState(false);

  async function load(force = false) {
    setError(null);
    if (force) setRefreshing(true);
    else setReport(null);
    try {
      const payload = await fetchAudit(params.id, force);
      setReport(payload);
      rememberAudit({
        openalex_id: payload.openalex_id,
        display_name: payload.full_name,
        institution: payload.affiliation,
      });
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Audit failed");
    } finally {
      setRefreshing(false);
    }
  }

  useEffect(() => {
    void load(false);
    // The audit id is the only input that should retrigger the initial load.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params.id]);

  function downloadBlob(filename: string, blob: Blob) {
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = filename;
    anchor.click();
    URL.revokeObjectURL(url);
  }

  function downloadReport() {
    if (!report) return;
    downloadBlob(`scholaraudit-${report.openalex_id}.json`, new Blob([JSON.stringify(report, null, 2)], { type: "application/json" }));
  }

  function downloadCsv() {
    if (!report) return;
    const header = ["title", "year", "venue", "tier", "doi", "citations", "kind", "badges"];
    const rows = report.works.map((work) =>
      [
        work.title,
        work.publication_year ?? "",
        work.venue_name ?? "",
        work.venue_tier,
        work.doi ?? "",
        work.cited_by_count,
        work.publication_kind ?? "",
        work.badges.join("; "),
      ]
        .map((value) => `"${String(value).replaceAll('"', '""')}"`)
        .join(","),
    );
    downloadBlob(`scholaraudit-${report.openalex_id}.csv`, new Blob([[header.join(","), ...rows].join("\n")], { type: "text/csv" }));
  }

  async function copyLink() {
    const url = window.location.href;
    try {
      await Promise.race([
        navigator.clipboard.writeText(url),
        new Promise((_, reject) => window.setTimeout(() => reject(new Error("clipboard-timeout")), 500)),
      ]);
    } catch {
      const field = document.createElement("textarea");
      field.value = url;
      document.body.appendChild(field);
      field.select();
      document.execCommand("copy");
      field.remove();
    }
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1600);
  }

  return (
    <main className="mx-auto max-w-6xl space-y-6 px-4 py-8">
      <Disclaimer compact />
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link href="/" className="text-sm font-semibold text-navy underline underline-offset-2">
          New search
        </Link>
        <div className="no-print flex flex-wrap items-center gap-3">
          {report?.cached && <span className="text-xs font-semibold uppercase tracking-wide text-muted">Cached report</span>}
          {report && (
            <>
              <button type="button" onClick={downloadReport} className="btn-secondary">
                Download JSON
              </button>
              <button type="button" onClick={downloadCsv} className="btn-secondary">
                Download CSV
              </button>
              <button type="button" onClick={() => void copyLink()} className="btn-secondary">
                {copied ? "Copied" : "Copy link"}
              </button>
              <button type="button" onClick={() => window.print()} className="btn-secondary">
                Print report
              </button>
              <button type="button" onClick={() => void load(true)} disabled={refreshing} className="btn-secondary">
                {refreshing ? "Refreshing…" : "Run fresh audit"}
              </button>
            </>
          )}
        </div>
      </div>

      {!report && !error && (
        <div className="card p-8">
          <h1 className="font-serif text-2xl">Building audit report</h1>
          <p className="mt-2 text-[15px] leading-7 text-muted">
            Fetching OpenAlex works, Crossref DOI timestamps, Semantic Scholar influential citations, and venue indexes.
            This can take up to a minute on a first run.
          </p>
        </div>
      )}

      {error && (
        <div className="card p-8">
          <h1 className="font-serif text-2xl text-clay">Audit unavailable</h1>
          <p className="mt-2 text-sm text-clay">{error}</p>
          <button type="button" onClick={() => void load(true)} className="btn mt-4">
            Retry audit
          </button>
        </div>
      )}

      {report && (
        <>
          <nav className="sticky top-[7.75rem] z-20 -mx-1 overflow-x-auto rounded-xl border border-line bg-white/95 px-2 py-2 shadow-card backdrop-blur md:top-[4.75rem]">
            <ul className="flex min-w-max gap-1">
              {SECTIONS.filter((section) => {
                if (section.id === "held-out") return (report.held_out_works || []).length > 0;
                if (section.id === "related") return (report.related_profiles || []).length > 0;
                return true;
              }).map((section) => (
                <li key={section.id}>
                  <a
                    href={`#${section.id}`}
                    className="block rounded-lg px-3 py-1.5 text-sm font-medium text-muted hover:bg-paper hover:text-ink"
                  >
                    {section.label}
                  </a>
                </li>
              ))}
            </ul>
          </nav>
          <GradeCard report={report} />
          <ProfileLinks report={report} />
          <RelatedProfiles report={report} />
          <EvaluationPanel report={report} />
          <ProfilePanel report={report} />
          <ContributionPanel report={report} />
          <NetworkPanel report={report} />
          <MetricsPanel report={report} />
          <div id="charts" className="grid scroll-mt-28 gap-6 lg:grid-cols-2">
            <QuartileChart distribution={report.quartile_distribution} />
            <TimelineChart report={report} />
          </div>
          <RiskFlagList flags={report.flags} />
          <WorksTable works={report.works} />
          <HeldOutWorks report={report} />
          <section className="card p-6 text-[15px] leading-7 text-ink md:p-8">
            <h2 className="font-serif text-xl text-ink">Sources and notes</h2>
            <p className="mt-2 text-muted">Sources: {report.sources.join(", ")}</p>
            <p className="mt-2">
              This report uses public metadata only. ScholarAudit is not responsible for any claim made from these
              indicators.
            </p>
            <ul className="mt-3 list-disc space-y-1 pl-5">
              {report.notes.map((note) => (
                <li key={note}>{note}</li>
              ))}
            </ul>
          </section>
        </>
      )}
    </main>
  );
}
