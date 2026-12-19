import { useEffect, useRef, useState } from "react";
import { mediaUrl } from "../services/api";
import { Badge, Button } from "./ui";

export function VideoPlayer({
  streamUrl,
  posterUrl,
  generationStatus,
  publishingStatus,
  renderProgress,
}: {
  streamUrl?: string | null;
  posterUrl?: string | null;
  generationStatus?: string;
  publishingStatus?: string;
  renderProgress?: {
    current_scene?: number;
    total_scenes?: number;
    rendered_frames?: number;
    total_frames?: number;
    visual_type?: string;
  } | null;
}) {
  const ref = useRef<HTMLVideoElement>(null);
  const [error, setError] = useState<string | null>(null);
  const [speed, setSpeed] = useState(1);
  const processing = generationStatus === "pending" || generationStatus === "processing";

  useEffect(() => {
    if (ref.current) ref.current.playbackRate = speed;
  }, [speed]);

  if (processing) {
    return (
      <div className="rounded-xl border border-amber-500/30 bg-navy-900 p-6 text-center">
        <Badge tone="amber">{generationStatus}</Badge>
        <p className="mt-3 text-sm text-slate-300">Video is still rendering. Preview unlocks when generation completes.</p>
        {renderProgress ? (
          <p className="mt-2 text-xs text-slate-400">
            Scene {renderProgress.current_scene || 0}/{renderProgress.total_scenes || "?"}
            {renderProgress.visual_type ? ` · ${renderProgress.visual_type}` : ""}
            {renderProgress.total_frames
              ? ` · frames ${renderProgress.rendered_frames || 0}/${renderProgress.total_frames}`
              : ""}
          </p>
        ) : null}
      </div>
    );
  }

  if (!streamUrl) {
    return <p className="text-sm text-slate-400">Video file unavailable.</p>;
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-2">
        <Badge tone={generationStatus === "completed" ? "green" : "slate"}>{generationStatus}</Badge>
        <Badge tone={publishingStatus === "published" ? "green" : "slate"}>{publishingStatus}</Badge>
      </div>
      <video
        ref={ref}
        className="mx-auto max-h-[720px] w-auto rounded-xl bg-black object-contain"
        controls
        playsInline
        preload="metadata"
        poster={posterUrl ? mediaUrl(posterUrl) : undefined}
        src={mediaUrl(streamUrl)}
        onError={() => setError("Failed to load video stream. Check auth token and file path.")}
      />
      {error ? <p className="text-sm text-rose-300">{error}</p> : null}
      <div className="flex flex-wrap gap-2">
        {[0.75, 1, 1.25, 1.5].map((rate) => (
          <Button key={rate} variant={speed === rate ? "primary" : "secondary"} onClick={() => setSpeed(rate)}>
            {rate}x
          </Button>
        ))}
      </div>
    </div>
  );
}
