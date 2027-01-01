export default function Disclaimer({ compact = false, tone = "light" }: { compact?: boolean; tone?: "light" | "dark" }) {
  const dark = tone === "dark";
  return (
    <aside
      className={`rounded-2xl border px-4 py-4 text-sm leading-7 ${
        dark ? "border-white/15 bg-white/10 text-white/90" : "border-brass/25 bg-[#F8F1E6] text-ink"
      }`}
    >
      <p className={`font-semibold ${dark ? "text-white" : "text-ink"}`}>Public-data notice</p>
      <p className={compact ? "mt-1" : "mt-1"}>
        ScholarAudit only retrieves and summarizes public metadata. We are not responsible for any claim made from these
        reports. Findings are Statistical, Temporal & Venue Risk Indicators, not accusations of fraud or misconduct.
      </p>
    </aside>
  );
}
