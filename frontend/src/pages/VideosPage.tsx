import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { api, errorMessage, mediaUrl } from "../services/api";
import { Badge, Button, Card, EmptyState, ErrorState, Input, PageHeader, Select, Skeleton, statusTone } from "../components/ui";
import { VideoPlayer } from "../components/VideoPlayer";
import { GenerationProgress } from "../components/GenerationProgress";
import { formatDuration, formatIst, toLocalInputValue } from "../utils/time";
import { stageInfo } from "../utils/stages";
import type { Paginated, Video } from "../types";

export function VideosPage({
  title = "All Videos",
  preset,
}: {
  title?: string;
  preset?: { generation_status?: string; publishing_status?: string };
}) {
  const [view, setView] = useState<"grid" | "table">("grid");
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [selected, setSelected] = useState<Video | null>(null);
  const queryClient = useQueryClient();

  const videos = useQuery({
    queryKey: ["videos", page, search, category, preset],
    queryFn: async () =>
      (
        await api.get("/videos", {
          params: { page, page_size: 12, search, category, ...preset },
        })
      ).data as Paginated<Video>,
    refetchInterval: preset?.generation_status?.includes("processing") ? 3000 : false,
  });
  const categories = useQuery({ queryKey: ["categories"], queryFn: async () => (await api.get("/categories")).data.items as { id: string; name: string }[] });

  const action = useMutation({
    mutationFn: async ({ url, body }: { url: string; body?: unknown }) => (await api.post(url, body)).data,
    onSuccess: () => {
      toast.success("Action queued");
      queryClient.invalidateQueries({ queryKey: ["videos"] });
    },
    onError: (error) => toast.error(errorMessage(error)),
  });

  const items = videos.data?.items || [];

  return (
    <div>
      <PageHeader
        title={title}
        subtitle="Search, preview, regenerate, schedule, and publish from one library."
        actions={
          <div className="flex gap-2">
            <Button variant={view === "grid" ? "primary" : "secondary"} onClick={() => setView("grid")}>Grid</Button>
            <Button variant={view === "table" ? "primary" : "secondary"} onClick={() => setView("table")}>Table</Button>
          </div>
        }
      />
      <div className="mb-4 grid gap-3 md:grid-cols-3">
        <Input placeholder="Search videos" value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }} />
        <Select value={category} onChange={(e) => { setCategory(e.target.value); setPage(1); }}>
          <option value="">All categories</option>
          {(categories.data || []).map((item) => (
            <option key={item.id} value={item.name}>{item.name}</option>
          ))}
        </Select>
      </div>
      {videos.isLoading ? <Skeleton className="h-64" /> : null}
      {videos.isError ? <ErrorState message={errorMessage(videos.error)} /> : null}
      {!videos.isLoading && !items.length ? <EmptyState title="No videos found" body="Try another filter or generate a new video." /> : null}

      {view === "grid" ? (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {items.map((video) => (
            <Card key={video.id}>
              <div className="mb-3 aspect-[9/16] max-h-64 overflow-hidden rounded-xl bg-navy-900">
                {video.thumbnail_url ? <img src={mediaUrl(video.thumbnail_url)} alt="" className="h-full w-full object-contain" /> : null}
              </div>
              <h3 className="font-medium">{video.title}</h3>
              <p className="text-sm text-slate-400">{video.category} · {formatDuration(video.duration)}</p>
              <div className="mt-2 flex flex-wrap gap-2">
                <Badge tone={statusTone(video.generation_status)}>
                  {video.generation_status === "processing" || video.generation_status === "pending"
                    ? `${stageInfo(video.current_stage).label} · ${video.generation_progress ?? video.active_job?.progress ?? 0}%`
                    : video.generation_status}
                </Badge>
                <Badge tone={statusTone(video.publishing_status)}>{video.publishing_status}</Badge>
              </div>
              {(video.generation_status === "processing" || video.generation_status === "pending") && (
                <div className="mt-3">
                  <GenerationProgress
                    stage={video.current_stage || video.active_job?.current_stage}
                    progress={video.generation_progress ?? video.active_job?.progress}
                    generationStatus={video.generation_status}
                    renderProgress={video.render_progress}
                    errorMessage={video.error_message}
                    autoRetry={video.auto_retry}
                    startedAt={video.created_at}
                    compact
                  />
                </div>
              )}
              {video.generation_status === "failed" && video.error_message ? (
                <p className="mt-2 line-clamp-2 text-xs text-rose-300">{video.error_message}</p>
              ) : null}
              <p className="mt-2 text-xs text-slate-500">{formatIst(video.created_at)}</p>
              <div className="mt-3 flex flex-wrap gap-2">
                <Button variant="secondary" onClick={() => setSelected(video)}>Preview</Button>
                <Link to={`/videos/${video.id}`}><Button variant="ghost">Open</Button></Link>
              </div>
            </Card>
          ))}
        </div>
      ) : (
        <Card className="overflow-x-auto">
          <table className="min-w-full text-left text-sm">
            <thead className="text-slate-400">
              <tr>
                <th className="p-2">Title</th>
                <th className="p-2">Category</th>
                <th className="p-2">Generation</th>
                <th className="p-2">Publishing</th>
                <th className="p-2">Created</th>
                <th className="p-2">Actions</th>
              </tr>
            </thead>
            <tbody>
              {items.map((video) => (
                <tr key={video.id} className="border-t border-white/5">
                  <td className="p-2">{video.title}</td>
                  <td className="p-2">{video.category}</td>
                  <td className="p-2">{video.generation_status}</td>
                  <td className="p-2">{video.publishing_status}</td>
                  <td className="p-2">{formatIst(video.created_at)}</td>
                  <td className="p-2"><Button variant="secondary" onClick={() => setSelected(video)}>Preview</Button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}

      <div className="mt-4 flex items-center justify-between">
        <Button variant="secondary" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Previous</Button>
        <span className="text-sm text-slate-400">Page {page} of {videos.data?.pages || 1}</span>
        <Button variant="secondary" disabled={page >= (videos.data?.pages || 1)} onClick={() => setPage((p) => p + 1)}>Next</Button>
      </div>

      {selected ? <VideoModal video={selected} onClose={() => setSelected(null)} onAction={action.mutate} /> : null}
    </div>
  );
}

function VideoModal({
  video,
  onClose,
  onAction,
}: {
  video: Video;
  onClose: () => void;
  onAction: (payload: { url: string; body?: unknown }) => void;
}) {
  const detail = useQuery({
    queryKey: ["video", video.id],
    queryFn: async () => (await api.get(`/videos/${video.id}`)).data as Video,
    refetchInterval: (query) => {
      const status = query.state.data?.generation_status;
      return status === "processing" || status === "pending" ? 2500 : false;
    },
  });
  const data = detail.data || video;
  const [title, setTitle] = useState(data.title);
  const [description, setDescription] = useState(data.description || "");
  const [hashtags, setHashtags] = useState((data.hashtags || []).join(" "));
  const [scheduleAt, setScheduleAt] = useState(toLocalInputValue());
  const queryClient = useQueryClient();

  const save = async () => {
    try {
      await api.put(`/videos/${video.id}`, {
        title,
        description,
        hashtags: hashtags.split(/\s+/).filter(Boolean),
      });
      toast.success("Metadata saved");
      queryClient.invalidateQueries({ queryKey: ["videos"] });
    } catch (error) {
      toast.error(errorMessage(error));
    }
  };

  const scriptText = useMemo(() => JSON.stringify(data.script || {}, null, 2), [data.script]);

  return (
    <div className="fixed inset-0 z-40 flex items-center justify-center bg-black/70 p-4">
      <Card className="max-h-[90vh] w-full max-w-5xl overflow-y-auto">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-xl font-semibold">{data.title}</h2>
          <Button variant="ghost" onClick={onClose}>Close</Button>
        </div>
        <VideoPlayer
          streamUrl={data.stream_url}
          posterUrl={data.thumbnail_url}
          generationStatus={data.generation_status}
          publishingStatus={data.publishing_status}
          renderProgress={data.render_progress}
          stage={data.current_stage || data.active_job?.current_stage}
          progress={data.generation_progress ?? data.active_job?.progress}
          errorMessage={data.error_message || data.active_job?.error_message}
          autoRetry={data.auto_retry}
          startedAt={data.created_at}
        />
        <div className="mt-4 grid gap-3 md:grid-cols-2">
          <Input value={title} onChange={(e) => setTitle(e.target.value)} />
          <Input value={hashtags} onChange={(e) => setHashtags(e.target.value)} placeholder="#TeluguTech #Shorts" />
          <textarea className="md:col-span-2 min-h-24 rounded-xl border border-white/10 bg-navy-900 p-3 text-sm" value={description} onChange={(e) => setDescription(e.target.value)} />
        </div>
        <div className="mt-3 flex flex-wrap gap-2">
          <Button onClick={save}>Save metadata</Button>
          {data.has_video ? <a href={mediaUrl(`/api/v1/videos/${video.id}/download`)}><Button variant="secondary">Download MP4</Button></a> : null}
          {data.has_audio ? <a href={mediaUrl(`/api/v1/videos/${video.id}/download-audio`)}><Button variant="secondary">Download audio</Button></a> : null}
          {data.has_subtitles ? <a href={mediaUrl(`/api/v1/videos/${video.id}/download-srt`)}><Button variant="secondary">Download SRT</Button></a> : null}
          <Button variant="secondary" onClick={() => onAction({ url: `/videos/${video.id}/regenerate-script` })}>Regenerate script</Button>
          <Button variant="secondary" onClick={() => onAction({ url: `/videos/${video.id}/regenerate-voice` })}>Regenerate voice</Button>
          <Button variant="secondary" onClick={() => onAction({ url: `/videos/${video.id}/regenerate-animation` })}>Regenerate animation</Button>
          <Button variant="secondary" onClick={() => onAction({ url: `/videos/${video.id}/regenerate-video` })}>Regenerate complete video</Button>
          <Button variant="secondary" onClick={() => onAction({ url: `/videos/${video.id}/publish` })}>Publish now</Button>
          <Button variant="secondary" onClick={() => onAction({ url: `/videos/${video.id}/retry-upload` })}>Retry upload</Button>
          <Button
            variant="danger"
            onClick={async () => {
              if (!confirm("Delete local assets and record? The YouTube video will stay published.")) return;
              await api.delete(`/videos/${video.id}`);
              toast.success("Local assets deleted");
              onClose();
            }}
          >
            Delete local assets
          </Button>
        </div>
        <div className="mt-4 flex flex-wrap items-end gap-2">
          <Input type="datetime-local" value={scheduleAt} onChange={(e) => setScheduleAt(e.target.value)} />
          <Button
            variant="secondary"
            onClick={() => onAction({ url: `/videos/${video.id}/schedule`, body: { scheduled_publish_at: new Date(scheduleAt).toISOString() } })}
          >
            Schedule
          </Button>
        </div>
        <pre className="mt-4 max-h-64 overflow-auto rounded-xl bg-navy-950 p-3 text-xs text-slate-300">{scriptText}</pre>
      </Card>
    </div>
  );
}
