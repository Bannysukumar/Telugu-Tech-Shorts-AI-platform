import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../services/api";
import { Card, PageHeader } from "../components/ui";
import { useState } from "react";

export function AnalyticsPage() {
  const [days, setDays] = useState(30);
  const overview = useQuery({ queryKey: ["analytics", days], queryFn: async () => (await api.get("/analytics/overview")).data });
  const daily = useQuery({ queryKey: ["analytics-daily", days], queryFn: async () => (await api.get("/analytics/daily", { params: { days } })).data });

  return (
    <div>
      <PageHeader title="Analytics" subtitle="Charts are computed from stored generation and publishing records. YouTube views are never invented." />
      <div className="mb-4">
        <select className="rounded-xl border border-white/10 bg-navy-900 px-3 py-2" value={days} onChange={(e) => setDays(Number(e.target.value))}>
          <option value={7}>Last 7 days</option>
          <option value={14}>Last 14 days</option>
          <option value={30}>Last 30 days</option>
        </select>
      </div>
      <div className="grid gap-4 xl:grid-cols-2">
        <Card>
          <h2 className="mb-3 font-medium">Generated vs published</h2>
          <div className="h-64">
            <ResponsiveContainer>
              <LineChart data={daily.data?.generated_per_day || []}>
                <CartesianGrid stroke="#243056" />
                <XAxis dataKey="date" stroke="#94a3b8" />
                <YAxis stroke="#94a3b8" allowDecimals={false} />
                <Tooltip />
                <Line dataKey="count" stroke="#7c5cff" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>
        <Card>
          <h2 className="mb-3 font-medium">Failed videos per day</h2>
          <div className="h-64">
            <ResponsiveContainer>
              <BarChart data={daily.data?.failed_per_day || []}>
                <CartesianGrid stroke="#243056" />
                <XAxis dataKey="date" stroke="#94a3b8" />
                <YAxis stroke="#94a3b8" allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="count" fill="#fb7185" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>
      <div className="mt-4 grid gap-4 md:grid-cols-3">
        <Card><p className="text-sm text-slate-400">Generation success</p><p className="text-2xl font-semibold">{overview.data?.generation_success_rate ?? 0}%</p></Card>
        <Card><p className="text-sm text-slate-400">Publishing success</p><p className="text-2xl font-semibold">{overview.data?.publishing_success_rate ?? 0}%</p></Card>
        <Card><p className="text-sm text-slate-400">Average generation seconds</p><p className="text-2xl font-semibold">{overview.data?.average_generation_seconds ?? 0}</p></Card>
      </div>
      <Card className="mt-4">
        <h2 className="mb-3 font-medium">Monthly statistics</h2>
        {(overview.data?.monthly || []).map((row: { month: string; generated: number; published: number; failed: number }) => (
          <p key={row.month} className="text-sm text-slate-300">{row.month}: generated {row.generated}, published {row.published}, failed {row.failed}</p>
        ))}
        <p className="mt-3 text-xs text-slate-500">{overview.data?.youtube_views_note}</p>
      </Card>
    </div>
  );
}
