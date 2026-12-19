import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, errorMessage } from "../../services/api";
import { Badge, Button, Card, PageHeader, Skeleton } from "../../components/ui";

export function TopicIntelligencePage() {
  const queryClient = useQueryClient();
  const discoveries = useQuery({
    queryKey: ["growth-topics"],
    queryFn: async () => (await api.get("/growth/topics", { params: { page_size: 50 } })).data,
  });
  const discover = useMutation({
    mutationFn: async () => (await api.post("/growth/topics/discover")).data,
    onSuccess: (data) => {
      toast.success(`Discovered ${data.created_discoveries}, promoted ${data.created_topics}`);
      queryClient.invalidateQueries({ queryKey: ["growth-topics"] });
      queryClient.invalidateQueries({ queryKey: ["growth-overview"] });
    },
    onError: (error) => toast.error(errorMessage(error)),
  });

  return (
    <div>
      <PageHeader
        title="Topic Intelligence"
        subtitle="Evidence-backed discoveries with scores, sources, and approve/reject controls."
      />
      <div className="mb-4 flex gap-2">
        <Button onClick={() => discover.mutate()} disabled={discover.isPending}>
          {discover.isPending ? "Researching…" : "Run discovery now"}
        </Button>
      </div>
      {discoveries.isLoading ? (
        <Skeleton className="h-64 w-full" />
      ) : (
        <Card>
          {(discoveries.data?.items || []).map(
            (item: {
              id: string;
              title: string;
              category: string;
              score: number;
              reason?: string;
              status: string;
              sources?: { name: string; evidence: string }[];
              provisional?: boolean;
            }) => (
              <div key={item.id} className="border-t border-white/5 py-3 first:border-0">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <p className="font-medium">{item.title}</p>
                    <p className="text-sm text-slate-400">
                      {item.category} · score {item.score}
                      {item.provisional ? " · provisional" : ""}
                    </p>
                    <p className="mt-1 text-sm text-slate-400">{item.reason}</p>
                    <div className="mt-2 space-y-1">
                      {(item.sources || []).slice(0, 3).map((source, index) => (
                        <p key={`${item.id}-${index}`} className="text-xs text-slate-500">
                          {source.name}: {source.evidence}
                        </p>
                      ))}
                    </div>
                  </div>
                  <div className="flex flex-col items-end gap-2">
                    <Badge tone={item.status === "approved" ? "green" : item.status === "rejected" ? "rose" : "amber"}>
                      {item.status}
                    </Badge>
                    {item.status === "pending_review" && (
                      <div className="flex gap-2">
                        <Button
                          variant="secondary"
                          onClick={async () => {
                            await api.post(`/growth/topics/${item.id}/review`, { approve: true });
                            queryClient.invalidateQueries({ queryKey: ["growth-topics"] });
                          }}
                        >
                          Approve
                        </Button>
                        <Button
                          variant="danger"
                          onClick={async () => {
                            await api.post(`/growth/topics/${item.id}/review`, { approve: false });
                            queryClient.invalidateQueries({ queryKey: ["growth-topics"] });
                          }}
                        >
                          Reject
                        </Button>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            )
          )}
          {(discoveries.data?.items || []).length === 0 && (
            <p className="text-sm text-slate-400">No discoveries yet. Run research to populate this list from real sources.</p>
          )}
        </Card>
      )}
    </div>
  );
}
