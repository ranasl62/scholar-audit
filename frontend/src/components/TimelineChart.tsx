"use client";

import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { AuditReport } from "@/lib/api";

export default function TimelineChart({ report }: { report: AuditReport }) {
  const data = report.timeline || [];
  return (
    <section className="card p-6">
      <h2 className="font-serif text-xl">Publication timeline</h2>
      <p className="mt-1 text-sm text-ink/60">Annual output helps review sudden bursts or gaps in the sampled works.</p>
      <div className="mt-4 h-64">
        {data.length === 0 ? (
          <p className="text-sm text-ink/60">No dated works available.</p>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data}>
              <CartesianGrid strokeDasharray="3 3" stroke="#10203322" />
              <XAxis dataKey="year" />
              <YAxis yAxisId="left" allowDecimals={false} />
              <YAxis yAxisId="right" orientation="right" allowDecimals={false} />
              <Tooltip />
              <Legend />
              <Bar yAxisId="left" dataKey="works" fill="#1f6b4a" name="Works" />
              <Bar yAxisId="right" dataKey="citations" fill="#9a7040" name="Citations" />
            </BarChart>
          </ResponsiveContainer>
        )}
      </div>
    </section>
  );
}
