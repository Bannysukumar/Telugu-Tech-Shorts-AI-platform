import { useQuery } from "@tanstack/react-query";
import { api } from "../services/api";
import { Card, PageHeader } from "../components/ui";
import { formatIst } from "../utils/time";

export function ActivityPage() {
  const logs = useQuery({ queryKey: ["activity"], queryFn: async () => (await api.get("/activity-logs")).data });
  return (
    <div>
      <PageHeader title="Activity Logs" subtitle="Login, generation, publishing, schedule, and settings events." />
      <Card>
        {(logs.data?.items || []).map((item: { id: string; action: string; description: string; created_at: string; entity_id?: string; status?: string }) => (
          <div key={item.id} className="border-t border-white/5 py-3 text-sm">
            <p className="font-medium">{item.action}</p>
            <p className="text-slate-400">{item.description}</p>
            <p className="text-xs text-slate-500">{formatIst(item.created_at)} · {item.entity_id || "—"} · {item.status || "success"}</p>
          </div>
        ))}
      </Card>
    </div>
  );
}
