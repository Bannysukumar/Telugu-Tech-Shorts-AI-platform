import { useEffect, useRef, useState } from "react";
import { mediaUrl } from "../services/api";
import { Badge, Button } from "./ui";
import { GenerationProgress, type AutoRetryInfo, type RenderProgress } from "./GenerationProgress";

export function VideoPlayer({
  streamUrl,
  posterUrl,
  generationStatus,
  publishingStatus,
  renderProgress,
  stage,
  progress,
  errorMessage,
  autoRetry,
  startedAt,
}: {
  streamUrl?: string | null;
  posterUrl?: string | null;
  generationStatus?: string;
  publishingStatus?: string;
  renderProgress?: RenderProgress | null;
  stage?: string | null;
  progress?: number | null;
  errorMessage?: string | null;
  autoRetry?: AutoRetryInfo | null;
  startedAt?: string | null;
}) {
  const ref = useRef<HTMLVideoElement>(null);
  const [error, setError] = useState<string | null>(null);
  const [speed, setSpeed] = useState(1);
  const processing = generationStatus === "pending" || generationStatus === "processing";

  useEffect(() => {
    if (ref.current) ref.current.playbackRate = speed;
  }, [speed]);

  if (processing || generationStatus === "failed") {
    return (
      <div className="rounded-xl border border-white/10 bg-navy-900 p-5">
        <GenerationProgress
          stage={stage}
          progress={progress}
          generationStatus={generationStatus}
          renderProgress={renderProgress}
          errorMessage={errorMessage}
          autoRetry={autoRetry}
          startedAt={startedAt}
        />
        <p className="mt-3 text-xs text-slate-500">
          {generationStatus === "failed"
            ? "Fix the issue below or use Fix & Retry on the Failed page."
            : "Preview unlocks automatically when generation finishes."}
        </p>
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
