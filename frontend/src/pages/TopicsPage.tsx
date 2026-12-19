import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, errorMessage } from "../services/api";
import { Button, Card, EmptyState, Input, PageHeader, Select } from "../components/ui";

export function TopicsPage() {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [difficulty, setDifficulty] = useState("");
  const [title, setTitle] = useState("");
  const categories = useQuery({ queryKey: ["categories"], queryFn: async () => (await api.get("/categories")).data.items });
  const topics = useQuery({
    queryKey: ["topics", search, categoryId, difficulty],
    queryFn: async () => (await api.get("/topics", { params: { search, category_id: categoryId || undefined, difficulty: difficulty || undefined, page_size: 50 } })).data,
  });

  const create = useMutation({
    mutationFn: async () => api.post("/topics", { title, category_id: categoryId || categories.data?.[0]?.id, difficulty: difficulty || "beginner" }),
    onSuccess: () => {
      toast.success("Topic added");
      setTitle("");
      queryClient.invalidateQueries({ queryKey: ["topics"] });
    },
    onError: (error) => toast.error(errorMessage(error)),
  });

  return (
    <div>
      <PageHeader
        title="Topics"
        subtitle="Ideas waiting to become Shorts. Auto mode picks unused ones so you do not repeat."
        actions={
          <div className="flex gap-2">
            <Button variant="secondary" onClick={async () => {
              const data = (await api.get("/topics/export/json")).data;
              const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
              const url = URL.createObjectURL(blob);
              const a = document.createElement("a");
              a.href = url;
              a.download = "topics.json";
              a.click();
            }}>Export</Button>
            <label className="inline-flex cursor-pointer items-center rounded-xl bg-navy-700 px-4 py-2 text-sm">
              Import JSON
              <input type="file" accept="application/json" className="hidden" onChange={async (e) => {
                const file = e.target.files?.[0];
                if (!file) return;
                const parsed = JSON.parse(await file.text());
                const topicsPayload = Array.isArray(parsed) ? parsed : parsed.topics;
                await api.post("/topics/import", { topics: topicsPayload });
                toast.success("Import finished");
                queryClient.invalidateQueries({ queryKey: ["topics"] });
              }} />
            </label>
          </div>
        }
      />
      <Card className="mb-4 grid gap-3 md:grid-cols-4">
        <Input placeholder="Search" value={search} onChange={(e) => setSearch(e.target.value)} />
        <Select value={categoryId} onChange={(e) => setCategoryId(e.target.value)}>
          <option value="">All categories</option>
          {(categories.data || []).map((item: { id: string; name: string }) => <option key={item.id} value={item.id}>{item.name}</option>)}
        </Select>
        <Select value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
          <option value="">All difficulties</option>
          <option value="beginner">Beginner</option>
          <option value="intermediate">Intermediate</option>
          <option value="advanced">Advanced</option>
        </Select>
        <div className="flex gap-2">
          <Input placeholder="New topic title" value={title} onChange={(e) => setTitle(e.target.value)} />
          <Button onClick={() => create.mutate()} disabled={!title}>Add</Button>
        </div>
      </Card>
      {!topics.data?.items?.length ? <EmptyState title="No topics" body="Add or import topics to start automation." /> : (
        <div className="space-y-2">
          {topics.data.items.map((topic: { id: string; title: string; difficulty: string; enabled: boolean; is_used: boolean }) => (
            <Card key={topic.id} className="flex items-center justify-between">
              <div>
                <p className="font-medium">{topic.title}</p>
                <p className="text-xs text-slate-400">{topic.difficulty} · {topic.is_used ? "used" : "unused"} · {topic.enabled ? "enabled" : "disabled"}</p>
              </div>
              <div className="flex gap-2">
                <Button variant="secondary" onClick={async () => {
                  await api.put(`/topics/${topic.id}`, { enabled: !topic.enabled });
                  queryClient.invalidateQueries({ queryKey: ["topics"] });
                }}>{topic.enabled ? "Disable" : "Enable"}</Button>
                <Button variant="danger" onClick={async () => {
                  await api.delete(`/topics/${topic.id}`);
                  queryClient.invalidateQueries({ queryKey: ["topics"] });
                }}>Delete</Button>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
