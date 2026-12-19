import { useQuery } from "@tanstack/react-query";
import { api } from "../../services/api";
import { Badge, Card, PageHeader, Skeleton } from "../../components/ui";

export function PublishingOptimizerPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["growth-publishing"],
    queryFn: async () => (await api.get("/growth/publishing")).data,
  });

  if (isLoading) return <Skeleton className="h-64 w-full" />;

  return (
    <div>
      <PageHeader
        title="Publishing Optimizer"
        subtitle="Recommended IST slots, deadlines, and confidence levels from real channel data."
      />
      <p className="mb-4 text-sm text-slate-400">{data?.disclaimer}</p>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <h2 className="mb-3 font-medium">Slot performance</h2>
          {(data?.slots || []).length === 0 && <p className="text-sm text-slate-400">No slot samples yet. Defaults remain provisional.</p>}
          {(data?.slots || []).map((slot: { id: string; slot: string; avg_views?: number; sample_size?: number; provisional?: boolean }) => (
            <div key={slot.id || slot.slot} className="flex items-center justify-between border-t border-white/5 py-2 text-sm">
              <div>
                <p>{slot.slot} IST</p>
                <p className="text-slate-400">
                  avg views {slot.avg_views ?? "n/a"} · n={slot.sample_size || 0}
                </p>
              </div>
              <Badge tone={slot.provisional ? "amber" : "green"}>{slot.provisional ? "Provisional" : "Learned"}</Badge>
            </div>
          ))}
        </Card>
        <Card>
          <h2 className="mb-3 font-medium">Upcoming deadlines</h2>
          {(data?.planned || []).map(
            (item: {
              slot_key: string;
              slot: string;
              publish_at: string;
              upload_deadline: string;
              generation_deadline: string;
              confidence: string;
              provisional?: boolean;
              should_start_now?: boolean;
            }) => (
              <div key={item.slot_key} className="border-t border-white/5 py-2 text-sm">
                <p>
                  {item.slot} · {item.slot_key}
                </p>
                <p className="text-slate-400">Publish {item.publish_at}</p>
                <p className="text-slate-400">Upload by {item.upload_deadline}</p>
                <p className="text-slate-400">Generate by {item.generation_deadline}</p>
                <div className="mt-1 flex gap-2">
                  <Badge tone="blue">{item.confidence}</Badge>
                  {item.should_start_now && <Badge tone="green">Due now</Badge>}
                  {item.provisional && <Badge tone="amber">Provisional</Badge>}
                </div>
              </div>
            )
          )}
        </Card>
      </div>
    </div>
  );
}
