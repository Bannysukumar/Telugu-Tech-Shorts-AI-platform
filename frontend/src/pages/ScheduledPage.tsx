import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { CalendarClock, Clock3, ExternalLink, Send, X } from "lucide-react";
import { api, errorMessage, mediaUrl } from "../services/api";
import { Badge, Button, Card, EmptyState, ErrorState, Input, PageHeader, Select, Skeleton, statusTone } from "../components/ui";
import {
  formatClock12,
  formatFriendlyIst,
  fromSchedule12Parts,
  partOfDay,
  toSchedule12Parts,
  type Schedule12Parts,
} from "../utils/time";
import type { Video } from "../types";

const HOURS = Array.from({ length: 12 }, (_, i) => i + 1);
const MINUTES = [0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55];

export function ScheduledPage() {
  const queryClient = useQueryClient();
  const videos = useQuery({
    queryKey: ["scheduled"],
    queryFn: async () =>
      (await api.get("/videos", { params: { publishing_status: "scheduled", page_size: 50 } })).data.items as Video[],
    refetchInterval: 30_000,
  });
  const youtube = useQuery({
    queryKey: ["youtube"],
    queryFn: async () => (await api.get("/youtube/status")).data as { connected?: boolean; configured?: boolean; channel?: { channel_name?: string } | null },
    refetchInterval: 60_000,
  });

  const items = videos.data || [];
  const ytConnected = Boolean(youtube.data?.connected);
  const blockedCount = items.filter((v) => !v.youtube_video_id).length;

  return (
    <div>
      <PageHeader
        title="Scheduled"
        subtitle="Upcoming Shorts ready to go live. Times are shown in 12-hour IST — edit, publish early, or cancel."
        actions={
          items.length ? (
            <Badge tone="amber">
              {items.length} queued
            </Badge>
          ) : null
        }
      />

      {!youtube.isLoading && youtube.data && !ytConnected ? (
        <Card className="mb-4 border-amber-500/30 bg-amber-500/10">
          <p className="font-display text-base font-semibold text-amber-100">Not publishing — YouTube channel is not connected</p>
          <p className="mt-1 text-sm text-ink-300">
            {blockedCount ? `${blockedCount} Short${blockedCount === 1 ? "" : "s"} ` : "Videos "}
            are booked locally, but nothing can reach YouTube until you connect the channel.
            After you connect, uploads retry automatically.
          </p>
          <div className="mt-3">
            <Link to="/youtube">
              <Button>Connect YouTube</Button>
            </Link>
          </div>
        </Card>
      ) : null}

      {ytConnected && blockedCount ? (
        <Card className="mb-4 border-accent-blue/30 bg-accent-blue/10">
          <p className="text-sm text-ink-200">
            Channel connected{youtube.data?.channel?.channel_name ? ` as ${youtube.data.channel.channel_name}` : ""}.
            {" "}{blockedCount} Short{blockedCount === 1 ? "" : "s"} still waiting to upload — the scheduler will flush them shortly.
          </p>
        </Card>
      ) : null}

      {videos.isLoading ? (
        <div className="space-y-3">
          <Skeleton className="h-36" />
          <Skeleton className="h-36" />
        </div>
      ) : null}

      {videos.isError ? <ErrorState message={errorMessage(videos.error)} /> : null}

      {!videos.isLoading && !videos.isError && !items.length ? (
        <EmptyState title="Nothing scheduled" body="When a Short is queued for YouTube, it will show up here with its go-live time." />
      ) : null}

      <div className="space-y-4">
        {items.map((video) => (
          <ScheduledCard
            key={video.id}
            video={video}
            youtubeConnected={ytConnected}
            onChanged={() => queryClient.invalidateQueries({ queryKey: ["scheduled"] })}
          />
        ))}
      </div>
    </div>
  );
}

