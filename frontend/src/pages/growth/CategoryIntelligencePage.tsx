import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, errorMessage } from "../../services/api";
import { Badge, Button, Card, PageHeader, Skeleton } from "../../components/ui";

export function CategoryIntelligencePage() {
  const queryClient = useQueryClient();
  const { data, isLoading } = useQuery({
    queryKey: ["growth-categories"],
    queryFn: async () => (await api.get("/growth/categories")).data,
  });

  if (isLoading) return <Skeleton className="h-64 w-full" />;

  return (
    <div>
      <PageHeader title="Category Intelligence" subtitle="Rotation, performance, and enable/disable controls." />
      <Card>
        {(data?.items || []).map(
          (item: {
            id: string;
            name: string;
            enabled: boolean;
            recent_publishes: number;
            recommendation: string;
            performance?: { sample_size?: number; avg_views?: number };
          }) => (
            <div key={item.id} className="flex flex-wrap items-center justify-between gap-3 border-t border-white/5 py-3 first:border-0">
              <div>
                <p className="font-medium">{item.name}</p>
                <p className="text-sm text-slate-400">
                  recent {item.recent_publishes} · sample {item.performance?.sample_size || 0} · avg views{" "}
                  {item.performance?.avg_views ?? "n/a"}
                </p>
                <p className="mt-1 text-sm text-slate-400">{item.recommendation}</p>
              </div>
              <div className="flex items-center gap-2">
                <Badge tone={item.enabled ? "green" : "slate"}>{item.enabled ? "Enabled" : "Disabled"}</Badge>
                <Button
                  variant="secondary"
                  onClick={async () => {
                    try {
                      await api.post(`/growth/categories/${item.id}/enable`, { enabled: !item.enabled });
                      queryClient.invalidateQueries({ queryKey: ["growth-categories"] });
                    } catch (error) {
                      toast.error(errorMessage(error));
                    }
                  }}
                >
                  {item.enabled ? "Disable" : "Enable"}
                </Button>
              </div>
            </div>
          )
        )}
      </Card>
    </div>
  );
}
