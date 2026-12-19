import { useEffect, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, errorMessage } from "../../services/api";
import { Button, Card, Input, PageHeader, Skeleton } from "../../components/ui";

export function AutomationControlsPage() {
  const queryClient = useQueryClient();
  const controls = useQuery({
    queryKey: ["growth-controls"],
    queryFn: async () => (await api.get("/growth/controls")).data,
  });
  const [form, setForm] = useState({
    autonomous_enabled: true,
    daily_video_count: 3,
    research_frequency_minutes: 360,
    publish_safety_buffer_minutes: 30,
    generate_lead_minutes: 90,
    quality_threshold: 70,
    backup_ready_target: 1,
    manual_approval_mode: false,
    auto_approve_topics: true,
    publishing_optimization_enabled: true,
    enable_subtitles: true,
    publish_times: "09:00,14:00,20:00",
  });

  useEffect(() => {
    if (!controls.data) return;
    setForm({
      autonomous_enabled: !!controls.data.autonomous_enabled,
      daily_video_count: controls.data.daily_video_count || 3,
      research_frequency_minutes: controls.data.research_frequency_minutes || 360,
      publish_safety_buffer_minutes: controls.data.publish_safety_buffer_minutes || 30,
      generate_lead_minutes: controls.data.generate_lead_minutes || 90,
      quality_threshold: controls.data.quality_threshold || 70,
      backup_ready_target: controls.data.backup_ready_target || 1,
      manual_approval_mode: !!controls.data.manual_approval_mode,
      auto_approve_topics: !!controls.data.auto_approve_topics,
      publishing_optimization_enabled: !!controls.data.publishing_optimization_enabled,
      enable_subtitles: !!controls.data.enable_subtitles,
      publish_times: Array.isArray(controls.data.publish_times)
        ? controls.data.publish_times.join(",")
        : String(controls.data.publish_times || "09:00,14:00,20:00"),
    });
  }, [controls.data]);

  if (controls.isLoading) return <Skeleton className="h-64 w-full" />;

  return (
    <div>
      <PageHeader title="Automation Controls" subtitle="Configure the autonomous growth loop without leaving the dashboard." />
      <Card className="space-y-4">
        {(
          [
            ["autonomous_enabled", "Autonomous operation"],
            ["manual_approval_mode", "Manual approval mode"],
            ["auto_approve_topics", "Auto-approve discovered topics"],
            ["publishing_optimization_enabled", "Publishing optimization"],
            ["enable_subtitles", "Telugu subtitles"],
          ] as const
        ).map(([key, label]) => (
          <label key={key} className="flex items-center gap-3 text-sm">
            <input
              type="checkbox"
              checked={Boolean(form[key])}
              onChange={(e) => setForm((prev) => ({ ...prev, [key]: e.target.checked }))}
            />
            {label}
          </label>
        ))}
        <label className="block text-sm">
          Daily video target
          <Input
            type="number"
            value={form.daily_video_count}
            onChange={(e) => setForm((prev) => ({ ...prev, daily_video_count: Number(e.target.value) }))}
          />
        </label>
        <label className="block text-sm">
          Research frequency (minutes)
          <Input
            type="number"
            value={form.research_frequency_minutes}
            onChange={(e) => setForm((prev) => ({ ...prev, research_frequency_minutes: Number(e.target.value) }))}
          />
        </label>
        <label className="block text-sm">
          Safety buffer before publish (minutes)
          <Input
            type="number"
            value={form.publish_safety_buffer_minutes}
            onChange={(e) => setForm((prev) => ({ ...prev, publish_safety_buffer_minutes: Number(e.target.value) }))}
          />
        </label>
        <label className="block text-sm">
          Generation lead time (minutes)
          <Input
            type="number"
            value={form.generate_lead_minutes}
            onChange={(e) => setForm((prev) => ({ ...prev, generate_lead_minutes: Number(e.target.value) }))}
          />
        </label>
        <label className="block text-sm">
          Quality threshold
          <Input
            type="number"
            value={form.quality_threshold}
            onChange={(e) => setForm((prev) => ({ ...prev, quality_threshold: Number(e.target.value) }))}
          />
        </label>
        <label className="block text-sm">
          Backup ready target
          <Input
            type="number"
            value={form.backup_ready_target}
            onChange={(e) => setForm((prev) => ({ ...prev, backup_ready_target: Number(e.target.value) }))}
          />
        </label>
        <label className="block text-sm">
          Publish times (IST)
          <Input value={form.publish_times} onChange={(e) => setForm((prev) => ({ ...prev, publish_times: e.target.value }))} />
        </label>
        <Button
          onClick={async () => {
            try {
              await api.put("/growth/controls", {
                ...form,
                publish_times: form.publish_times.split(",").map((item) => item.trim()).filter(Boolean),
              });
              toast.success("Controls saved");
              queryClient.invalidateQueries({ queryKey: ["growth-controls"] });
              queryClient.invalidateQueries({ queryKey: ["scheduler"] });
            } catch (error) {
              toast.error(errorMessage(error));
            }
          }}
        >
          Save controls
        </Button>
      </Card>
    </div>
  );
}
