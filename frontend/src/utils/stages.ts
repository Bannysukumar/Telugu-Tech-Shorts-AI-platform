import { formatFriendlyIst } from "./time";

export type StageInfo = {
  key: string;
  label: string;
  detail: string;
  order: number;
};

export const GENERATION_STAGES: StageInfo[] = [
  { key: "PENDING", label: "Queued", detail: "Waiting for a free worker", order: 0 },
  { key: "TOPIC_SELECTED", label: "Topic ready", detail: "Topic locked for this Short", order: 1 },
  { key: "SCRIPT_GENERATING", label: "Writing script", detail: "AI drafting Telugu narration", order: 2 },
  { key: "SCRIPT_GENERATED", label: "Script ready", detail: "Telugu narration draft saved", order: 3 },
  { key: "METADATA_OPTIMIZED", label: "Viral packaging", detail: "Title, description, hashtags for likes", order: 4 },
  { key: "VOICE_GENERATED", label: "Creating voice", detail: "Telugu TTS audio", order: 5 },
  { key: "SCENE_PLANNING", label: "Planning scenes", detail: "Building visual timeline", order: 5 },
  { key: "ANIMATION_RENDERING", label: "Rendering video", detail: "Drawing frames + motion", order: 6 },
  { key: "AUDIO_SYNC", label: "Syncing audio", detail: "Matching voice to visuals", order: 7 },
  { key: "THUMBNAIL", label: "Thumbnail", detail: "Creating cover image", order: 8 },
  { key: "THUMBNAIL_GENERATED", label: "Thumbnail ready", detail: "Cover image saved", order: 8 },
  { key: "VIDEO_RENDERED", label: "Video file ready", detail: "MP4 written to disk", order: 9 },
  { key: "QUALITY_VALIDATION", label: "Quality check", detail: "Validating frames & audio", order: 10 },
  { key: "VIDEO_VALIDATED", label: "Passed checks", detail: "Ready to publish", order: 11 },
  { key: "UPLOADING", label: "Uploading", detail: "Sending to YouTube", order: 12 },
  { key: "SCHEDULED", label: "Scheduled", detail: "Waiting for publish time", order: 13 },
  { key: "PUBLISHED", label: "Published", detail: "Live on YouTube", order: 14 },
  { key: "QUALITY_GATE_FAILED", label: "Quality failed", detail: "Did not pass quality gate", order: 10 },
  { key: "FAILED", label: "Failed", detail: "Needs attention or auto-retry", order: 15 },
];

const STAGE_MAP = Object.fromEntries(GENERATION_STAGES.map((s) => [s.key, s]));

export function stageInfo(stage?: string | null): StageInfo {
  if (!stage) return GENERATION_STAGES[0];
  const key = stage.toUpperCase();
  return STAGE_MAP[key] || { key, label: humanize(stage), detail: "In progress", order: 5 };
}

