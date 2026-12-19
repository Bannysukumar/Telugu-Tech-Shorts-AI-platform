import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Activity,
  BarChart3,
  Brain,
  CalendarClock,
  TrendingUp,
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
  { to: "/", label: "Home", icon: LayoutDashboard },
  { to: "/videos", label: "Videos", icon: PlaySquare },
  { to: "/generate", label: "Create", icon: Sparkles },
  { to: "/processing", label: "Live jobs", icon: Clapperboard, badgeKey: "processing" },
  { to: "/scheduled", label: "Scheduled", icon: CalendarClock },
  { to: "/published", label: "On YouTube", icon: Youtube },
  { to: "/performance", label: "Views & likes", icon: TrendingUp },
  { to: "/failed", label: "Needs fix", icon: TriangleAlert, badgeKey: "failed" },
  { to: "/topics", label: "Topics", icon: FolderKanban },
  { to: "/categories", label: "Categories", icon: Tags },
  { to: "/youtube", label: "Channel", icon: Youtube },
  { to: "/automation", label: "Scheduler", icon: Clock3 },
  { to: "/growth", label: "Growth home", icon: Rocket, section: "Auto growth" },
  { to: "/growth/topics", label: "Topic picks", icon: Lightbulb, section: "Auto growth" },
  { to: "/growth/categories", label: "Category mix", icon: Gauge, section: "Auto growth" },
  { to: "/growth/content", label: "Content tips", icon: Brain, section: "Auto growth" },
  { to: "/growth/publishing", label: "Posting times", icon: CalendarClock, section: "Auto growth" },
  { to: "/growth/learning", label: "What works", icon: LineChart, section: "Auto growth" },
  { to: "/growth/controls", label: "Auto settings", icon: SlidersHorizontal, section: "Auto growth" },
  { to: "/diagnostics/rendering", label: "Render health", icon: Stethoscope },
  { to: "/analytics", label: "Numbers", icon: BarChart3 },
  { to: "/activity", label: "Activity", icon: Activity },
  { to: "/settings", label: "Settings", icon: Settings },
];

export function AppLayout() {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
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

  const Nav = (
    <>
      <div className="flex items-center justify-between px-4 py-5">
        {!collapsed && (
          <div className="min-w-0">
            <p className="text-xs text-accent-blue">ChillByte Telugu</p>
            <h1 className="font-display text-lg font-semibold leading-tight">Studio</h1>
          </div>
        )}
        <button className="focus-ring hidden rounded-lg p-2 hover:bg-white/5 md:inline-flex" onClick={() => setCollapsed((v) => !v)} aria-label="Toggle sidebar">
          <Menu size={18} />
        </button>
        <button className="focus-ring inline-flex rounded-lg p-2 hover:bg-white/5 md:hidden" onClick={() => setMobileOpen(false)} aria-label="Close menu">
          <Menu size={18} />
        </button>
      </div>
      <nav className="flex-1 space-y-1 overflow-y-auto px-3 pb-4">
        {links.map((link, index) => {
          const showSection = Boolean(link.section) && links[index - 1]?.section !== link.section;
          const count = link.badgeKey ? badges[link.badgeKey] : 0;
          return (
            <div key={link.to}>
              {showSection && !collapsed && (
                <p className="px-3 pb-1 pt-4 text-xs text-ink-500">{link.section}</p>
              )}
              <NavLink
                to={link.to}
                end={link.to === "/" || link.to === "/growth"}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  cn(
                    "flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm text-ink-300 transition hover:bg-white/5 hover:text-ink-50",
                    isActive && "bg-accent-blue/15 text-ink-50 shadow-soft"
                  )
                }
              >
                <link.icon size={18} />
                {!collapsed && <span className="flex-1">{link.label}</span>}
                {!collapsed && count > 0 ? (
                  <span
                    className={cn(
                      "rounded-md px-2 py-0.5 text-[11px] font-semibold",
                      link.badgeKey === "failed" ? "bg-accent-coral/20 text-rose-200" : "bg-amber-500/20 text-amber-100"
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
        className="m-3 flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm text-ink-300 hover:bg-white/5"
        onClick={async () => {
          await logout();
          navigate("/login");
        }}
      >
        <LogOut size={18} />
        {!collapsed && "Sign out"}
      </button>
    </>
  );

  return (
    <div className="flex min-h-screen">
      <aside className={cn("sticky top-0 hidden h-screen border-r border-white/10 bg-navy-900/80 backdrop-blur-md md:flex md:flex-col", collapsed ? "w-20" : "w-72")}>
        {Nav}
      </aside>

      {mobileOpen ? (
        <div className="fixed inset-0 z-40 flex md:hidden">
          <div className="absolute inset-0 bg-black/60" onClick={() => setMobileOpen(false)} />
          <aside className="relative z-10 flex h-full w-72 flex-col border-r border-white/10 bg-navy-900">{Nav}</aside>
        </div>
      ) : null}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex items-center justify-between border-b border-white/10 bg-navy-950/80 px-4 py-4 backdrop-blur md:px-8">
          <div className="flex items-center gap-3">
            <button className="focus-ring rounded-lg p-2 hover:bg-white/5 md:hidden" onClick={() => setMobileOpen(true)} aria-label="Open menu">
              <Menu size={18} />
            </button>
            <div>
              <p className="text-sm text-ink-400">Signed in</p>
              <p className="font-medium text-ink-50">{user?.name || user?.email}</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            {badges.processing > 0 ? (
              <NavLink to="/processing" className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-1.5 text-xs text-amber-100">
                {badges.processing} live
              </NavLink>
            ) : (
              <span className="rounded-lg border border-accent-mint/20 bg-accent-mint/10 px-3 py-1.5 text-xs text-accent-mint">Auto idle</span>
            )}
            <div className="rounded-lg border border-accent-blue/20 bg-accent-blue/10 px-3 py-1.5 text-xs text-accent-blue">IST</div>
          </div>
        </header>
        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 md:px-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
