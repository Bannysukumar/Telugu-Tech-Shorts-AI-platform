import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Activity,
  BarChart3,
  Brain,
  CalendarClock,
  Clapperboard,
  FolderKanban,
  Gauge,
  LayoutDashboard,
  Lightbulb,
  LogOut,
  Menu,
  PlaySquare,
  Rocket,
  Settings,
  Sparkles,
  Tags,
  TriangleAlert,
  Youtube,
  Clock3,
  SlidersHorizontal,
  LineChart,
  Stethoscope,
} from "lucide-react";
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useAuth } from "../context/AuthContext";
import { api } from "../services/api";
import { cn } from "../utils/cn";

type NavItem = { to: string; label: string; icon: typeof LayoutDashboard; section?: string; badgeKey?: "processing" | "failed" };

const links: NavItem[] = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard },
  { to: "/videos", label: "All Videos", icon: PlaySquare },
  { to: "/generate", label: "Generate Video", icon: Sparkles },
  { to: "/processing", label: "Processing", icon: Clapperboard, badgeKey: "processing" },
  { to: "/scheduled", label: "Scheduled", icon: CalendarClock },
  { to: "/published", label: "Published", icon: Youtube },
  { to: "/failed", label: "Failed", icon: TriangleAlert, badgeKey: "failed" },
  { to: "/topics", label: "Topics", icon: FolderKanban },
  { to: "/categories", label: "Categories", icon: Tags },
  { to: "/youtube", label: "YouTube", icon: Youtube },
  { to: "/automation", label: "Scheduler", icon: Clock3 },
  { to: "/growth", label: "Overview", icon: Rocket, section: "Autonomous Growth" },
  { to: "/growth/topics", label: "Topics AI", icon: Lightbulb, section: "Autonomous Growth" },
  { to: "/growth/categories", label: "Categories AI", icon: Gauge, section: "Autonomous Growth" },
  { to: "/growth/content", label: "Content tips", icon: Brain, section: "Autonomous Growth" },
  { to: "/growth/publishing", label: "Publish times", icon: CalendarClock, section: "Autonomous Growth" },
  { to: "/growth/learning", label: "Learning", icon: LineChart, section: "Autonomous Growth" },
  { to: "/growth/controls", label: "Controls", icon: SlidersHorizontal, section: "Autonomous Growth" },
  { to: "/diagnostics/rendering", label: "Render check", icon: Stethoscope },
  { to: "/analytics", label: "Analytics", icon: BarChart3 },
  { to: "/activity", label: "Activity", icon: Activity },
  { to: "/settings", label: "Settings", icon: Settings },
];

export function AppLayout() {
  const [collapsed, setCollapsed] = useState(false);
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const stats = useQuery({
    queryKey: ["nav-stats"],
    queryFn: async () => (await api.get("/dashboard/stats")).data as { processing?: number; failed?: number },
    refetchInterval: 5000,
  });

  const badges = {
    processing: stats.data?.processing || 0,
    failed: stats.data?.failed || 0,
  };

  return (
    <div className="flex min-h-screen bg-navy-950">
      <aside className={cn("sticky top-0 hidden h-screen border-r border-white/10 bg-navy-900 md:flex md:flex-col", collapsed ? "w-20" : "w-72")}>
        <div className="flex items-center justify-between px-4 py-5">
          {!collapsed && (
            <div>
              <p className="text-xs uppercase tracking-[0.2em] text-accent-blue">Studio</p>
              <h1 className="text-lg font-semibold">Telugu Tech Shorts</h1>
            </div>
          )}
          <button className="focus-ring rounded-lg p-2 hover:bg-white/5" onClick={() => setCollapsed((v) => !v)} aria-label="Toggle sidebar">
            <Menu size={18} />
          </button>
        </div>
        <nav className="flex-1 space-y-1 overflow-y-auto px-3">
          {links.map((link, index) => {
            const showSection = Boolean(link.section) && links[index - 1]?.section !== link.section;
            const count = link.badgeKey ? badges[link.badgeKey] : 0;
            return (
              <div key={link.to}>
                {showSection && !collapsed && (
                  <p className="px-3 pb-1 pt-4 text-[11px] uppercase tracking-[0.18em] text-accent-blue">{link.section}</p>
                )}
                <NavLink
                  to={link.to}
                  end={link.to === "/" || link.to === "/growth"}
                  className={({ isActive }) =>
                    cn(
                      "flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm text-slate-300 hover:bg-white/5",
                      isActive && "bg-accent-purple/20 text-white"
                    )
                  }
                >
                  <link.icon size={18} />
                  {!collapsed && <span className="flex-1">{link.label}</span>}
                  {!collapsed && count > 0 ? (
                    <span
                      className={cn(
                        "rounded-full px-2 py-0.5 text-[11px] font-semibold",
                        link.badgeKey === "failed" ? "bg-rose-500/20 text-rose-300" : "bg-amber-500/20 text-amber-200"
                      )}
                    >
                      {count}
                    </span>
                  ) : null}
                </NavLink>
              </div>
            );
          })}
        </nav>
        <button
          className="m-3 flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm text-slate-300 hover:bg-white/5"
          onClick={async () => {
            await logout();
            navigate("/login");
          }}
        >
          <LogOut size={18} />
          {!collapsed && "Logout"}
        </button>
      </aside>
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex items-center justify-between border-b border-white/10 bg-navy-950/90 px-4 py-4 backdrop-blur md:px-8">
          <div>
            <p className="text-sm text-slate-400">Signed in as</p>
            <p className="font-medium">{user?.name || user?.email}</p>
          </div>
          <div className="flex items-center gap-2">
            {badges.processing > 0 ? (
              <NavLink to="/processing" className="rounded-full border border-amber-500/30 bg-amber-500/10 px-3 py-1 text-xs text-amber-200">
                {badges.processing} generating
              </NavLink>
            ) : null}
            <div className="rounded-full border border-accent-blue/30 bg-accent-blue/10 px-3 py-1 text-xs text-accent-blue">Asia/Kolkata</div>
          </div>
        </header>
        <main className="flex-1 px-4 py-6 md:px-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
