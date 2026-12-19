import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, errorMessage, mediaUrl } from "../services/api";
import { Button, Card, EmptyState, Input, PageHeader } from "../components/ui";
import { countdown, formatIst, toLocalInputValue } from "../utils/time";
import type { Video } from "../types";
import { useState } from "react";

export function ScheduledPage() {
  const queryClient = useQueryClient();
  const videos = useQuery({
    queryKey: ["scheduled"],
    queryFn: async () => (await api.get("/videos", { params: { publishing_status: "scheduled", page_size: 50 } })).data.items as Video[],
  });

  return (
    <div>
      <PageHeader title="Scheduled Videos" subtitle="Change publish times, cancel, preview, or publish immediately." />
      {!videos.data?.length ? <EmptyState title="Nothing scheduled" body="Schedule a generated video to see it here." /> : null}
      <div className="space-y-3">
        {(videos.data || []).map((video) => (
          <ScheduledRow key={video.id} video={video} onChanged={() => queryClient.invalidateQueries({ queryKey: ["scheduled"] })} />
        ))}
      </div>
    </div>
  );
}

function ScheduledRow({ video, onChanged }: { video: Video; onChanged: () => void }) {
  const [when, setWhen] = useState(toLocalInputValue(video.scheduled_publish_at ? new Date(video.scheduled_publish_at) : undefined));
  return (
    <Card className="flex flex-col gap-3 md:flex-row md:items-center">
      {video.thumbnail_url ? <img src={mediaUrl(video.thumbnail_url)} alt="" className="h-24 w-14 rounded object-cover" /> : <div className="h-24 w-14 rounded bg-navy-900" />}
      <div className="flex-1">
        <p className="font-medium">{video.title}</p>
        <p className="text-sm text-slate-400">{formatIst(video.scheduled_publish_at)} · {countdown(video.scheduled_publish_at)} · {video.publishing_status}</p>
      </div>
      <Input type="datetime-local" value={when} onChange={(e) => setWhen(e.target.value)} />
      <Button variant="secondary" onClick={async () => {
        try {
          await api.post(`/videos/${video.id}/schedule`, { scheduled_publish_at: new Date(when).toISOString() });
          toast.success("Schedule updated");
          onChanged();
        } catch (error) {
          toast.error(errorMessage(error));
        }
      }}>Change time</Button>
      <Button variant="secondary" onClick={async () => { await api.post(`/videos/${video.id}/publish`); toast.success("Publish queued"); }}>Publish now</Button>
      <Button variant="danger" onClick={async () => { await api.post(`/videos/${video.id}/cancel-schedule`); toast.success("Cancelled"); onChanged(); }}>Cancel</Button>
    </Card>
  );
}
