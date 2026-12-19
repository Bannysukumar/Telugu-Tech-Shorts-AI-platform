import { useEffect, useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, errorMessage } from "../../services/api";
import { Badge, Button, Card, Input, PageHeader, Skeleton } from "../../components/ui";
import { formatSlotFriendly } from "../../utils/time";

type FormState = {
  autonomous_enabled: boolean;
  daily_video_count: number;
  research_frequency_minutes: number;
  publish_safety_buffer_minutes: number;
  generate_lead_minutes: number;
  quality_threshold: number;
  backup_ready_target: number;
  manual_approval_mode: boolean;
  auto_approve_topics: boolean;
  publishing_optimization_enabled: boolean;
  enable_subtitles: boolean;
  publish_times: string;
};

const DEFAULTS: FormState = {
  autonomous_enabled: true,
  daily_video_count: 3,
  research_frequency_minutes: 360,
  publish_safety_buffer_minutes: 30,
  generate_lead_minutes: 240,
  quality_threshold: 65,
  backup_ready_target: 1,
  manual_approval_mode: false,
  auto_approve_topics: true,
  publishing_optimization_enabled: true,
  enable_subtitles: true,
  publish_times: "08:00,14:00,20:00",
};

function Toggle({
  checked,
  onChange,
  title,
  help,
  danger,
}: {
  checked: boolean;
  onChange: (value: boolean) => void;
  title: string;
  help: string;
  danger?: boolean;
}) {
  return (
    <label className={`flex cursor-pointer items-start gap-3 rounded-xl border p-4 ${checked ? "border-sky-500/40 bg-sky-500/10" : "border-white/10 bg-navy-900/60"}`}>
      <input
        type="checkbox"
        className="mt-1 h-4 w-4 accent-sky-400"
        checked={checked}
        onChange={(e) => onChange(e.target.checked)}
      />
      <span>
        <span className={`block text-sm font-medium ${danger && checked ? "text-amber-200" : "text-slate-100"}`}>{title}</span>
        <span className="mt-1 block text-xs leading-relaxed text-slate-400">{help}</span>
      </span>
    </label>
  );
}

function Field({
  label,
  help,
  children,
}: {
  label: string;
  help: string;
  children: ReactNode;
}) {
  return (
    <label className="block space-y-1.5 text-sm">
      <span className="font-medium text-slate-200">{label}</span>
      <span className="block text-xs text-slate-400">{help}</span>
      {children}
    </label>
  );
}

