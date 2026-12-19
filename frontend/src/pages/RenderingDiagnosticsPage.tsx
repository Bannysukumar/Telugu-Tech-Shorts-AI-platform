import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, errorMessage, mediaUrl } from "../services/api";
import { Badge, Button, Card, PageHeader, Skeleton } from "../components/ui";

export function RenderingDiagnosticsPage() {
  const queryClient = useQueryClient();
  const diagnostics = useQuery({
    queryKey: ["rendering-diagnostics"],
    queryFn: async () => (await api.get("/diagnostics/rendering")).data,
  });
  const sample = useMutation({
    mutationFn: async () => (await api.post("/diagnostics/rendering/sample")).data,
    onSuccess: () => {
      toast.success("Sample video rendered");
      queryClient.invalidateQueries({ queryKey: ["rendering-diagnostics"] });
    },
    onError: (error) => toast.error(errorMessage(error)),
  });

  if (diagnostics.isLoading) return <Skeleton className="h-64 w-full" />;
  const data = diagnostics.data;

  return (
    <div>
      <PageHeader
        title="Rendering Diagnostics"
        subtitle="Real FFmpeg, font, TTS and storage checks — not fake green lights."
        actions={
          <div className="flex gap-2">
            <Button variant="secondary" onClick={() => diagnostics.refetch()}>Run diagnostics</Button>
            <Button onClick={() => sample.mutate()} disabled={sample.isPending}>
              {sample.isPending ? "Rendering sample…" : "Render sample video"}
            </Button>
          </div>
        }
      />
      <div className="mb-4">
        <Badge tone={data?.healthy ? "green" : "rose"}>{data?.healthy ? "System healthy" : "Issues detected"}</Badge>
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        {[
          ["FFmpeg", data?.ffmpeg],
          ["FFprobe", data?.ffprobe],
          ["Telugu font", data?.telugu_font],
          ["TTS", data?.tts],
          ["Storage", data?.storage],
          ["Browser renderer", data?.browser_renderer],
        ].map(([label, item]) => (
          <Card key={String(label)}>
            <div className="flex items-center justify-between">
              <h2 className="font-medium">{label as string}</h2>
              <Badge tone={(item as { ok?: boolean })?.ok ? "green" : (item as { status?: string })?.status === "not_required" ? "blue" : "rose"}>
                {(item as { ok?: boolean })?.ok ? "ok" : (item as { status?: string })?.status || "fail"}
              </Badge>
            </div>
            <pre className="mt-3 overflow-auto text-xs text-slate-400">{JSON.stringify(item, null, 2)}</pre>
          </Card>
        ))}
      </div>
      {sample.data?.stream_url ? (
        <Card className="mt-4">
          <h2 className="mb-3 font-medium">Sample preview</h2>
          <video className="mx-auto max-h-[640px] w-auto rounded-xl bg-black object-contain" controls playsInline src={mediaUrl(sample.data.stream_url)} />
          <pre className="mt-3 overflow-auto text-xs text-slate-400">{JSON.stringify(sample.data.validation, null, 2)}</pre>
        </Card>
      ) : null}
      <Card className="mt-4">
        <h2 className="mb-3 font-medium">Recent rendering errors</h2>
        {(data?.recent_errors || []).length === 0 && <p className="text-sm text-slate-400">No recent failures.</p>}
        {(data?.recent_errors || []).map((item: { id: string; title?: string; error_message?: string }) => (
          <div key={item.id} className="border-t border-white/5 py-2 text-sm">
            <p>{item.title}</p>
            <p className="text-rose-300">{item.error_message}</p>
          </div>
        ))}
      </Card>
    </div>
  );
}
