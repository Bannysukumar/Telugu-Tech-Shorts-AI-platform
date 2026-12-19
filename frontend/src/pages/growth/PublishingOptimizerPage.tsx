import { useQuery } from "@tanstack/react-query";
import { api } from "../../services/api";
import { Badge, Card, PageHeader, Skeleton } from "../../components/ui";
import { formatIst, formatSlotFriendly } from "../../utils/time";

export function PublishingOptimizerPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["growth-publishing"],
    queryFn: async () => (await api.get("/growth/publishing")).data,
  });

  if (isLoading) return <Skeleton className="h-64 w-full" />;

  return (
    <div>
      <PageHeader
        title="Publish times"
        subtitle="When Shorts go live on YouTube (IST), and when generation should start before each slot."
      />
      <p className="mb-4 text-sm text-slate-400">{data?.disclaimer || "Times below use your saved Automation Controls."}</p>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <h2 className="mb-3 font-medium">Slot performance</h2>
          {(data?.slots || []).length === 0 && <p className="text-sm text-slate-400">No analytics samples yet — using default slots.</p>}
          {(data?.slots || []).map((slot: { id: string; slot: string; avg_views?: number; sample_size?: number; provisional?: boolean }) => (
            <div key={slot.id || slot.slot} className="flex items-center justify-between border-t border-white/5 py-2 text-sm">
              <div>
                <p className="font-medium">{slot.slot} IST</p>
                <p className="text-slate-400">
                  avg views {slot.avg_views ?? "n/a"} · samples {slot.sample_size || 0}
                </p>
              </div>
              <Badge tone={slot.provisional ? "amber" : "green"}>{slot.provisional ? "Learning" : "Learned"}</Badge>
            </div>
          ))}
        </Card>
        <Card>
          <h2 className="mb-3 font-medium">Upcoming automatic deadlines</h2>
          {(data?.planned || []).length === 0 && <p className="text-sm text-slate-400">No upcoming slots planned yet.</p>}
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
              <div key={item.slot_key} className="border-t border-white/5 py-3 text-sm">
                <p className="font-medium">
                  Goes live {formatSlotFriendly(item.slot)}
                </p>
                <p className="mt-1 text-slate-300">Generate by {formatIst(item.generation_deadline)}</p>
                <p className="text-slate-300">Upload by {formatIst(item.upload_deadline)}</p>
                <p className="text-slate-300">Publish {formatIst(item.publish_at)}</p>
                <div className="mt-2 flex flex-wrap gap-2">
                  <Badge tone="blue">{item.confidence}</Badge>
                  {item.should_start_now && <Badge tone="green">Due now</Badge>}
                  {item.provisional && <Badge tone="amber">Still learning</Badge>}
                </div>
              </div>
            )
          )}
        </Card>
      </div>
    </div>
  );
}
