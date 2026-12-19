import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, errorMessage } from "../services/api";
import { Button, Card, Input, PageHeader } from "../components/ui";
import { formatIst } from "../utils/time";
import { useState, useEffect } from "react";

export function AutomationPage() {
  const queryClient = useQueryClient();
  const scheduler = useQuery({ queryKey: ["scheduler"], queryFn: async () => (await api.get("/scheduler")).data });
  const history = useQuery({ queryKey: ["scheduler-history"], queryFn: async () => (await api.get("/scheduler/history")).data.items });
  const [times, setTimes] = useState("08:00,14:00,20:00");
  const [leadMinutes, setLeadMinutes] = useState(240);

  useEffect(() => {
    if (scheduler.data?.publish_times) setTimes(scheduler.data.publish_times.join(","));
    if (scheduler.data?.generate_lead_minutes) setLeadMinutes(Number(scheduler.data.generate_lead_minutes) || 240);
  }, [scheduler.data]);

  return (
    <div>
      <PageHeader title="Automation" subtitle="Legacy scheduler controls. Prefer Auto growth → Auto settings for the full growth engine. Admin can edit publish times and the 4-hour early start here too." />
      <Card className="space-y-4">
        <p>Status: {scheduler.data?.enabled ? "Running" : "Paused or disabled"}</p>
        <label className="block text-sm text-slate-300">
          Publish times (IST)
          <Input className="mt-1" value={times} onChange={(e) => setTimes(e.target.value)} />
        </label>
        <label className="block text-sm text-slate-300">
          Start generating minutes early (240 = 4 hours before Morning 8am → starts at 4am)
          <Input
            className="mt-1"
            type="number"
            min={60}
            max={720}
            value={leadMinutes}
            onChange={(e) => setLeadMinutes(Number(e.target.value))}
          />
        </label>
        <div className="flex flex-wrap gap-2">
          <Button onClick={async () => {
            try {
              await api.put("/scheduler", {
                publish_times: times.split(",").map((item) => item.trim()),
                daily_video_count: scheduler.data?.daily_video_count || 3,
                generate_lead_minutes: leadMinutes,
              });
              toast.success("Schedule updated");
              queryClient.invalidateQueries({ queryKey: ["scheduler"] });
            } catch (error) {
              toast.error(errorMessage(error));
            }
          }}>Save schedule</Button>
          <Button variant="secondary" onClick={async () => { await api.post("/scheduler/pause"); queryClient.invalidateQueries({ queryKey: ["scheduler"] }); }}>Pause</Button>
          <Button variant="secondary" onClick={async () => { await api.post("/scheduler/resume"); queryClient.invalidateQueries({ queryKey: ["scheduler"] }); }}>Resume</Button>
        </div>
      </Card>
      <Card className="mt-4">
        <h2 className="mb-3 font-medium">Execution history</h2>
        {(history.data || []).map((item: { id: string; slot_key: string; status: string; created_at: string; error_message?: string }) => (
          <div key={item.id} className="border-t border-white/5 py-2 text-sm">
            <p>{item.slot_key} · {item.status}</p>
            <p className="text-slate-400">{formatIst(item.created_at)} {item.error_message || ""}</p>
          </div>
        ))}
      </Card>
    </div>
  );
}