export function AutomationControlsPage() {
  const queryClient = useQueryClient();
  const controls = useQuery({
    queryKey: ["growth-controls"],
    queryFn: async () => (await api.get("/growth/controls")).data,
  });
  const processing = useQuery({
    queryKey: ["processing-videos"],
    queryFn: async () => (await api.get("/videos", { params: { page_size: 20, generation_status: "pending,processing" } })).data,
    refetchInterval: 5000,
  });
  const [form, setForm] = useState<FormState>(DEFAULTS);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!controls.data) return;
    setForm({
      autonomous_enabled: !!controls.data.autonomous_enabled,
      daily_video_count: controls.data.daily_video_count || 3,
      research_frequency_minutes: controls.data.research_frequency_minutes || 360,
      publish_safety_buffer_minutes: controls.data.publish_safety_buffer_minutes || 30,
      generate_lead_minutes: controls.data.generate_lead_minutes || 240,
      quality_threshold: controls.data.quality_threshold || 70,
      backup_ready_target: controls.data.backup_ready_target || 1,
      manual_approval_mode: !!controls.data.manual_approval_mode,
      auto_approve_topics: !!controls.data.auto_approve_topics,
      publishing_optimization_enabled: !!controls.data.publishing_optimization_enabled,
      enable_subtitles: !!controls.data.enable_subtitles,
      publish_times: Array.isArray(controls.data.publish_times)
        ? controls.data.publish_times.join(",")
        : String(controls.data.publish_times || "08:00,14:00,20:00"),
    });
  }, [controls.data]);

  if (controls.isLoading) return <Skeleton className="h-64 w-full" />;

  const activeCount = processing.data?.total ?? processing.data?.items?.length ?? 0;
  const generateLead = form.generate_lead_minutes;
  const generateLeadHours = Math.round((generateLead / 60) * 10) / 10;
  const slots = form.publish_times
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);

  return (
    <div className="space-y-4">
      <PageHeader
        title="Automation Controls"
        subtitle="Simple switches for the auto channel. You usually leave these as-is."
      />

      <Card className="border-sky-500/20 bg-gradient-to-br from-sky-500/10 to-transparent">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-sm text-slate-400">System status</p>
            <p className="mt-1 text-xl font-semibold">
              {form.autonomous_enabled && !form.manual_approval_mode
                ? "Fully automatic — no manual work needed"
                : form.manual_approval_mode
                  ? "Manual approval is ON — you must approve topics"
                  : "Autonomous mode is paused"}
            </p>
            <p className="mt-1 text-sm text-slate-400">
              {form.daily_video_count} Shorts/day ·{" "}
              {slots.map((s) => formatSlotFriendly(s)).join(" · ") || "—"} · auto-starts ~{generateLeadHours} hrs before each slot
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Badge tone={form.autonomous_enabled ? "green" : "rose"}>{form.autonomous_enabled ? "Auto ON" : "Auto OFF"}</Badge>
            <Badge tone={activeCount ? "amber" : "slate"}>{activeCount} generating now</Badge>
            <Link to="/processing">
              <Button variant="secondary">Watch live progress</Button>
            </Link>
          </div>
        </div>
      </Card>

      <div className="grid gap-4 xl:grid-cols-2">
        <Card className="space-y-3">
          <h2 className="font-medium">Main switches</h2>
          <Toggle
            checked={form.autonomous_enabled}
            onChange={(v) => setForm((prev) => ({ ...prev, autonomous_enabled: v }))}
            title="Run automatically"
            help="Discovers topics, generates videos, and publishes on schedule without you clicking anything."
          />
          <Toggle
            checked={form.manual_approval_mode}
            onChange={(v) => setForm((prev) => ({ ...prev, manual_approval_mode: v }))}
            title="Ask me before using new topics"
            help="Turn this ON only if you want to approve every discovered topic yourself."
            danger
          />
          <Toggle
            checked={form.auto_approve_topics}
            onChange={(v) => setForm((prev) => ({ ...prev, auto_approve_topics: v }))}
            title="Auto-approve good topics"
            help="Recommended. High-scoring topics go straight into the generation queue."
          />
          <Toggle
            checked={form.publishing_optimization_enabled}
            onChange={(v) => setForm((prev) => ({ ...prev, publishing_optimization_enabled: v }))}
            title="Smart publish times"
            help="Uses your channel data (when available) to prefer better posting slots."
          />
          <Toggle
            checked={form.enable_subtitles}
            onChange={(v) => setForm((prev) => ({ ...prev, enable_subtitles: v }))}
            title="Burn Telugu subtitles into the video"
            help="Subtitles appear on-screen so viewers can follow without sound."
          />
        </Card>

        <Card className="space-y-4">
          <h2 className="font-medium">Daily plan (IST)</h2>
          <Field label="How many Shorts per day?" help="Default 3. Keep this low until the channel is stable.">
            <Input
              type="number"
              min={1}
              max={12}
              value={form.daily_video_count}
              onChange={(e) => setForm((prev) => ({ ...prev, daily_video_count: Number(e.target.value) }))}
            />
          </Field>
          <Field
            label="Publish times (IST) — admin can edit anytime"
            help="Example: 08:00,14:00,20:00 → Morning 8am, Afternoon, Evening. Change these whenever you want."
          >
            <Input value={form.publish_times} onChange={(e) => setForm((prev) => ({ ...prev, publish_times: e.target.value }))} />
          </Field>
          <Field
            label={`Start generating how many minutes early? (now ${generateLeadHours} hrs)`}
            help="Example: Morning 8am publish → with 240 minutes (4 hrs), generation starts at 4am automatically, then schedules that Short. Loop continues for every slot."
          >
            <Input
              type="number"
              min={60}
              max={720}
              step={30}
              value={form.generate_lead_minutes}
              onChange={(e) => setForm((prev) => ({ ...prev, generate_lead_minutes: Number(e.target.value) }))}
            />
          </Field>
          <Field
            label="Finish upload how many minutes before publish?"
            help="Safety buffer so YouTube has the file ready. Admin can customize. 30 minutes is recommended."
          >
            <Input
              type="number"
              min={5}
              max={120}
              value={form.publish_safety_buffer_minutes}
              onChange={(e) => setForm((prev) => ({ ...prev, publish_safety_buffer_minutes: Number(e.target.value) }))}
            />
          </Field>

          {slots.length > 0 ? (
            <div className="rounded-xl border border-white/10 bg-navy-950/60 p-3 text-xs text-slate-300">
              <p className="mb-2 font-medium text-slate-200">Today’s automatic timeline</p>
              {slots.map((slot) => {
                const [h, m] = slot.split(":").map(Number);
                const genMins = h * 60 + (m || 0) - form.generate_lead_minutes;
                const upMins = h * 60 + (m || 0) - form.publish_safety_buffer_minutes;
                const fmtPart = (mins: number) => {
                  const normalized = ((mins % (24 * 60)) + 24 * 60) % (24 * 60);
                  const hh = Math.floor(normalized / 60);
                  const mm = normalized % 60;
                  return formatSlotFriendly(`${String(hh).padStart(2, "0")}:${String(mm).padStart(2, "0")}`);
                };
                return (
                  <p key={slot} className="border-t border-white/5 py-1.5">
                    Generate {fmtPart(genMins)} → Upload by {fmtPart(upMins)} → Goes live {formatSlotFriendly(slot)}
                  </p>
                );
              })}
            </div>
          ) : null}
        </Card>
      </div>

      <Card className="space-y-4">
        <h2 className="font-medium">Quality & research</h2>
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          <Field label="Quality score minimum" help="Videos below this score are blocked from publish and auto-retried.">
            <Input
              type="number"
              min={40}
              max={100}
              value={form.quality_threshold}
              onChange={(e) => setForm((prev) => ({ ...prev, quality_threshold: Number(e.target.value) }))}
            />
          </Field>
          <Field label="Research every (minutes)" help="How often to look for new trending / unused topics.">
            <Input
              type="number"
              min={60}
              max={1440}
              value={form.research_frequency_minutes}
              onChange={(e) => setForm((prev) => ({ ...prev, research_frequency_minutes: Number(e.target.value) }))}
            />
          </Field>
          <Field label="Backup videos ready" help="Keep at least this many finished videos waiting as backup.">
            <Input
              type="number"
              min={0}
              max={10}
              value={form.backup_ready_target}
              onChange={(e) => setForm((prev) => ({ ...prev, backup_ready_target: Number(e.target.value) }))}
            />
          </Field>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button
            disabled={saving}
            onClick={async () => {
              setSaving(true);
              try {
                await api.put("/growth/controls", {
                  ...form,
                  publish_times: form.publish_times
                    .split(",")
                    .map((item) => item.trim())
                    .filter(Boolean),
                });
                toast.success("Controls saved");
                queryClient.invalidateQueries({ queryKey: ["growth-controls"] });
                queryClient.invalidateQueries({ queryKey: ["scheduler"] });
                queryClient.invalidateQueries({ queryKey: ["growth-publishing"] });
              } catch (error) {
                toast.error(errorMessage(error));
              } finally {
                setSaving(false);
              }
            }}
          >
            {saving ? "Saving…" : "Save controls"}
          </Button>
          <Button variant="secondary" onClick={() => setForm(DEFAULTS)}>
            Reset to recommended defaults
          </Button>
          <Link to="/failed">
            <Button variant="ghost">View failed videos</Button>
          </Link>
        </div>
      </Card>
    </div>
  );
}
