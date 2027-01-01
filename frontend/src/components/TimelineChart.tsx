"use client";

import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { AuditReport } from "@/lib/api";
import { SectionHead } from "@/components/ui";

export default function TimelineChart({ report }: { report: AuditReport }) {
  const data = report.timeline || [];
  return (
    <section className="card p-6 md:p-8">
      <SectionHead
        title="Publication timeline"
        description="Annual output helps review sudden bursts or gaps in the sampled works."
      />
      <div className="mt-4 h-64">
        {data.length === 0 ? (
          <p className="text-sm text-muted">No dated works available.</p>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data}>
              <CartesianGrid strokeDasharray="3 3" stroke="#D5DEE8" />
              <XAxis dataKey="year" tick={{ fill: "#4A5C6E", fontSize: 12 }} />
              <YAxis yAxisId="left" allowDecimals={false} tick={{ fill: "#4A5C6E", fontSize: 12 }} />
              <YAxis yAxisId="right" orientation="right" allowDecimals={false} tick={{ fill: "#4A5C6E", fontSize: 12 }} />
              <Tooltip />
              <Legend />
              <Bar yAxisId="left" dataKey="works" fill="#143554" name="Works" />
              <Bar yAxisId="right" dataKey="citations" fill="#8A5818" name="Citations" />
            </BarChart>
          </ResponsiveContainer>
        )}
      </div>
    </section>
  );
}
