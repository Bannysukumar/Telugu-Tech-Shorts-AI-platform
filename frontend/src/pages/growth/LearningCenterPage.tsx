import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, errorMessage } from "../../services/api";
import { Button, Card, PageHeader, Skeleton } from "../../components/ui";

export function LearningCenterPage() {
  const queryClient = useQueryClient();
  const { data, isLoading } = useQuery({
    queryKey: ["growth-learning"],
    queryFn: async () => (await api.get("/growth/learning")).data,
  });
  const collect = useMutation({
    mutationFn: async () => (await api.post("/growth/learning/collect")).data,
    onSuccess: (result) => {
      toast.success(`Collected ${result.collected || 0} analytics rows`);
      queryClient.invalidateQueries({ queryKey: ["growth-learning"] });
      queryClient.invalidateQueries({ queryKey: ["growth-overview"] });
    },
    onError: (error) => toast.error(errorMessage(error)),
  });

  if (isLoading) return <Skeleton className="h-64 w-full" />;
  const latest = data?.latest;

  return (
    <div>
      <PageHeader title="Learning Center" subtitle="Rolling insights from real YouTube statistics — never invented metrics." />
      <Button className="mb-4" onClick={() => collect.mutate()} disabled={collect.isPending}>
        {collect.isPending ? "Collecting…" : "Collect analytics now"}
      </Button>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <h2 className="mb-3 font-medium">Recommendations</h2>
          {(latest?.recommendations || []).map((item: string) => (
            <p key={item} className="border-t border-white/5 py-2 text-sm text-slate-300">
              {item}
            </p>
          ))}
          {!latest && <p className="text-sm text-slate-400">No insights yet.</p>}
          {latest?.note && <p className="mt-3 text-sm text-slate-400">{latest.note}</p>}
        </Card>
        <Card>
          <h2 className="mb-3 font-medium">Winning patterns</h2>
          <p className="text-sm text-slate-400">Topics</p>
          {(latest?.best_topics || []).slice(0, 5).map((item: { label: string; score: number }) => (
            <p key={item.label} className="text-sm">
              {item.label} · {item.score}
            </p>
          ))}
          <p className="mt-3 text-sm text-slate-400">Weak patterns</p>
          {(latest?.weak_patterns || []).length === 0 && <p className="text-sm text-slate-500">None flagged yet.</p>}
          {(latest?.weak_patterns || []).map((item: { label: string; score: number }) => (
            <p key={item.label} className="text-sm">
              {item.label} · {item.score}
            </p>
          ))}
        </Card>
      </div>
      <Card className="mt-4">
        <h2 className="mb-3 font-medium">Learning history</h2>
        {(data?.history || []).map((item: { id: string; summary: string; created_at: string }) => (
          <div key={item.id} className="border-t border-white/5 py-2 text-sm">
            <p>{item.summary}</p>
            <p className="text-slate-400">{item.created_at}</p>
          </div>
        ))}
      </Card>
    </div>
  );
}
