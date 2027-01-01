"use client";

import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";

const COLORS: Record<string, string> = {
  Q1: "#1f6b4a",
  Q2: "#3d8b68",
  Q3: "#9a7040",
  Q4: "#c4a574",
  DOAJ: "#2b5d8a",
  Unindexed: "#9b3d2f",
  Repository: "#6b7280",
};

export default function QuartileChart({ distribution }: { distribution: Record<string, number> }) {
  const data = Object.entries(distribution)
    .map(([name, value]) => ({ name, value }))
    .filter((item) => item.value > 0);

  return (
    <section className="card p-6">
      <h2 className="font-serif text-xl">Journal quartile distribution</h2>
      <p className="mt-1 text-sm text-ink/60">SCImago Q1–Q4, DOAJ-verified open access, repositories, and unindexed venues.</p>
      <div className="mt-4 h-64">
        {data.length === 0 ? (
          <p className="text-sm text-ink/60">No venue data available.</p>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie data={data} dataKey="value" nameKey="name" innerRadius={58} outerRadius={88} paddingAngle={2}>
                {data.map((entry) => (
                  <Cell key={entry.name} fill={COLORS[entry.name] || "#102033"} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        )}
      </div>
      <ul className="mt-2 grid grid-cols-2 gap-2 text-sm sm:grid-cols-4">
        {Object.entries(distribution).map(([name, value]) => (
          <li key={name} className="flex items-center gap-2">
            <span className="h-2.5 w-2.5 rounded-full" style={{ background: COLORS[name] || "#102033" }} />
            {name}: {value}
          </li>
        ))}
      </ul>
    </section>
  );
}
