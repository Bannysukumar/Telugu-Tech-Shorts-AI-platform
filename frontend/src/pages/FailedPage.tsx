import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api } from "../services/api";
import { Button, Card, EmptyState, PageHeader } from "../components/ui";
import { formatIst } from "../utils/time";
import type { Video } from "../types";

export function FailedPage() {
  const queryClient = useQueryClient();
  const videos = useQuery({
    queryKey: ["failed"],
    queryFn: async () => {
      const all = (await api.get("/videos", { params: { page_size: 100 } })).data.items as Video[];
      return all.filter((item) => item.generation_status === "failed" || item.publishing_status === "failed");
    },
  });

  return (
    <div>
      <PageHeader title="Failed Videos" subtitle="Retry the failed stage or regenerate a specific asset." />
      {!videos.data?.length ? <EmptyState title="No failed videos" body="Failures will appear here with stage and error details." /> : null}
      <div className="space-y-3">
        {(videos.data || []).map((video) => (
          <Card key={video.id}>
            <p className="font-medium">{video.title}</p>
            <p className="text-sm text-slate-400">Stage: {video.current_stage || video.generation_status} · retries {video.retry_count || 0}</p>
            <p className="text-sm text-rose-300">{video.error_message}</p>
            <p className="text-xs text-slate-500">{formatIst(video.created_at)}</p>
            <div className="mt-3 flex flex-wrap gap-2">
              <Button variant="secondary" onClick={async () => { await api.post(`/videos/${video.id}/regenerate-video`); toast.success("Retry queued"); queryClient.invalidateQueries({ queryKey: ["failed"] }); }}>Retry failed stage</Button>
              <Button variant="secondary" onClick={async () => { await api.post(`/videos/${video.id}/regenerate-script`); toast.success("Script regeneration queued"); }}>Regenerate script</Button>
              <Button variant="secondary" onClick={async () => { await api.post(`/videos/${video.id}/regenerate-voice`); toast.success("Voice regeneration queued"); }}>Regenerate voice</Button>
              <Button variant="secondary" onClick={async () => { await api.post(`/videos/${video.id}/retry-upload`); toast.success("Upload retry queued"); }}>Retry upload</Button>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
