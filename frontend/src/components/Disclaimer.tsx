export default function Disclaimer({ compact = false }: { compact?: boolean }) {
  return (
    <aside className="rounded-2xl border border-brass/25 bg-brass/10 px-4 py-3 text-sm leading-6 text-ink/75">
      <p className="font-medium text-ink">Public-data notice</p>
      <p className={compact ? "mt-1" : "mt-1"}>
        ScholarAudit only retrieves and summarizes public metadata. We are not responsible for any claim made from these
        reports. Findings are Statistical, Temporal & Venue Risk Indicators, not accusations of fraud or misconduct.
      </p>
    </aside>
  );
}
