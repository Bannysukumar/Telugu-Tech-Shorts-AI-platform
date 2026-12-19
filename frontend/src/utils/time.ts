const IST = "Asia/Kolkata";

function istParts(date: Date) {
  const parts = new Intl.DateTimeFormat("en-IN", {
    timeZone: IST,
    year: "numeric",
    month: "short",
    day: "numeric",
    weekday: "short",
    hour: "numeric",
    minute: "2-digit",
    hour12: false,
  }).formatToParts(date);
  const get = (type: Intl.DateTimeFormatPartTypes) => parts.find((p) => p.type === type)?.value || "";
  const hour = Number(get("hour"));
  const minute = Number(get("minute"));
  return {
    year: Number(get("year")),
    month: get("month"),
    day: Number(get("day")),
    weekday: get("weekday"),
    hour: Number.isFinite(hour) ? hour : 0,
    minute: Number.isFinite(minute) ? minute : 0,
  };
}

function istDayKey(date: Date) {
  const p = istParts(date);
  return `${p.year}-${p.month}-${p.day}`;
}

/** Morning / Afternoon / Evening / Night from IST hour. */
export function partOfDay(hour: number): "Morning" | "Afternoon" | "Evening" | "Night" {
  if (hour >= 5 && hour < 12) return "Morning";
  if (hour >= 12 && hour < 17) return "Afternoon";
  if (hour >= 17 && hour < 21) return "Evening";
  return "Night";
}

export function slotPartOfDay(hhmm?: string | null): string {
  if (!hhmm) return "—";
  const [h] = String(hhmm).split(":").map(Number);
  if (!Number.isFinite(h)) return String(hhmm);
  return partOfDay(h);
}

export function formatSlotFriendly(hhmm?: string | null): string {
  if (!hhmm) return "—";
  const [h, m] = String(hhmm).split(":").map(Number);
  if (!Number.isFinite(h)) return String(hhmm);
  const period = partOfDay(h);
  const mins = Number.isFinite(m) ? m : 0;
  const ampm = h >= 12 ? "pm" : "am";
  const hour12 = ((h + 11) % 12) + 1;
  const clock = mins ? `${hour12}:${String(mins).padStart(2, "0")}${ampm}` : `${hour12}${ampm}`;
  return `${period} (~${clock})`;
}

export function dayRelativeLabel(value: Date, now = new Date()): "Today" | "Tomorrow" | "Yesterday" | string {
  const target = istDayKey(value);
  const today = istDayKey(now);
  const tomorrow = istDayKey(new Date(now.getTime() + 24 * 60 * 60 * 1000));
  const yesterday = istDayKey(new Date(now.getTime() - 24 * 60 * 60 * 1000));
  if (target === today) return "Today";
  if (target === tomorrow) return "Tomorrow";
  if (target === yesterday) return "Yesterday";
  const p = istParts(value);
  return `${p.weekday}, ${p.day} ${p.month}`;
}

/** Compact remaining / ago style: 12 hrs, 45 min, 2 days */
export function formatRelativeDuration(ms: number, { future = true }: { future?: boolean } = {}) {
  const abs = Math.abs(ms);
  const suffix = future ? (ms >= 0 ? "left" : "ago") : ms >= 0 ? "" : "ago";
  const mins = Math.round(abs / 60_000);
  if (mins < 1) return future ? "now" : "just now";
  if (mins < 60) return `${mins} min${suffix ? ` ${suffix}` : ""}`.trim();
  const hours = Math.round(mins / 60);
  if (hours < 48) return `${hours} hrs${suffix ? ` ${suffix}` : ""}`.trim();
  const days = Math.round(hours / 24);
  return `${days} day${days === 1 ? "" : "s"}${suffix ? ` ${suffix}` : ""}`.trim();
}

/**
 * Human publish/start time for the whole studio:
 * "Tomorrow · Afternoon · 12 hrs left"
 */
export function formatFriendlyIst(value?: string | Date | null, now = new Date()) {
  if (!value) return "—";
  const date = value instanceof Date ? value : new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  const parts = istParts(date);
  const day = dayRelativeLabel(date, now);
  const period = partOfDay(parts.hour);
  const diff = date.getTime() - now.getTime();
  const relative = formatRelativeDuration(diff);
  return `${day} · ${period} · ${relative}`;
}

/** Default display used across the website. */
export function formatIst(value?: string | null) {
  return formatFriendlyIst(value);
}

export function countdown(value?: string | null) {
  if (!value) return "—";
  const diff = new Date(value).getTime() - Date.now();
  if (diff <= 0) return "Due now";
  return formatRelativeDuration(diff, { future: true });
}

export function formatDuration(seconds?: number | null) {
  if (!seconds && seconds !== 0) return "—";
  const mins = Math.floor(seconds / 60);
  const secs = Math.round(seconds % 60);
  return `${mins}:${secs.toString().padStart(2, "0")}`;
}

export function toLocalInputValue(date = new Date(Date.now() + 60 * 60 * 1000)) {
  const pad = (n: number) => n.toString().padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}
