import { useQuery } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, mediaUrl } from "../services/api";
import { Button, Card, EmptyState, PageHeader } from "../components/ui";
import { formatDuration, formatIst } from "../utils/time";
import type { Video } from "../types";

export function PublishedPage() {
  const videos = useQuery({
    queryKey: ["published"],
    queryFn: async () => (await api.get("/videos", { params: { publishing_status: "published", page_size: 50 } })).data.items as Video[],
  });

  return (
    <div>
      <PageHeader title="Published Videos" subtitle="Open YouTube, copy URLs, and inspect analytics only when the API returns them." />
      {!videos.data?.length ? <EmptyState title="No published videos" body="Published uploads will appear here." /> : null}
      <div className="grid gap-4 md:grid-cols-2">
        {(videos.data || []).map((video) => (
          <PublishedCard key={video.id} video={video} />
        ))}
      </div>
    </div>
  );
}

function PublishedCard({ video }: { video: Video }) {
  const analytics = useQuery({
    queryKey: ["video-analytics", video.id],
    queryFn: async () => (await api.get(`/videos/${video.id}/analytics`)).data,
  });
  return (
    <Card>
      {video.thumbnail_url ? <img src={mediaUrl(video.thumbnail_url)} alt="" className="mb-3 h-56 w-full rounded-xl object-contain bg-navy-900" /> : null}
      <h3 className="font-medium">{video.title}</h3>
      <p className="text-sm text-slate-400">{video.youtube_video_id} · {video.category} · {formatDuration(video.duration)}</p>
      <p className="text-xs text-slate-500">{formatIst(video.published_at)}</p>
      <div className="mt-3 flex flex-wrap gap-2">
        {video.youtube_url ? <a href={video.youtube_url} target="_blank" rel="noreferrer"><Button variant="secondary">Open on YouTube</Button></a> : null}
        <Button variant="secondary" onClick={() => { navigator.clipboard.writeText(video.youtube_url || ""); toast.success("URL copied"); }}>Copy URL</Button>
        {video.has_video ? <a href={mediaUrl(`/api/v1/videos/${video.id}/download`)}><Button variant="ghost">Download local video</Button></a> : null}
      </div>
      <div className="mt-3 text-sm text-slate-300">
        {analytics.data?.available ? (
          <p>Views: {analytics.data.views ?? "unavailable"} · Likes: {analytics.data.likes ?? "unavailable"} · Comments: {analytics.data.comments ?? "unavailable"}</p>
        ) : (
          <p>Analytics unavailable{analytics.data?.reason ? `: ${analytics.data.reason}` : ""}</p>
        )}
      </div>
    </Card>
  );
}
