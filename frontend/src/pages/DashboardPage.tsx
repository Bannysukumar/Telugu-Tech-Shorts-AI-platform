import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api, errorMessage, mediaUrl } from "../services/api";
import { Badge, Card, EmptyState, ErrorState, PageHeader, Skeleton, statusTone } from "../components/ui";
import { countdown, formatIst } from "../utils/time";
import { stageInfo } from "../utils/stages";
import type { Video } from "../types";

export function DashboardPage() {
  const stats = useQuery({ queryKey: ["dashboard-stats"], queryFn: async () => (await api.get("/dashboard/stats")).data });
  const charts = useQuery({ queryKey: ["dashboard-charts"], queryFn: async () => (await api.get("/dashboard/charts")).data });
  const recent = useQuery({ queryKey: ["dashboard-recent"], queryFn: async () => (await api.get("/dashboard/recent-videos")).data.items as Video[] });
  const upcoming = useQuery({ queryKey: ["dashboard-upcoming"], queryFn: async () => (await api.get("/dashboard/upcoming")).data.items as Video[] });
  const worker = useQuery({ queryKey: ["worker-status"], queryFn: async () => (await api.get("/dashboard/worker-status")).data, refetchInterval: 5000 });

  if (stats.isError) return <ErrorState message={errorMessage(stats.error)} />;

  const cards = stats.data
    ? [
        { label: "Total generated", value: stats.data.total_generated, to: "/videos" },
        { label: "Total published", value: stats.data.total_published, to: "/published" },
        { label: "Scheduled for YouTube", value: stats.data.scheduled, to: "/scheduled" },
        {
          label: "Generating now",
          value: stats.data.processing,
          to: "/processing",
          hint: stats.data.processing ? "Open for live % and stage" : "Idle",
        },
        { label: "Failed (need check)", value: stats.data.failed, to: "/failed" },
        { label: "Generated today", value: stats.data.generated_today },
        { label: "Published today", value: stats.data.published_today },
        { label: "Topics in library", value: stats.data.total_topics, to: "/topics" },
        { label: "Active categories", value: stats.data.active_categories, to: "/categories" },
      ]
    : [];

  return (
    <div>
      <PageHeader title="Home" subtitle="Channel health at a glance. Click any card to open that area." />
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {stats.isLoading
          ? Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="h-24" />)
          : cards.map((card) => {
              const body = (
                <Card className={card.to ? "transition hover:border-sky-500/40" : undefined}>
                  <p className="text-sm text-slate-400">{card.label}</p>
                  <p className="mt-2 text-3xl font-semibold">{card.value as number}</p>
                  {"hint" in card && card.hint ? <p className="mt-1 text-xs text-slate-500">{card.hint}</p> : null}
                </Card>
              );
              return card.to ? (
                <Link key={card.label} to={card.to}>
                  {body}
                </Link>
              ) : (
                <div key={card.label}>{body}</div>
              );
            })}
      </div>

      <div className="mt-6 grid gap-4 xl:grid-cols-2">
        <Card>
          <h2 className="mb-4 font-medium">Daily generation and publishing</h2>
          <div className="h-64">
            <ResponsiveContainer>
              <LineChart data={mergeDaily(charts.data?.generated_per_day, charts.data?.published_per_day)}>
                <CartesianGrid stroke="#243056" />
                <XAxis dataKey="date" stroke="#94a3b8" />
                <YAxis stroke="#94a3b8" allowDecimals={false} />
                <Tooltip />
                <Line type="monotone" dataKey="generated" stroke="#7c5cff" />
                <Line type="monotone" dataKey="published" stroke="#38bdf8" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>
        <Card>
          <h2 className="mb-4 font-medium">Category distribution</h2>
          <div className="h-64">
            <ResponsiveContainer>
              <BarChart data={charts.data?.category_distribution || []}>
                <CartesianGrid stroke="#243056" />
                <XAxis dataKey="category" stroke="#94a3b8" hide />
                <YAxis stroke="#94a3b8" allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="count" fill="#7c5cff" />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="mt-3 text-sm text-slate-400">
            Generation success {charts.data?.generation_success_rate ?? 0}% · Publishing success {charts.data?.publishing_success_rate ?? 0}%
          </p>
        </Card>
      </div>

      <div className="mt-6 grid gap-4 xl:grid-cols-3">
        <Card className="xl:col-span-2">
          <h2 className="mb-4 font-medium">Recent videos</h2>
          {!recent.data?.length ? (
            <EmptyState title="No videos yet" body="Generate a video to populate the library." />
          ) : (
            <div className="space-y-3">
              {recent.data.map((video) => (
                <div key={video.id} className="flex items-center gap-3 rounded-xl border border-white/5 p-3">
                  {video.thumbnail_url ? <img src={mediaUrl(video.thumbnail_url)} alt="" className="h-16 w-10 rounded object-cover" /> : <div className="h-16 w-10 rounded bg-navy-700" />}
                  <div className="min-w-0 flex-1">
                    <p className="truncate font-medium">{video.title}</p>
                    <p className="text-xs text-slate-400">{video.category} · {formatIst(video.created_at)}</p>
                  </div>
                  <Badge tone={statusTone(video.generation_status)}>
                    {video.generation_status === "processing" || video.generation_status === "pending"
                      ? stageInfo(video.current_stage).label
                      : video.generation_status}
                  </Badge>
                </div>
              ))}
            </div>
          )}
        </Card>
        <div className="space-y-4">
          <Card>
            <h2 className="mb-3 font-medium">Worker status</h2>
            <p className="text-sm text-slate-300">Queued jobs: {worker.data?.queued_jobs ?? 0}</p>
            <p className="text-sm text-slate-300">Running jobs: {worker.data?.running_jobs ?? 0}</p>
            <div className="mt-3 space-y-2">
              {(worker.data?.workers || []).map((item: { worker_id: string; status: string }) => (
                <div key={item.worker_id} className="flex justify-between text-sm">
                  <span className="truncate text-slate-400">{item.worker_id}</span>
                  <Badge tone={item.status === "busy" ? "amber" : "green"}>{item.status}</Badge>
                </div>
              ))}
              {!worker.data?.workers?.length && <p className="text-sm text-slate-500">No worker heartbeat yet.</p>}
            </div>
          </Card>
          <Card>
            <h2 className="mb-3 font-medium">Upcoming schedule</h2>
            {!upcoming.data?.length ? (
              <p className="text-sm text-slate-500">No upcoming scheduled videos.</p>
            ) : (
              upcoming.data.map((video) => (
                <div key={video.id} className="mb-3 rounded-xl bg-navy-900 p-3">
                  <p className="font-medium">{video.title}</p>
                  <p className="text-xs text-slate-400">{formatIst(video.scheduled_publish_at)} · {countdown(video.scheduled_publish_at)}</p>
                </div>
              ))
            )}
          </Card>
        </div>
      </div>
    </div>
  );
}

function mergeDaily(generated: { date: string; count: number }[] = [], published: { date: string; count: number }[] = []) {
  const map = new Map<string, { date: string; generated: number; published: number }>();
  generated.forEach((row) => map.set(row.date, { date: row.date, generated: row.count, published: 0 }));
  published.forEach((row) => {
    const current = map.get(row.date) || { date: row.date, generated: 0, published: 0 };
    current.published = row.count;
    map.set(row.date, current);
  });
  return Array.from(map.values());
}
