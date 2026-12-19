import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, errorMessage, getAccessToken } from "../services/api";
import { Button, Card, Input, PageHeader, Select } from "../components/ui";
import { GenerationProgress } from "../components/GenerationProgress";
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
    enable_subtitles: true,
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
      toast.success("Generation started — watch live progress");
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
      <PageHeader
        title="Create a Short"
        subtitle="Usually leave auto-select on. The autonomous scheduler already creates videos for you — this page is for manual runs."
        actions={
          <Link to="/processing">
            <Button variant="secondary">Open live jobs</Button>
          </Link>
        }
      />
      <div className="grid gap-4 xl:grid-cols-5">
        <Card className="space-y-4 xl:col-span-3">
          <label className="flex items-start gap-3 rounded-xl border border-white/10 bg-navy-900/50 p-3 text-sm">
            <input
              type="checkbox"
              className="mt-1 accent-accent-blue"
              checked={form.auto_select_topic}
              onChange={(e) => setForm({ ...form, auto_select_topic: e.target.checked })}
            />
            <span>
              <span className="font-medium text-ink-50">Pick a strong topic for me</span>
              <span className="mt-1 block text-xs text-ink-400">Recommended. Uses the topic library + growth scoring.</span>
            </span>
          </label>
          {!form.auto_select_topic ? (
            <Input placeholder="Type your topic in English or Telugu" value={form.topic} onChange={(e) => setForm({ ...form, topic: e.target.value })} />
          ) : null}
          <div className="grid gap-3 md:grid-cols-2">
            <label className="block text-sm text-ink-300">
              Category
              <Select className="mt-1.5" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
                {categories.map((item) => (
                  <option key={item}>{item}</option>
                ))}
              </Select>
            </label>
            <label className="block text-sm text-ink-300">
              Level
              <Select className="mt-1.5" value={form.difficulty} onChange={(e) => setForm({ ...form, difficulty: e.target.value })}>
                <option value="beginner">Beginner</option>
                <option value="intermediate">Intermediate</option>
                <option value="advanced">Advanced</option>
              </Select>
            </label>
            <label className="block text-sm text-ink-300">
              Length
              <Select className="mt-1.5" value={String(form.duration_seconds)} onChange={(e) => setForm({ ...form, duration_seconds: Number(e.target.value) })}>
                <option value="30">30 seconds</option>
                <option value="45">45 seconds</option>
                <option value="60">60 seconds</option>
              </Select>
            </label>
            <label className="block text-sm text-ink-300">
              After generate
              <Select className="mt-1.5" value={form.action} onChange={(e) => setForm({ ...form, action: e.target.value })}>
                <option value="save">Save only</option>
                <option value="schedule">Schedule for later</option>
                <option value="publish">Publish now</option>
              </Select>
            </label>
          </div>
          <label className="block text-sm text-ink-300">
            Visual style
            <Select className="mt-1.5" value={form.animation_template} onChange={(e) => setForm({ ...form, animation_template: e.target.value })}>
              <option value="educational_cards">Educational cards</option>
              <option value="coding_demonstration">Coding demonstration</option>
              <option value="terminal_demonstration">Terminal demonstration</option>
              <option value="flowchart">Flowchart</option>
              <option value="architecture_diagram">Architecture diagram</option>
              <option value="concept_animation">Concept animation</option>
            </Select>
          </label>
          <div className="grid gap-2 md:grid-cols-3">
            <label className="flex items-center gap-2 rounded-xl border border-white/10 px-3 py-2 text-sm">
              <input type="checkbox" className="accent-accent-blue" checked={form.enable_subtitles} onChange={(e) => setForm({ ...form, enable_subtitles: e.target.checked })} />
              Telugu subtitles
            </label>
            <label className="flex items-center gap-2 rounded-xl border border-white/10 px-3 py-2 text-sm">
              <input type="checkbox" className="accent-accent-blue" checked={form.generate_thumbnail} onChange={(e) => setForm({ ...form, generate_thumbnail: e.target.checked })} />
              Thumbnail
            </label>
            <label className="flex items-center gap-2 rounded-xl border border-white/10 px-3 py-2 text-sm">
              <input type="checkbox" className="accent-accent-blue" checked={form.include_code_example} onChange={(e) => setForm({ ...form, include_code_example: e.target.checked })} />
              Code example
            </label>
          </div>
          {form.action === "schedule" ? (
            <Input type="datetime-local" value={form.scheduled_publish_at} onChange={(e) => setForm({ ...form, scheduled_publish_at: e.target.value })} />
          ) : null}
          <Button onClick={() => generate.mutate()} disabled={generate.isPending}>
            {generate.isPending ? "Starting…" : "Start generation"}
          </Button>
        </Card>
        <Card className="xl:col-span-2">
          <h2 className="font-display font-medium">Live progress</h2>
          {job ? (
            <div className="mt-4">
              <GenerationProgress
                stage={job.current_stage}
                progress={job.progress}
                generationStatus={job.status === "failed" ? "failed" : job.status === "completed" ? "completed" : "processing"}
                errorMessage={job.error_message}
              />
              {job.status === "completed" ? (
                <Link to="/processing" className="mt-4 inline-block">
                  <Button variant="secondary">See finished video</Button>
                </Link>
              ) : null}
            </div>
          ) : (
            <p className="mt-3 text-sm text-ink-400">
              No job yet. Voice ready: {settings.data?.tts_voice || "te-IN-ShrutiNeural"}. Auto mode also creates Shorts on the daily schedule.
            </p>
          )}
        </Card>
      </div>
    </div>
  );
}
