import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, errorMessage } from "../services/api";
import { Button, Card, Input, PageHeader } from "../components/ui";

export function SettingsPage() {
  const settings = useQuery({ queryKey: ["settings"], queryFn: async () => (await api.get("/settings")).data });
  const [form, setForm] = useState<Record<string, string | number | boolean>>({});

  useEffect(() => {
    if (settings.data) {
      const next: Record<string, string | number | boolean> = {};
      Object.entries(settings.data).forEach(([key, value]) => {
        if (["storage", "youtube_client_configured", "youtube_redirect_uri", "edge_tts_requires_internet", "edge_tts_availability_guaranteed"].includes(key)) return;
        if (Array.isArray(value)) next[key] = value.join(",");
        else if (typeof value === "string" || typeof value === "number" || typeof value === "boolean") next[key] = value;
      });
      setForm(next);
    }
  }, [settings.data]);

  const fields = [
    ["app_name", "Application name"],
    ["timezone", "Timezone"],
    ["retention_days", "Retention days"],
    ["ollama_base_url", "Ollama URL"],
    ["ollama_model", "Model name"],
    ["ollama_timeout_seconds", "Timeout"],
    ["ollama_temperature", "Temperature"],
    ["script_language", "Script language"],
    ["tts_provider", "Voice provider"],
    ["tts_voice", "Voice"],
    ["tts_rate", "Speech speed"],
    ["tts_volume", "Volume"],
    ["video_width", "Width"],
    ["video_height", "Height"],
    ["video_fps", "FPS"],
    ["video_bitrate", "Bitrate"],
    ["video_frame_stride", "Frame stride (2=faster)"],
    ["default_duration_seconds", "Default duration"],
    ["animation_template", "Animation template"],
    ["daily_video_count", "Daily video count"],
    ["retry_limit", "Retry limit"],
    ["worker_concurrency", "Worker concurrency"],
    ["youtube_default_privacy", "Default visibility"],
  ];

  return (
    <div>
      <PageHeader title="Settings" subtitle="Advanced knobs. For daily auto mode, prefer Auto settings under Growth. Secrets stay on the server." />
      <div className="grid gap-4 xl:grid-cols-2">
        <Card className="space-y-3">
          {fields.map(([key, label]) => (
            <label key={key} className="block text-sm">
              {label}
              <Input className="mt-1" value={String(form[key] ?? "")} onChange={(e) => setForm({ ...form, [key]: e.target.value })} />
            </label>
          ))}
          <Button onClick={async () => {
            try {
              const values: Record<string, unknown> = { ...form };
              if (typeof values.publish_times === "string") values.publish_times = String(values.publish_times).split(",");
              ["retention_days", "ollama_timeout_seconds", "video_width", "video_height", "video_fps", "video_frame_stride", "default_duration_seconds", "daily_video_count", "retry_limit", "worker_concurrency"].forEach((key) => {
                if (values[key] !== undefined) values[key] = Number(values[key]);
              });
              if (values.ollama_temperature !== undefined) values.ollama_temperature = Number(values.ollama_temperature);
              await api.put("/settings", { values });
              toast.success("Settings saved");
            } catch (error) {
              toast.error(errorMessage(error));
            }
          }}>Save settings</Button>
        </Card>
        <div className="space-y-4">
          <Card>
            <h2 className="font-medium">YouTube</h2>
            <p className="mt-2 text-sm text-slate-400">Client configured: {settings.data?.youtube_client_configured ? "Yes" : "No"}</p>
            <p className="text-sm text-slate-400">Redirect URI: {settings.data?.youtube_redirect_uri}</p>
          </Card>
          <Card>
            <h2 className="font-medium">Storage</h2>
            <p className="mt-2 text-sm">Total: {settings.data?.storage?.total_bytes}</p>
            <p className="text-sm">Used: {settings.data?.storage?.used_bytes}</p>
            <p className="text-sm">Free: {settings.data?.storage?.free_bytes}</p>
            <p className="text-sm">Generated videos: {settings.data?.storage?.generated_video_count}</p>
            <Button className="mt-3" variant="secondary" onClick={async () => {
              await api.post("/settings/storage/cleanup");
              toast.success("Cleanup completed");
            }}>Run cleanup</Button>
          </Card>
        </div>
      </div>
    </div>
  );
}
