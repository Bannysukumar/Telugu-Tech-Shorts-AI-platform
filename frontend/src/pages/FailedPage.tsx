import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { api, errorMessage } from "../services/api";
import { Badge, Button, Card, EmptyState, ErrorState, PageHeader, Skeleton } from "../components/ui";
import { GenerationProgress } from "../components/GenerationProgress";
import { formatIst } from "../utils/time";
import { friendlyError, recommendedRetryAction } from "../utils/stages";
import type { Video } from "../types";

export function FailedPage() {
  const queryClient = useQueryClient();
  const videos = useQuery({
    queryKey: ["failed"],
    queryFn: async () => {
      const all = (await api.get("/videos", { params: { page_size: 100 } })).data.items as Video[];
      return all.filter((item) => item.generation_status === "failed" || item.publishing_status === "failed");
    },
    refetchInterval: 8000,
  });

  const retry = async (video: Video) => {
    const action = recommendedRetryAction(video.current_stage, video.error_message);
    const url =
      action === "retry-upload"
        ? `/videos/${video.id}/retry-upload`
        : `/videos/${video.id}/${action}`;
    try {
      await api.post(url);
      toast.success("Fix & retry queued — watch Processing for live progress");
      queryClient.invalidateQueries({ queryKey: ["failed"] });
      queryClient.invalidateQueries({ queryKey: ["processing-videos"] });
    } catch (error) {
      toast.error(errorMessage(error));
    }
  };

  return (
    <div>
      <PageHeader
        title="Failed Videos"
        subtitle="Plain-language reasons, what the system already tried, and one-click Fix & Retry."
      />
      {videos.isLoading ? <Skeleton className="h-40" /> : null}
      {videos.isError ? <ErrorState message={errorMessage(videos.error)} /> : null}
      {!videos.isLoading && !videos.data?.length ? (
        <EmptyState title="No failed videos" body="If something breaks, the reason and retry options appear here." />
      ) : null}
      <div className="space-y-3">
        {(videos.data || []).map((video) => {
          const info = friendlyError(video.error_message);
          return (
            <Card key={video.id}>
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <p className="font-medium">{video.title}</p>
                  <p className="text-xs text-slate-500">{formatIst(video.created_at)} · retries {video.retry_count || 0}</p>
                </div>
                <div className="flex gap-2">
                  <Badge tone="rose">Failed</Badge>
                  {info.autoFixable ? <Badge tone="amber">Auto-fixable</Badge> : <Badge tone="slate">Needs you</Badge>}
                </div>
              </div>

              <div className="mt-3">
                <GenerationProgress
                  stage={video.current_stage || "FAILED"}
                  progress={video.generation_progress || 0}
                  generationStatus="failed"
                  renderProgress={video.render_progress}
                  errorMessage={video.error_message}
                  autoRetry={video.auto_retry}
                  compact
                />
              </div>

              <div className="mt-3 flex flex-wrap gap-2">
                <Button onClick={() => retry(video)}>Fix & Retry</Button>
                <Button
                  variant="secondary"
                  onClick={async () => {
                    await api.post(`/videos/${video.id}/regenerate-video`);
                    toast.success("Full regenerate queued");
                    queryClient.invalidateQueries({ queryKey: ["failed"] });
                  }}
                >
                  Regenerate full video
                </Button>
                <Button
                  variant="secondary"
                  onClick={async () => {
                    await api.post(`/videos/${video.id}/retry-upload`);
                    toast.success("Upload retry queued");
                  }}
                >
                  Retry YouTube upload
                </Button>
                <Link to={`/videos/${video.id}`}>
                  <Button variant="ghost">Open details</Button>
                </Link>
              </div>
            </Card>
          );
        })}
      </div>
    </div>
  );
}
