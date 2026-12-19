import { useQuery } from "@tanstack/react-query";
import { api } from "../../services/api";
import { Badge, Card, PageHeader, Skeleton } from "../../components/ui";

export function GrowthOverviewPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["growth-overview"],
    queryFn: async () => (await api.get("/growth/overview")).data,
  });

  if (isLoading) return <Skeleton className="h-64 w-full" />;

  return (
    <div>
      <PageHeader
        title="Growth Overview"
        subtitle="How the auto channel is doing — topics found, videos made, and what is working."
      />
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {[
          ["Topics discovered", data?.topics_discovered],
          ["Topics selected", data?.topics_selected],
          ["Videos generated", data?.videos_generated],
          ["Videos published", data?.videos_published],
        ].map(([label, value]) => (
          <Card key={String(label)}>
            <p className="text-sm text-slate-400">{label}</p>
            <p className="mt-2 text-3xl font-semibold">{value ?? 0}</p>
          </Card>
        ))}
      </div>
      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        <Card>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="font-medium">Top categories</h2>
            <Badge tone="blue">{data?.autonomous_enabled ? "Autonomous on" : "Paused"}</Badge>
          </div>
          {(data?.top_categories || []).length === 0 && (
            <p className="text-sm text-slate-400">No performance sample yet. Insights appear after real analytics collection.</p>
          )}
          {(data?.top_categories || []).map((item: { label: string; score: number; sample_size: number; provisional?: boolean }) => (
            <div key={item.label} className="border-t border-white/5 py-2 text-sm">
              <p>{item.label}</p>
              <p className="text-slate-400">
                score {item.score} · n={item.sample_size}
                {item.provisional ? " · provisional" : ""}
              </p>
            </div>
          ))}
        </Card>
        <Card>
          <h2 className="mb-3 font-medium">Top topics</h2>
          {(data?.top_topics || []).length === 0 && (
            <p className="text-sm text-slate-400">Waiting for published videos with YouTube statistics.</p>
          )}
          {(data?.top_topics || []).map((item: { label: string; score: number; sample_size: number }) => (
            <div key={item.label} className="border-t border-white/5 py-2 text-sm">
              <p>{item.label}</p>
              <p className="text-slate-400">score {item.score} · n={item.sample_size}</p>
            </div>
          ))}
        </Card>
      </div>
      <Card className="mt-4">
        <h2 className="mb-3 font-medium">Publish trend</h2>
        <div className="flex flex-wrap gap-2">
          {(data?.growth_trend || []).map((row: { date: string; published: number }) => (
            <div key={row.date} className="rounded-xl border border-white/10 px-3 py-2 text-sm">
              <p className="text-slate-400">{row.date}</p>
              <p className="font-medium">{row.published}</p>
            </div>
          ))}
          {(data?.growth_trend || []).length === 0 && <p className="text-sm text-slate-400">No published videos in the tracked window.</p>}
        </div>
        {data?.latest_insight_note && <p className="mt-4 text-sm text-slate-400">{data.latest_insight_note}</p>}
      </Card>
    </div>
  );
}
