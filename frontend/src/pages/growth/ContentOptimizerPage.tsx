import { useQuery } from "@tanstack/react-query";
import { api } from "../../services/api";
import { Card, PageHeader, Skeleton } from "../../components/ui";

export function ContentOptimizerPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["growth-content"],
    queryFn: async () => (await api.get("/growth/content")).data,
  });

  if (isLoading) return <Skeleton className="h-64 w-full" />;

  return (
    <div>
      <PageHeader
        title="Content Optimizer"
        subtitle="Hook alternatives, title candidates, thumbnail guidance, and script quality scores."
      />
      <Card>
        {(data?.items || []).length === 0 && (
          <p className="text-sm text-slate-400">Experiments appear after scripts are generated.</p>
        )}
        {(data?.items || []).map(
          (item: {
            id: string;
            selected_hook?: string;
            hook_alternatives?: string[];
            title_candidates?: string[];
            selected_title?: string;
            thumbnail_headline?: string;
            script_quality?: { score?: number };
          }) => (
            <div key={item.id} className="border-t border-white/5 py-3 first:border-0 text-sm">
              <p className="font-medium">{item.selected_title || "Untitled experiment"}</p>
              <p className="text-slate-400">Quality score: {item.script_quality?.score ?? "n/a"}</p>
              <p className="mt-2">Selected hook: {item.selected_hook}</p>
              <p className="mt-1 text-slate-400">Hooks: {(item.hook_alternatives || []).join(" · ")}</p>
              <p className="mt-1 text-slate-400">Titles: {(item.title_candidates || []).join(" · ")}</p>
              <p className="mt-1 text-slate-400">Thumbnail: {item.thumbnail_headline}</p>
            </div>
          )
        )}
      </Card>
    </div>
  );
}
