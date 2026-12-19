import { useEffect, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, errorMessage, getAccessToken } from "../services/api";
import { Button, Card, Input, PageHeader, Select } from "../components/ui";
import { toLocalInputValue } from "../utils/time";
import type { Job } from "../types";

const categories = [
  "Programming",
  "Git/GitHub",
  "Web development",
  "Artificial intelligence",
  "Cybersecurity",
  "Blockchain",
  "Cloud computing",
  "DevOps",
  "Databases",
  "Networking",
  "Computer science",
  "Software engineering",
];

export function GeneratePage() {
  const [job, setJob] = useState<Job | null>(null);
  const [form, setForm] = useState({
    topic: "",
    auto_select_topic: true,
    category: "Programming",
    difficulty: "beginner",
    duration_seconds: 45,
    voice: "te-IN-ShrutiNeural",
    animation_template: "educational_cards",
    enable_subtitles: false,
    generate_thumbnail: true,
    include_code_example: true,
    action: "save",
    scheduled_publish_at: toLocalInputValue(),
  });

  const settings = useQuery({ queryKey: ["settings"], queryFn: async () => (await api.get("/settings")).data });

  const generate = useMutation({
    mutationFn: async () => {
      const payload = {
        ...form,
        topic: form.auto_select_topic ? null : form.topic,
        scheduled_publish_at: form.action === "schedule" ? new Date(form.scheduled_publish_at).toISOString() : null,
      };
      return (await api.post("/videos/generate", payload)).data;
    },
    onSuccess: (data) => {
      setJob(data.job);
      toast.success("Generation job created");
    },
    onError: (error) => toast.error(errorMessage(error)),
  });

  useEffect(() => {
    if (!job?.id) return;
    const token = getAccessToken();
    const source = new EventSource(`/api/v1/jobs/${job.id}/progress?access_token=${encodeURIComponent(token || "")}`);
    source.onmessage = (event) => {
      const data = JSON.parse(event.data) as Job;
      setJob(data);
      if (data.status === "completed" || data.status === "failed") source.close();
    };
    source.onerror = () => source.close();
    return () => source.close();
  }, [job?.id]);

  return (
    <div>
      <PageHeader title="Generate Video" subtitle="Create a background job and watch live progress." />
      <div className="grid gap-4 xl:grid-cols-3">
        <Card className="xl:col-span-2 space-y-4">
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={form.auto_select_topic} onChange={(e) => setForm({ ...form, auto_select_topic: e.target.checked })} />
            Auto-select topic
          </label>
          {!form.auto_select_topic ? <Input placeholder="Custom topic" value={form.topic} onChange={(e) => setForm({ ...form, topic: e.target.value })} /> : null}
          <Select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
            {categories.map((item) => <option key={item}>{item}</option>)}
          </Select>
          <Select value={form.difficulty} onChange={(e) => setForm({ ...form, difficulty: e.target.value })}>
            <option value="beginner">Beginner</option>
            <option value="intermediate">Intermediate</option>
            <option value="advanced">Advanced</option>
          </Select>
          <Select value={String(form.duration_seconds)} onChange={(e) => setForm({ ...form, duration_seconds: Number(e.target.value) })}>
            <option value="30">30 seconds</option>
            <option value="45">45 seconds</option>
            <option value="60">60 seconds</option>
          </Select>
          <Input value={form.voice} onChange={(e) => setForm({ ...form, voice: e.target.value })} />
          <Select value={form.animation_template} onChange={(e) => setForm({ ...form, animation_template: e.target.value })}>
            <option value="educational_cards">Educational cards</option>
            <option value="coding_demonstration">Coding demonstration</option>
            <option value="terminal_demonstration">Terminal demonstration</option>
            <option value="flowchart">Flowchart</option>
            <option value="architecture_diagram">Architecture diagram</option>
            <option value="concept_animation">Concept animation</option>
          </Select>
          <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.enable_subtitles} onChange={(e) => setForm({ ...form, enable_subtitles: e.target.checked })} /> Enable Telugu subtitles</label>
          <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.generate_thumbnail} onChange={(e) => setForm({ ...form, generate_thumbnail: e.target.checked })} /> Generate thumbnail</label>
          <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.include_code_example} onChange={(e) => setForm({ ...form, include_code_example: e.target.checked })} /> Include code example</label>
          <Select value={form.action} onChange={(e) => setForm({ ...form, action: e.target.value })}>
            <option value="save">Generate and save</option>
            <option value="schedule">Generate and schedule</option>
            <option value="publish">Publish immediately</option>
          </Select>
          {form.action === "schedule" ? <Input type="datetime-local" value={form.scheduled_publish_at} onChange={(e) => setForm({ ...form, scheduled_publish_at: e.target.value })} /> : null}
          <Button onClick={() => generate.mutate()} disabled={generate.isPending}>Start generation</Button>
        </Card>
        <Card>
          <h2 className="font-medium">Live progress</h2>
          {job ? (
            <div className="mt-4 space-y-2 text-sm">
              <p>Job ID: {job.id}</p>
              <p>Status: {job.status}</p>
              <p>Stage: {job.current_stage}</p>
              <div className="h-3 overflow-hidden rounded-full bg-navy-900">
                <div className="h-full bg-accent-purple" style={{ width: `${job.progress || 0}%` }} />
              </div>
              <p>{job.progress || 0}%</p>
              {job.error_message ? <p className="text-rose-300">{job.error_message}</p> : null}
            </div>
          ) : (
            <p className="mt-3 text-sm text-slate-400">No active job. Configured voice: {settings.data?.tts_voice || "te-IN-ShrutiNeural"}</p>
          )}
        </Card>
      </div>
    </div>
  );
}
