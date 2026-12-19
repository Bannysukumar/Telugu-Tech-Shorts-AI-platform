import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, errorMessage } from "../services/api";
import { Button, Card, PageHeader } from "../components/ui";

export function YouTubePage() {
  const queryClient = useQueryClient();
  const status = useQuery({ queryKey: ["youtube"], queryFn: async () => (await api.get("/youtube/status")).data });

  return (
    <div>
      <PageHeader
        title="YouTube channel"
        subtitle="Connect once. After that, auto publish uses this channel. Reconnect only if login expires."
      />
      <Card className="space-y-3">
        <div className="flex flex-wrap gap-2">
          <span className={`rounded-lg px-2.5 py-1 text-xs ${status.data?.configured ? "bg-accent-mint/15 text-accent-mint" : "bg-white/10 text-ink-300"}`}>
            App keys {status.data?.configured ? "ready" : "missing"}
          </span>
          <span className={`rounded-lg px-2.5 py-1 text-xs ${status.data?.connected ? "bg-accent-mint/15 text-accent-mint" : "bg-amber-500/15 text-amber-200"}`}>
            Channel {status.data?.connected ? "connected" : "not connected"}
          </span>
        </div>
        {status.data?.channel ? (
          <div>
            <p className="font-display text-lg font-medium">{status.data.channel.channel_name}</p>
            <p className="text-sm text-ink-400">{status.data.channel.channel_id}</p>
          </div>
        ) : (
          <p className="text-sm text-ink-400">No channel connected yet — publishing cannot finish until you connect.</p>
        )}
        <div className="flex flex-wrap gap-2 pt-2">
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