function ScheduledCard({
  video,
  youtubeConnected,
  onChanged,
}: {
  video: Video;
  youtubeConnected: boolean;
  onChanged: () => void;
}) {
  const [parts, setParts] = useState<Schedule12Parts>(() => toSchedule12Parts(video.scheduled_publish_at));
  const [busy, setBusy] = useState<"save" | "publish" | "cancel" | null>(null);

  const preview = useMemo(() => {
    const when = fromSchedule12Parts(parts);
    let hour24 = parts.hour12 % 12;
    if (parts.ampm === "pm") hour24 += 12;
    return {
      when,
      clock: formatClock12(hour24, parts.minute),
      period: partOfDay(hour24),
    };
  }, [parts]);

  const update = (patch: Partial<Schedule12Parts>) => setParts((prev) => ({ ...prev, ...patch }));

  const saveTime = async () => {
    setBusy("save");
    try {
      await api.post(`/videos/${video.id}/schedule`, {
        scheduled_publish_at: fromSchedule12Parts(parts).toISOString(),
      });
      toast.success(`Updated — goes live ${preview.clock}`);
      onChanged();
    } catch (error) {
      toast.error(errorMessage(error));
    } finally {
      setBusy(null);
    }
  };

  const publishNow = async () => {
    setBusy("publish");
    try {
      await api.post(`/videos/${video.id}/publish`);
      toast.success("Publish queued");
      onChanged();
    } catch (error) {
      toast.error(errorMessage(error));
    } finally {
      setBusy(null);
    }
  };

  const cancel = async () => {
    setBusy("cancel");
    try {
      await api.post(`/videos/${video.id}/cancel-schedule`);
      toast.success("Schedule cancelled");
      onChanged();
    } catch (error) {
      toast.error(errorMessage(error));
    } finally {
      setBusy(null);
    }
  };

  return (
    <Card className="overflow-hidden p-0">
      <div className="flex flex-col gap-0 lg:flex-row">
        {/* Media + title */}
        <div className="flex min-w-0 flex-1 gap-4 p-4 sm:p-5">
          <div className="shrink-0 overflow-hidden rounded-xl border border-white/10 bg-navy-950">
            {video.thumbnail_url ? (
              <img src={mediaUrl(video.thumbnail_url)} alt="" className="h-[7.5rem] w-[4.25rem] object-cover" />
            ) : (
              <div className="flex h-[7.5rem] w-[4.25rem] items-center justify-center text-[10px] text-ink-500">No thumb</div>
            )}
          </div>

          <div className="min-w-0 flex-1">
            <div className="mb-2 flex flex-wrap items-center gap-2">
              <Badge tone={statusTone(video.publishing_status)}>{video.publishing_status || "scheduled"}</Badge>
              <Badge tone="blue">{preview.period}</Badge>
              {!video.youtube_video_id ? (
                <Badge tone={youtubeConnected ? "blue" : "amber"}>
                  {youtubeConnected ? "Upload pending" : "Blocked — no YouTube"}
                </Badge>
              ) : (
                <Badge tone="green">On YouTube</Badge>
              )}
            </div>
            <h3 className="font-display text-base font-semibold leading-snug text-ink-50 line-clamp-2 sm:text-lg">
              {video.title || "Untitled Short"}
            </h3>
            <p className="mt-2 flex flex-wrap items-center gap-x-2 gap-y-1 text-sm text-ink-300">
              <CalendarClock size={14} className="shrink-0 text-accent-blue" />
              <span>Goes live {formatFriendlyIst(video.scheduled_publish_at)}</span>
            </p>
            {!video.youtube_video_id && !youtubeConnected ? (
              <p className="mt-2 text-xs text-amber-200/90">
                Local schedule only. Connect YouTube to upload this Short.
              </p>
            ) : null}
            {video.error_message ? (
              <p className="mt-2 text-xs text-rose-200/90 line-clamp-2">{video.error_message}</p>
            ) : null}
            {video.category ? <p className="mt-1 text-xs text-ink-500">{video.category}</p> : null}
            <Link
              to={`/videos/${video.id}`}
              className="mt-3 inline-flex items-center gap-1 text-xs font-medium text-accent-blue hover:underline"
            >
              Open video <ExternalLink size={12} />
            </Link>
          </div>
        </div>

        {/* 12-hour editor + actions */}
        <div className="flex flex-col justify-between gap-4 border-t border-white/10 bg-navy-900/40 p-4 sm:p-5 lg:w-[22rem] lg:shrink-0 lg:border-l lg:border-t-0">
          <div>
            <p className="mb-2 flex items-center gap-1.5 text-xs font-medium uppercase tracking-wide text-ink-400">
              <Clock3 size={12} /> Publish time (IST · 12-hour)
            </p>

            <div className="grid grid-cols-2 gap-2">
              <label className="col-span-2 block">
                <span className="mb-1 block text-[11px] text-ink-500">Date</span>
                <Input
                  type="date"
                  value={parts.date}
                  onChange={(e) => update({ date: e.target.value })}
                  className="py-2"
                />
              </label>

              <label className="block">
                <span className="mb-1 block text-[11px] text-ink-500">Hour</span>
                <Select
                  value={parts.hour12}
                  onChange={(e) => update({ hour12: Number(e.target.value) })}
                  className="py-2"
                >
                  {HOURS.map((h) => (
                    <option key={h} value={h}>
                      {h}
                    </option>
                  ))}
                </Select>
              </label>

              <label className="block">
                <span className="mb-1 block text-[11px] text-ink-500">Minute</span>
                <Select
                  value={parts.minute}
                  onChange={(e) => update({ minute: Number(e.target.value) })}
                  className="py-2"
                >
                  {(MINUTES.includes(parts.minute) ? MINUTES : [...MINUTES, parts.minute].sort((a, b) => a - b)).map((m) => (
                    <option key={m} value={m}>
                      {String(m).padStart(2, "0")}
                    </option>
                  ))}
                </Select>
              </label>
            </div>

            <div className="mt-2 flex gap-1 rounded-xl border border-white/10 bg-navy-950/60 p-1">
              {(["am", "pm"] as const).map((period) => (
                <button
                  key={period}
                  type="button"
                  onClick={() => update({ ampm: period })}
                  className={`flex-1 rounded-lg py-2 text-sm font-semibold uppercase transition ${
                    parts.ampm === period
                      ? "bg-accent-blue text-navy-950"
                      : "text-ink-300 hover:bg-white/5"
                  }`}
                >
                  {period}
                </button>
              ))}
            </div>

            <p className="mt-2 text-xs text-ink-400">
              Preview: <span className="font-medium text-ink-200">{preview.clock}</span>
              {" · "}
              {preview.period}
            </p>
          </div>

          <div className="flex flex-col gap-2">
            <Button variant="primary" disabled={!!busy} onClick={saveTime} className="w-full">
              {busy === "save" ? "Saving…" : "Save new time"}
            </Button>
            <div className="grid grid-cols-2 gap-2">
              <Button variant="secondary" disabled={!!busy} onClick={publishNow}>
                <Send size={14} />
                {busy === "publish" ? "…" : "Publish now"}
              </Button>
              <Button variant="danger" disabled={!!busy} onClick={cancel}>
                <X size={14} />
                {busy === "cancel" ? "…" : "Cancel"}
              </Button>
            </div>
          </div>
        </div>
      </div>
    </Card>
  );
}
