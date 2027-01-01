"use client";

import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { SectionHead } from "@/components/ui";

const COLORS: Record<string, string> = {
  Q1: "#0E6B48",
  Q2: "#3D8B68",
  Q3: "#8A5818",
  Q4: "#C4A574",
  DOAJ: "#143554",
  Conference: "#2F5D8C",
  Unindexed: "#A33328",
  Repository: "#4A5C6E",
};

export default function QuartileChart({ distribution }: { distribution: Record<string, number> }) {
  const data = Object.entries(distribution)
    .map(([name, value]) => ({ name, value }))
    .filter((item) => item.value > 0);

  return (
    <section className="card p-6 md:p-8">
      <SectionHead
        title="Venue distribution"
        description="SCImago Q1–Q4, DOAJ-verified open access, conference papers, repositories, and unindexed venues. Conference rank is not scored."
      />
      <div className="mt-4 h-64">
        {data.length === 0 ? (
          <p className="text-sm text-muted">No venue data available.</p>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie data={data} dataKey="value" nameKey="name" innerRadius={58} outerRadius={88} paddingAngle={2}>
                {data.map((entry) => (
                  <Cell key={entry.name} fill={COLORS[entry.name] || "#122033"} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        )}
      </div>
      <ul className="mt-2 grid grid-cols-2 gap-2 text-sm sm:grid-cols-4">
        {Object.entries(distribution).map(([name, value]) => (
          <li key={name} className="flex items-center gap-2 font-medium text-ink">
            <span className="h-2.5 w-2.5 rounded-full" style={{ background: COLORS[name] || "#122033" }} />
            {name}: {value}
          </li>
        ))}
      </ul>
    </section>
  );
}
