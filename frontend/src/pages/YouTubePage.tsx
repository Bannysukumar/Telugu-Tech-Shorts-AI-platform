import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, errorMessage } from "../services/api";
import { Button, Card, PageHeader } from "../components/ui";

export function YouTubePage() {
  const queryClient = useQueryClient();
  const status = useQuery({ queryKey: ["youtube"], queryFn: async () => (await api.get("/youtube/status")).data });

  return (
    <div>
      <PageHeader title="YouTube Channel" subtitle="Connect OAuth 2.0, inspect channel identity, and disconnect when needed." />
      <Card>
        <p className="text-sm text-slate-400">OAuth client configured: {status.data?.configured ? "Yes" : "No"}</p>
        <p className="mt-2 text-sm text-slate-400">Connected: {status.data?.connected ? "Yes" : "No"}</p>
        {status.data?.channel ? (
          <div className="mt-4">
            <p className="text-lg font-medium">{status.data.channel.channel_name}</p>
            <p className="text-sm text-slate-400">{status.data.channel.channel_id}</p>
          </div>
        ) : (
          <p className="mt-4 text-sm text-slate-400">No channel is connected.</p>
        )}
        <div className="mt-6 flex gap-2">
          <Button onClick={async () => {
            try {
              const res = await api.post("/youtube/connect");
              window.location.href = res.data.authorization_url;
            } catch (error) {
              toast.error(errorMessage(error));
            }
          }}>Connect YouTube</Button>
          <Button variant="danger" onClick={async () => {
            await api.post("/youtube/disconnect");
            toast.success("Disconnected");
            queryClient.invalidateQueries({ queryKey: ["youtube"] });
          }}>Disconnect</Button>
        </div>
      </Card>
    </div>
  );
}
