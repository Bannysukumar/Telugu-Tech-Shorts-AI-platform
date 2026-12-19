import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { Eye, Heart, MessageCircle, Users, RefreshCw } from "lucide-react";
import { api, errorMessage, mediaUrl } from "../services/api";
import { Badge, Button, Card, EmptyState, ErrorState, PageHeader, Skeleton } from "../components/ui";
import { formatIst } from "../utils/time";

type PerfVideo = {
  id: string;
  title?: string;
  category?: string;
  published_at?: string | null;
  youtube_url?: string | null;
  thumbnail_url?: string | null;
  views?: number | null;
  likes?: number | null;
  comments?: number | null;
  engagement_rate?: number | null;
};

type PerfResponse = {
  channel: {
    connected?: boolean;
    channel_name?: string | null;
    subscribers?: number | null;
    total_views?: number | null;
    video_count?: number | null;
    refresh_error?: string;
  };
  videos: PerfVideo[];
  note?: string;
};

function fmtCount(value?: number | null) {
  if (value == null) return "—";
  return new Intl.NumberFormat("en-IN").format(value);
}

export function PerformancePage() {
  const queryClient = useQueryClient();
  const perf = useQuery({
    queryKey: ["channel-performance"],
    queryFn: async () => (await api.get("/analytics/performance", { params: { limit: 24 } })).data as PerfResponse,
    refetchInterval: 60_000,
  });

  const refresh = async () => {
    try {
      await api.get("/analytics/performance", { params: { limit: 24, refresh: true } });
      await queryClient.invalidateQueries({ queryKey: ["channel-performance"] });
      toast.success("Pulled latest views, likes, and subscribers from YouTube");
    } catch (error) {
      toast.error(errorMessage(error));
    }
  };

  const channel = perf.data?.channel;
  const videos = perf.data?.videos || [];

  return (
    <div>
      <PageHeader
        title="Channel pulse"
        subtitle="Last Shorts with real YouTube views, likes, and your subscriber count. Numbers are never invented."
        actions={
          <Button variant="secondary" onClick={refresh}>
            <RefreshCw size={14} />
            Refresh from YouTube
          </Button>
        }
      />

      {perf.isLoading ? <Skeleton className="mb-4 h-28" /> : null}
      {perf.isError ? <ErrorState message={errorMessage(perf.error)} /> : null}

      {channel ? (
        <div className="mb-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <Card>
            <p className="text-xs text-ink-400">Channel</p>
            <p className="mt-1 font-display text-lg font-semibold">{channel.channel_name || "Not connected"}</p>
            <div className="mt-2">
              <Badge tone={channel.connected ? "green" : "amber"}>
                {channel.connected ? "Connected" : "Connect YouTube"}
              </Badge>
            </div>
          </Card>
          <Card>
            <p className="flex items-center gap-1.5 text-xs text-ink-400">
              <Users size={12} /> Subscribers
            </p>
            <p className="mt-1 font-display text-2xl font-semibold">{fmtCount(channel.subscribers)}</p>
          </Card>
          <Card>
            <p className="flex items-center gap-1.5 text-xs text-ink-400">
              <Eye size={12} /> Channel views
            </p>
            <p className="mt-1 font-display text-2xl font-semibold">{fmtCount(channel.total_views)}</p>
          </Card>
          <Card>
            <p className="text-xs text-ink-400">Videos on channel</p>
            <p className="mt-1 font-display text-2xl font-semibold">{fmtCount(channel.video_count)}</p>
          </Card>
        </div>
      ) : null}

      {channel?.refresh_error ? (
        <p className="mb-3 text-sm text-amber-200">Could not refresh live stats: {channel.refresh_error}</p>
      ) : null}

      {!perf.isLoading && !videos.length ? (
        <EmptyState
          title="No published Shorts yet"
          body="After a video goes live on YouTube, views and likes appear here. Connect the channel under Channel if needed."
        />
      ) : null}

      <div className="space-y-3">
        {videos.map((video) => (
          <Card key={video.id} className="flex flex-col gap-3 sm:flex-row sm:items-center">
            <div className="h-24 w-14 shrink-0 overflow-hidden rounded-lg bg-navy-900">
              {video.thumbnail_url ? (
                <img src={mediaUrl(video.thumbnail_url)} alt="" className="h-full w-full object-cover" />
              ) : null}
            </div>
            <div className="min-w-0 flex-1">
              <p className="font-medium text-ink-50">{video.title}</p>
              <p className="text-xs text-ink-400">
                {video.category || "—"} · published {formatIst(video.published_at)}
              </p>
              <div className="mt-2 flex flex-wrap gap-3 text-sm">
                <span className="inline-flex items-center gap-1 text-sky-200">
                  <Eye size={14} /> {fmtCount(video.views)} views
                </span>
                <span className="inline-flex items-center gap-1 text-rose-200">
                  <Heart size={14} /> {fmtCount(video.likes)} likes
                </span>
                <span className="inline-flex items-center gap-1 text-emerald-200">
                  <MessageCircle size={14} /> {fmtCount(video.comments)} comments
                </span>
                {video.engagement_rate != null ? (
                  <span className="text-ink-400">{video.engagement_rate}% engagement</span>
                ) : null}
              </div>
            </div>
            <div className="flex gap-2">
              <Link to={`/videos/${video.id}`}>
                <Button variant="secondary">Details</Button>
              </Link>
              {video.youtube_url ? (
                <a href={video.youtube_url} target="_blank" rel="noreferrer">
                  <Button variant="secondary">YouTube</Button>
                </a>
              ) : null}
            </div>
          </Card>
        ))}
      </div>

      {perf.data?.note ? <p className="mt-4 text-xs text-ink-500">{perf.data.note}</p> : null}
    </div>
  );
}
