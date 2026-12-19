import { useParams } from "react-router-dom";
import { VideosPage } from "./VideosPage";
import { useQuery } from "@tanstack/react-query";
import { api } from "../services/api";
import { Card, PageHeader } from "../components/ui";
import { VideoPlayer } from "../components/VideoPlayer";

export function VideoDetailPage() {
  const { id } = useParams();
  const video = useQuery({
    queryKey: ["video", id],
    queryFn: async () => (await api.get(`/videos/${id}`)).data,
    enabled: Boolean(id),
    refetchInterval: (query) => {
      const status = query.state.data?.generation_status;
      return status === "processing" || status === "pending" ? 2500 : false;
    },
  });
  if (!video.data) return <VideosPage />;
  return (
    <div>
      <PageHeader title={video.data.title} subtitle={video.data.topic} />
      <Card>
        <VideoPlayer
          streamUrl={video.data.stream_url}
          posterUrl={video.data.thumbnail_url}
          generationStatus={video.data.generation_status}
          publishingStatus={video.data.publishing_status}
          renderProgress={video.data.render_progress}
          stage={video.data.current_stage || video.data.active_job?.current_stage}
          progress={video.data.generation_progress ?? video.data.active_job?.progress}
          errorMessage={video.data.error_message || video.data.active_job?.error_message}
          autoRetry={video.data.auto_retry}
          startedAt={video.data.created_at}
        />
        {video.data.validation ? (
          <pre className="mt-4 overflow-auto text-xs text-slate-400">{JSON.stringify(video.data.validation, null, 2)}</pre>
        ) : null}
      </Card>
    </div>
  );
}