export function humanize(value?: string | null) {
  if (!value) return "Unknown";
  return value
    .replace(/_/g, " ")
    .toLowerCase()
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

export function friendlyError(message?: string | null): { title: string; hint: string; autoFixable: boolean } {
  const text = (message || "Something went wrong").trim();
  const lower = text.toLowerCase();

  if (lower.includes("quality gate")) {
    return {
      title: "Video quality was too low",
      hint: "The system will regenerate with a fresh visual pass. No action needed unless retries run out.",
      autoFixable: true,
    };
  }
  if (lower.includes("oauth") || lower.includes("token") || lower.includes("unauthorized") || lower.includes("401")) {
    return {
      title: "YouTube login expired",
      hint: "Open YouTube Channel and reconnect the account, then retry upload.",
      autoFixable: false,
    };
  }
  if (lower.includes("quota")) {
    return {
      title: "YouTube daily quota used up",
      hint: "Publishing pauses until quota resets. Generation can continue locally.",
      autoFixable: false,
    };
  }
  if (lower.includes("telugu validation") || lower.includes("script failed")) {
    return {
      title: "Script language check failed",
      hint: "Auto-retry will rewrite the Telugu script.",
      autoFixable: true,
    };
  }
  if (lower.includes("render") || lower.includes("ffmpeg") || lower.includes("silent render")) {
    return {
      title: "Video rendering crashed",
      hint: "Partial files are cleared and the render is retried automatically.",
      autoFixable: true,
    };
  }
  if (lower.includes("timeout") || lower.includes("timed out") || lower.includes("connection") || lower.includes("temporarily")) {
    return {
      title: "Temporary network / timeout issue",
      hint: "The worker will wait briefly and try again.",
      autoFixable: true,
    };
  }
  if (lower.includes("ollama") || lower.includes("model") || lower.includes("llm")) {
    return {
      title: "AI model was busy or unavailable",
      hint: "Retry will wait for Ollama and regenerate the script.",
      autoFixable: true,
    };
  }
  if (lower.includes("conflict") || lower.includes("already")) {
    return {
      title: "A job is already running for this video",
      hint: "Wait for the current job to finish, or open Processing to watch progress.",
      autoFixable: false,
    };
  }
  return {
    title: text.slice(0, 120),
    hint: "The system retries automatically when the error looks temporary.",
    autoFixable: true,
  };
}

/** Stage baselines after speed fixes (script+voice+render ~4–8 min typical). */
const STAGE_ETA_SECONDS: Record<string, number> = {
  PENDING: 420,
  TOPIC_SELECTED: 360,
  SCRIPT_GENERATING: 240,
  SCRIPT_GENERATED: 300,
  METADATA_OPTIMIZED: 280,
  VOICE_GENERATED: 240,
  SCENE_PLANNING: 200,
  ANIMATION_RENDERING: 180,
  AUDIO_SYNC: 60,
  THUMBNAIL: 45,
  THUMBNAIL_GENERATED: 40,
  VIDEO_RENDERED: 30,
  QUALITY_VALIDATION: 25,
  VIDEO_VALIDATED: 20,
  UPLOADING: 45,
  SCHEDULED: 0,
  PUBLISHED: 0,
};

const MAX_ETA_SECONDS = 20 * 60;

export function estimateRemainingSeconds(
  progress?: number | null,
  startedAt?: string | null,
  render?: { rendered_frames?: number; total_frames?: number } | null,
  options?: { stage?: string | null; activityAt?: string | null; retrying?: boolean }
) {
  const pct = Math.max(1, Math.min(99, Number(progress) || 0));
  const stageKey = String(options?.stage || "").toUpperCase();
  const stageBaseline = STAGE_ETA_SECONDS[stageKey] ?? Math.round(((100 - pct) / 100) * 8 * 60);

  if (options?.retrying) {
    return Math.min(MAX_ETA_SECONDS, Math.max(90, stageBaseline));
  }

  // Frame-based estimate during animation is usually the most accurate.
  if (render?.total_frames && render.rendered_frames != null && render.rendered_frames > 5) {
    const framePct = render.rendered_frames / Math.max(1, render.total_frames);
    if (framePct > 0.02 && framePct < 0.99) {
      const renderStarted = options?.activityAt || startedAt;
      const renderElapsed = renderStarted ? (Date.now() - new Date(renderStarted).getTime()) / 1000 : 0;
      if (renderElapsed > 8) {
        const total = renderElapsed / framePct;
        const remainingRender = Math.max(5, total - renderElapsed);
        const postBuffer = Math.round((1 - framePct) * 40);
        return Math.min(MAX_ETA_SECONDS, Math.max(10, Math.round(remainingRender + postBuffer)));
      }
    }
  }

  // Early stages: do NOT extrapolate from wall-clock (stuck 8% for hours → fake 6h ETA).
  if (pct < 45 || !startedAt) {
    return Math.min(MAX_ETA_SECONDS, Math.max(30, stageBaseline));
  }

  const activityAt = options?.activityAt || startedAt;
  const elapsed = activityAt ? (Date.now() - new Date(activityAt).getTime()) / 1000 : 0;
  // Stall: progress frozen while job claims to be running — show stage baseline, not hours.
  const sinceCreate = startedAt ? (Date.now() - new Date(startedAt).getTime()) / 1000 : 0;
  if (sinceCreate > 15 * 60 && pct < 50) {
    return Math.min(MAX_ETA_SECONDS, Math.max(60, stageBaseline));
  }

  if (elapsed < 8) {
    return Math.min(MAX_ETA_SECONDS, Math.max(30, stageBaseline));
  }

  const total = elapsed / (pct / 100);
  const extrapolated = Math.max(5, Math.round(total - elapsed));
  return Math.min(MAX_ETA_SECONDS, Math.max(30, Math.min(extrapolated, stageBaseline * 2)));
}

export function formatEta(seconds: number) {
  if (seconds < 60) return `~${Math.max(1, seconds)}s left`;
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  if (mins >= 60) {
    const hours = Math.floor(mins / 60);
    const rem = mins % 60;
    return `~${hours}h ${rem}m left`;
  }
  return mins >= 10 ? `~${mins} min left` : `~${mins}m ${secs.toString().padStart(2, "0")}s left`;
}

export function formatFinishClock(seconds: number, now = Date.now()) {
  const finish = new Date(now + Math.max(0, seconds) * 1000);
  return formatFriendlyIst(finish, new Date(now));
}

export function recommendedRetryAction(stage?: string | null, error?: string | null): "regenerate-video" | "regenerate-script" | "regenerate-voice" | "regenerate-animation" | "retry-upload" {
  const lower = `${stage || ""} ${error || ""}`.toLowerCase();
  if (lower.includes("upload") || lower.includes("youtube") || lower.includes("oauth") || lower.includes("quota")) {
    return "retry-upload";
  }
  if (lower.includes("voice") || lower.includes("tts") || lower.includes("audio")) return "regenerate-voice";
  if (lower.includes("script") || lower.includes("telugu")) return "regenerate-script";
  if (lower.includes("animation") || lower.includes("render") || lower.includes("quality")) return "regenerate-animation";
  return "regenerate-video";
}
