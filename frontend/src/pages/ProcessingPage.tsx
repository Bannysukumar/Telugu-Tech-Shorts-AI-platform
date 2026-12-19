import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api, errorMessage, mediaUrl } from "../services/api";
import { Badge, Button, Card, EmptyState, ErrorState, PageHeader, Skeleton } from "../components/ui";
import { GenerationProgress } from "../components/GenerationProgress";
import { formatIst } from "../utils/time";
import { estimateRemainingSeconds, formatEta, formatFinishClock } from "../utils/stages";
import type { Paginated, Video } from "../types";

export function ProcessingPage() {
  const [nowMs, setNowMs] = useState(() => Date.now());
  useEffect(() => {
    const id = window.setInterval(() => setNowMs(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, []);

  const videos = useQuery({
    queryKey: ["processing-videos"],
    queryFn: async () =>
      (
        await api.get("/videos", {
          params: { page: 1, page_size: 50, generation_status: "pending,processing" },
        })
      ).data as Paginated<Video>,
    refetchInterval: 2500,
  });
  const worker = useQuery({
    queryKey: ["worker-status"],
    queryFn: async () => (await api.get("/dashboard/worker-status")).data,
    refetchInterval: 5000,
  });

  const items = videos.data?.items || [];
  const avgProgress =
    items.length > 0
      ? Math.round(
          items.reduce((sum, item) => sum + (item.generation_progress || item.active_job?.progress || 0), 0) / items.length
        )
      : 0;
  const longestEtaSeconds = items.reduce((max, item) => {
    const progress = item.generation_progress ?? item.active_job?.progress ?? 0;
    const stage = item.current_stage || item.active_job?.current_stage || item.generation_status;
    const started = item.active_job?.updated_at || item.created_at;
    const retrying = Boolean(item.auto_retry?.status === "retrying" || item.auto_retry?.attempt);
    return Math.max(
      max,
      estimateRemainingSeconds(progress, started, item.render_progress, {
        stage,
        activityAt: item.active_job?.updated_at || item.created_at,
        retrying,
      })
    );
  }, 0);

  return (
    <div>
      <PageHeader
        title="Processing"
        subtitle="Live generation progress with percent complete and estimated time to finish."
        actions={
          <div className="flex flex-wrap gap-2 text-xs">
            <Badge tone="amber">{items.length} active</Badge>
            <Badge tone="blue">Worker jobs {worker.data?.running_jobs ?? 0}</Badge>
            <Badge tone="slate">Queue {worker.data?.queued_jobs ?? 0}</Badge>
          </div>
        }
      />

      {items.length > 0 ? (
        <Card className="mb-4">
          <div className="flex flex-wrap items-end justify-between gap-3">
            <div>
              <p className="text-sm text-ink-400">Overall batch progress</p>
              <p className="mt-1 font-display text-2xl font-semibold">{avgProgress}% average complete</p>
            </div>
            <div className="text-right">
              <p className="text-sm text-ink-400">Estimated batch finish</p>
              <p className="mt-1 font-display text-xl font-semibold text-accent-blue">{formatEta(longestEtaSeconds)}</p>
              <p className="text-xs text-ink-500">Around {formatFinishClock(longestEtaSeconds, nowMs)} IST</p>
            </div>
          </div>
          <div className="mt-3 h-2 overflow-hidden rounded-full bg-white/10">
            <div className="h-full rounded-full bg-gradient-to-r from-sky-400 to-violet-400 transition-[width]" style={{ width: `${avgProgress}%` }} />
          </div>
        </Card>
      ) : null}

      {videos.isLoading ? <Skeleton className="h-64" /> : null}
      {videos.isError ? <ErrorState message={errorMessage(videos.error)} /> : null}
      {!videos.isLoading && !items.length ? (
        <EmptyState title="Nothing is generating right now" body="When the scheduler starts a Short, you will see stage-by-stage progress and ETA here." />
      ) : null}

      <div className="space-y-4">
        {items.map((video) => {
          const progress = video.generation_progress ?? video.active_job?.progress ?? 0;
          const stage = video.current_stage || video.active_job?.current_stage || video.generation_status;
          const startedAt = video.active_job?.updated_at || video.created_at;
          return (
            <Card key={video.id}>
              <div className="flex flex-col gap-4 lg:flex-row">
                <div className="aspect-[9/16] w-full max-w-[120px] overflow-hidden rounded-xl bg-navy-900">
                  {video.thumbnail_url ? (
                    <img src={mediaUrl(video.thumbnail_url)} alt="" className="h-full w-full object-cover" />
                  ) : (
                    <div className="flex h-full items-center justify-center text-xs text-slate-500">Building…</div>
                  )}
                </div>
                <div className="min-w-0 flex-1 space-y-3">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <h2 className="font-display text-lg font-medium">{video.title}</h2>
                      <p className="text-sm text-ink-400">
                        {video.category} · started {formatIst(video.created_at)}
                      </p>
                    </div>
                    <Link to={`/videos/${video.id}`}>
                      <Button variant="secondary">Open details</Button>
                    </Link>
                  </div>
                  <GenerationProgress
                    stage={stage}
                    progress={progress}
                    generationStatus={video.generation_status}
                    renderProgress={video.render_progress}
                    errorMessage={video.error_message || video.active_job?.error_message}
                    autoRetry={video.auto_retry}
                    startedAt={startedAt}
                    nowMs={nowMs}
                  />
                </div>
              </div>
            </Card>
          );
        })}
      </div>
    </div>
  );
}
