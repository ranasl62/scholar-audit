"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import ContributionPanel from "@/components/ContributionPanel";
import Disclaimer from "@/components/Disclaimer";
import EvaluationPanel from "@/components/EvaluationPanel";
import GradeCard from "@/components/GradeCard";
import MetricsPanel from "@/components/MetricsPanel";
import NetworkPanel from "@/components/NetworkPanel";
import ProfilePanel from "@/components/ProfilePanel";
import QuartileChart from "@/components/QuartileChart";
import RiskFlagList from "@/components/RiskFlagList";
import TimelineChart from "@/components/TimelineChart";
import WorksTable from "@/components/WorksTable";
import { AuditReport, fetchAudit } from "@/lib/api";

export default function AuditPage() {
  const params = useParams<{ id: string }>();
  const [report, setReport] = useState<AuditReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  async function load(force = false) {
    setError(null);
    if (force) setRefreshing(true);
    else setReport(null);
    try {
      const payload = await fetchAudit(params.id, force);
      setReport(payload);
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

  return (
    <main className="mx-auto max-w-6xl space-y-6 px-4 py-8">
      <Disclaimer compact />
      <div className="flex items-center justify-between">
        <Link href="/" className="text-sm text-pine underline">
          New search
        </Link>
        <div className="flex items-center gap-3">
          {report?.cached && <span className="text-xs uppercase tracking-wide text-ink/50">Cached report</span>}
          {report && (
            <button
              type="button"
              onClick={() => void load(true)}
              disabled={refreshing}
              className="rounded-lg border border-ink/15 px-3 py-1.5 text-sm disabled:opacity-60"
            >
              {refreshing ? "Refreshing…" : "Run fresh audit"}
            </button>
          )}
        </div>
      </div>

      {!report && !error && (
        <div className="card p-8">
          <h1 className="font-serif text-2xl">Building audit report</h1>
          <p className="mt-2 text-sm text-ink/65">
            Fetching OpenAlex works, Crossref DOI timestamps, Semantic Scholar influential citations, and venue indexes.
            This can take up to a minute on a first run.
          </p>
        </div>
      )}

      {error && (
        <div className="card p-8 text-clay">
          <h1 className="font-serif text-2xl">Audit unavailable</h1>
          <p className="mt-2 text-sm">{error}</p>
        </div>
      )}

      {report && (
        <>
          <GradeCard report={report} />
          <EvaluationPanel report={report} />
          <ProfilePanel report={report} />
          <ContributionPanel report={report} />
          <NetworkPanel report={report} />
          <MetricsPanel report={report} />
          <div className="grid gap-6 lg:grid-cols-2">
            <QuartileChart distribution={report.quartile_distribution} />
            <TimelineChart report={report} />
          </div>
          <RiskFlagList flags={report.flags} />
          <WorksTable works={report.works} />
          <section className="card p-6 text-sm text-ink/65">
            <h2 className="font-serif text-lg text-ink">Sources and notes</h2>
            <p className="mt-2">Sources: {report.sources.join(", ")}</p>
            <p className="mt-2">
              This report uses public metadata only. ScholarAudit is not responsible for any claim made from these
              indicators.
            </p>
            <ul className="mt-2 list-disc space-y-1 pl-5">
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
