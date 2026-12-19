import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, errorMessage } from "../services/api";
import { Button, Card, Input, PageHeader } from "../components/ui";

export function CategoriesPage() {
  const queryClient = useQueryClient();
  const [name, setName] = useState("");
  const categories = useQuery({ queryKey: ["categories"], queryFn: async () => (await api.get("/categories")).data.items });

  return (
    <div>
      <PageHeader title="Categories" subtitle="Enable, prioritize, and organize the daily topic rotation." />
      <Card className="mb-4 flex gap-2">
        <Input placeholder="New category" value={name} onChange={(e) => setName(e.target.value)} />
        <Button onClick={async () => {
          try {
            await api.post("/categories", { name, description: "", enabled: true, priority: 50 });
            setName("");
            queryClient.invalidateQueries({ queryKey: ["categories"] });
          } catch (error) {
            toast.error(errorMessage(error));
          }
        }}>Add category</Button>
      </Card>
      <div className="space-y-2">
        {(categories.data || []).map((item: { id: string; name: string; description: string; enabled: boolean; priority: number }) => (
          <Card key={item.id} className="flex items-center justify-between">
            <div>
              <p className="font-medium">{item.name}</p>
              <p className="text-sm text-slate-400">{item.description} · priority {item.priority}</p>
            </div>
            <div className="flex gap-2">
              <Button variant="secondary" onClick={async () => {
                await api.put(`/categories/${item.id}`, { enabled: !item.enabled });
                queryClient.invalidateQueries({ queryKey: ["categories"] });
              }}>{item.enabled ? "Disable" : "Enable"}</Button>
              <Button variant="danger" onClick={async () => {
                await api.delete(`/categories/${item.id}`);
                queryClient.invalidateQueries({ queryKey: ["categories"] });
              }}>Delete</Button>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
