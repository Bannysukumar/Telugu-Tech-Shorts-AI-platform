import { Badge } from "./ui";
import {
  estimateRemainingSeconds,
  formatEta,
  formatFinishClock,
  friendlyError,
  GENERATION_STAGES,
  stageInfo,
} from "../utils/stages";

export type RenderProgress = {
  current_scene?: number;
  total_scenes?: number;
  rendered_frames?: number;
  total_frames?: number;
  visual_type?: string;
  current_scene_type?: string;
};

export type AutoRetryInfo = {
  attempt?: number;
  max_attempts?: number;
  reason?: string;
  heal_actions?: string[];
  next_retry_at?: string | null;
  status?: string;
};

export function GenerationProgress({
  stage,
  progress,
  generationStatus,
  renderProgress,
  errorMessage,
  autoRetry,
  startedAt,
  compact = false,
  nowMs,
}: {
  stage?: string | null;
  progress?: number | null;
  generationStatus?: string | null;
  renderProgress?: RenderProgress | null;
  errorMessage?: string | null;
  autoRetry?: AutoRetryInfo | null;
  startedAt?: string | null;
  compact?: boolean;
  nowMs?: number;
}) {
  const info = stageInfo(stage || (generationStatus === "pending" ? "PENDING" : "ANIMATION_RENDERING"));
  const pct = Math.max(0, Math.min(100, Math.round(Number(progress) || inferProgress(stage, renderProgress))));
  const remaining = Math.max(0, 100 - pct);
  const failed = generationStatus === "failed" || stage === "FAILED" || stage === "QUALITY_GATE_FAILED";
  const retrying = Boolean(autoRetry?.status === "retrying" || (autoRetry?.attempt && generationStatus === "processing"));
  const remainingSeconds = estimateRemainingSeconds(pct, startedAt, renderProgress, {
    stage: info.key,
    activityAt: startedAt,
    retrying,
  });
  const eta = formatEta(remainingSeconds);
  const finishAt = formatFinishClock(remainingSeconds, nowMs || Date.now());
  const error = failed || retrying ? friendlyError(errorMessage || autoRetry?.reason) : null;
  const done = !failed && pct >= 100;

  const pipeline = GENERATION_STAGES.filter((s) =>
    ["TOPIC_SELECTED", "SCRIPT_GENERATING", "SCRIPT_GENERATED", "METADATA_OPTIMIZED", "VOICE_GENERATED", "ANIMATION_RENDERING", "QUALITY_VALIDATION", "VIDEO_VALIDATED", "UPLOADING", "PUBLISHED"].includes(s.key)
  );

  return (
    <div className={compact ? "space-y-2" : "space-y-4"}>
      <div className="flex flex-wrap items-center gap-2">
        <Badge tone={failed ? "rose" : retrying ? "amber" : done ? "green" : "blue"}>
          {failed ? "Failed" : retrying ? "Auto-retrying" : done ? "Done" : "In progress"}
        </Badge>
        <span className="text-sm font-medium text-ink-50">{info.label}</span>
        <span className="text-xs text-ink-400">{info.detail}</span>
      </div>

      {!failed && !done ? (
        <div className="grid gap-2 sm:grid-cols-2">
          <div className="rounded-xl border border-accent-blue/25 bg-accent-blue/10 px-3 py-2">
            <p className="text-[11px] text-ink-400">Estimated time left</p>
            <p className="font-display text-lg font-semibold text-accent-blue">{eta}</p>
          </div>
          <div className="rounded-xl border border-white/10 bg-navy-900/70 px-3 py-2">
            <p className="text-[11px] text-ink-400">Should finish around</p>
            <p className="font-display text-lg font-semibold text-ink-50">{finishAt}</p>
          </div>
        </div>
      ) : null}

      <div>
        <div className="mb-1 flex items-center justify-between text-xs text-ink-400">
          <span>{pct}% complete</span>
          <span>{remaining}% remaining</span>
        </div>
        <div className="h-2.5 overflow-hidden rounded-full bg-white/10">
          <div
            className={`h-full rounded-full transition-[width] duration-500 ${failed ? "bg-accent-coral" : "bg-gradient-to-r from-sky-400 to-violet-400"}`}
            style={{ width: `${pct}%` }}
          />
        </div>
      </div>

      {!compact ? (
        <div className="grid grid-cols-4 gap-1 sm:grid-cols-8">
          {pipeline.map((step) => {
            const stepDone = info.order > step.order || pct >= 100;
            const active = info.key === step.key || (info.order === step.order && pct < 100);
            return (
              <div
                key={step.key}
                className={`rounded-lg px-1.5 py-1 text-center text-[10px] leading-tight ${
                  stepDone ? "bg-emerald-500/15 text-emerald-300" : active ? "bg-sky-500/20 text-sky-200" : "bg-white/5 text-slate-500"
                }`}
                title={step.detail}
              >
                {step.label}
              </div>
            );
          })}
        </div>
      ) : null}

      {renderProgress?.total_frames || renderProgress?.total_scenes ? (
        <p className="text-xs text-ink-400">
          {renderProgress.total_scenes
            ? `Scene ${renderProgress.current_scene || 0} of ${renderProgress.total_scenes}`
            : null}
          {renderProgress.visual_type ? ` · ${renderProgress.visual_type}` : null}
          {renderProgress.total_frames
            ? ` · Frames ${renderProgress.rendered_frames || 0}/${renderProgress.total_frames}`
            : null}
        </p>
      ) : null}

      {error ? (
        <div className={`rounded-xl border p-3 text-sm ${failed ? "border-rose-500/30 bg-rose-500/10" : "border-amber-500/30 bg-amber-500/10"}`}>
          <p className={`font-medium ${failed ? "text-rose-200" : "text-amber-200"}`}>{error.title}</p>
          <p className="mt-1 text-xs text-slate-300">{error.hint}</p>
          {autoRetry?.attempt ? (
            <p className="mt-2 text-xs text-slate-400">
              Auto-retry {autoRetry.attempt}/{autoRetry.max_attempts || 3}
              {autoRetry.heal_actions?.length ? ` · fixed: ${autoRetry.heal_actions.join(", ")}` : ""}
            </p>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}

function inferProgress(stage?: string | null, render?: RenderProgress | null) {
  if (render?.total_frames && render.rendered_frames != null) {
    return 48 + Math.round((render.rendered_frames / Math.max(1, render.total_frames)) * 27);
  }
  const map: Record<string, number> = {
    PENDING: 2,
    TOPIC_SELECTED: 8,
    SCRIPT_GENERATING: 12,
    SCRIPT_GENERATED: 22,
    METADATA_OPTIMIZED: 28,
    VOICE_GENERATED: 45,
    SCENE_PLANNING: 50,
    ANIMATION_RENDERING: 60,
    AUDIO_SYNC: 78,
    THUMBNAIL: 86,
    THUMBNAIL_GENERATED: 88,
    VIDEO_RENDERED: 90,
    QUALITY_VALIDATION: 92,
    VIDEO_VALIDATED: 95,
    UPLOADING: 97,
    SCHEDULED: 100,
    PUBLISHED: 100,
  };
  return map[(stage || "").toUpperCase()] || 10;
}
