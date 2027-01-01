import type { ReactNode } from "react";

export function SectionHead({ title, description }: { title: string; description?: string }) {
  return (
    <div>
      <h2 className="font-serif text-2xl tracking-tight text-ink">{title}</h2>
      {description ? <p className="mt-2 max-w-3xl text-[15px] leading-7 text-muted">{description}</p> : null}
    </div>
  );
}

export function StatTile({ label, value }: { label: ReactNode; value: ReactNode }) {
  return (
    <div className="stat">
      <dt className="stat-label">{label}</dt>
      <dd className="stat-value">{value}</dd>
    </div>
  );
}

export function StatGrid({
  items,
  columns = "md:grid-cols-4",
}: {
  items: [string, ReactNode][];
  columns?: string;
}) {
  return (
    <dl className={`mt-5 grid grid-cols-2 gap-3 text-sm ${columns}`}>
      {items.map(([label, value]) => (
        <StatTile key={label} label={label} value={value} />
      ))}
    </dl>
  );
}
