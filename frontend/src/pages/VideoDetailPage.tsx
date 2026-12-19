import { useParams } from "react-router-dom";
import { VideosPage } from "./VideosPage";
import { useQuery } from "@tanstack/react-query";
import { api, mediaUrl } from "../services/api";
import { Card, PageHeader } from "../components/ui";

export function VideoDetailPage() {
  const { id } = useParams();
  const video = useQuery({ queryKey: ["video", id], queryFn: async () => (await api.get(`/videos/${id}`)).data, enabled: Boolean(id) });
  if (!video.data) return <VideosPage />;
  return (
    <div>
      <PageHeader title={video.data.title} subtitle={video.data.topic} />
      <Card>
        {video.data.stream_url ? <video className="mx-auto max-h-[640px] rounded-xl" controls src={mediaUrl(video.data.stream_url)} /> : <p>Video file unavailable.</p>}
        <pre className="mt-4 overflow-auto text-xs text-slate-300">{JSON.stringify(video.data.script, null, 2)}</pre>
      </Card>
    </div>
  );
}
