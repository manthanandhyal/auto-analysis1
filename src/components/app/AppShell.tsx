import { Link, useRouterState } from "@tanstack/react-router";
import { useState, type ReactNode } from "react";
import {
  BarChart3, Bell, BrainCircuit, ChevronsLeft, Database, FileText, FlaskConical, LayoutDashboard,
  LineChart, Menu, MessageSquareText, PieChart, Plus, Settings, UploadCloud, User, X,
} from "lucide-react";
import { useDataset } from "@/lib/dataset-context";
import { cn } from "@/lib/utils";

export const navItems = [
  { to: "/", label: "Overview", icon: LayoutDashboard },
  { to: "/upload", label: "Upload Dataset", icon: UploadCloud },
  { to: "/data-overview", label: "Data Overview", icon: Database },
  { to: "/data-cleaning", label: "Data Cleaning", icon: FlaskConical },
  { to: "/eda", label: "EDA & Statistics", icon: LineChart },
  { to: "/visualizations", label: "Visualizations", icon: PieChart },
  { to: "/insights", label: "AI Insights", icon: BrainCircuit },
  { to: "/ask", label: "Ask Your Data", icon: MessageSquareText },
  { to: "/reports", label: "Reports", icon: FileText },
  { to: "/settings", label: "Settings", icon: Settings },
] as const;

export function Logo({ compact }: { compact?: boolean }) {
  return (
    <Link to="/" className="flex items-center gap-2.5">
      <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-primary shadow-glow">
        <BarChart3 className="h-5 w-5 text-primary-foreground" />
      </span>
      {!compact && <span className="font-display text-lg font-semibold">AutoInsight <span className="text-primary-glow">AI</span></span>}
    </Link>
  );
}

function Sidebar({ collapsed, onNavigate }: { collapsed: boolean; onNavigate?: () => void }) {
  const path = useRouterState({ select: (s) => s.location.pathname });
  return (
    <div className="flex h-full flex-col gap-4 p-3">
      <div className={cn("flex h-12 items-center px-2", collapsed && "justify-center px-0")}><Logo compact={collapsed} /></div>
      <Link to="/upload" onClick={onNavigate}
        className={cn("flex items-center justify-center gap-2 rounded-xl bg-gradient-primary py-2.5 text-sm font-semibold text-primary-foreground shadow-glow transition hover:opacity-90", collapsed && "px-0")}>
        <Plus className="h-4 w-4" />{!collapsed && "New Analysis"}
      </Link>
      <nav className="flex flex-1 flex-col gap-1 overflow-y-auto">
        {navItems.map(({ to, label, icon: Icon }) => {
          const active = to === "/" ? path === "/" : path.startsWith(to);
          return (
            <Link key={to} to={to} onClick={onNavigate} title={label}
              className={cn("flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium text-sidebar-foreground/80 transition hover:bg-sidebar-accent/50 hover:text-sidebar-foreground",
                active && "bg-sidebar-accent text-sidebar-accent-foreground", collapsed && "justify-center px-0")}>
              <Icon className={cn("h-[18px] w-[18px] shrink-0", active && "text-primary-glow")} />
              {!collapsed && <span className="truncate">{label}</span>}
            </Link>
          );
        })}
      </nav>
      {!collapsed && (
        <div className="relative overflow-hidden rounded-xl bg-gradient-promo p-4 text-center">
          <BarChart3 className="mx-auto h-8 w-8 text-primary-glow" />
          <p className="mt-2 font-display text-sm font-semibold">Turn your data into insights with AI</p>
        </div>
      )}
    </div>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const { settings } = useDataset();
  const initials = settings.fullName
    .trim()
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("");
  return (
    <div className="flex min-h-screen w-full">
      <aside className={cn("sticky top-0 hidden h-screen shrink-0 border-r border-sidebar-border bg-sidebar/80 backdrop-blur-xl transition-[width] lg:block", collapsed ? "w-[76px]" : "w-64")}>
        <Sidebar collapsed={collapsed} />
      </aside>
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div className="absolute inset-0 bg-background/70 backdrop-blur-sm" onClick={() => setMobileOpen(false)} />
          <aside className="relative h-full w-64 border-r border-sidebar-border bg-sidebar">
            <button aria-label="Close menu" onClick={() => setMobileOpen(false)} className="absolute right-3 top-5 text-muted-foreground"><X className="h-5 w-5" /></button>
            <Sidebar collapsed={false} onNavigate={() => setMobileOpen(false)} />
          </aside>
        </div>
      )}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-40 flex h-16 items-center gap-3 border-b border-border bg-background/60 px-4 backdrop-blur-xl md:px-6">
          <button aria-label="Open menu" onClick={() => setMobileOpen(true)} className="rounded-lg p-2 hover:bg-muted lg:hidden"><Menu className="h-5 w-5" /></button>
          <button aria-label="Toggle sidebar" onClick={() => setCollapsed((c) => !c)} className="hidden rounded-lg p-2 text-muted-foreground hover:bg-muted hover:text-foreground lg:block">
            <ChevronsLeft className={cn("h-5 w-5 transition", collapsed && "rotate-180")} />
          </button>
          <div className="lg:hidden"><Logo compact /></div>
          <div className="ml-auto flex items-center gap-3">
            <button aria-label="Notifications" className="relative rounded-lg p-2 text-muted-foreground hover:bg-muted hover:text-foreground">
              <Bell className="h-5 w-5" />
            </button>
            <Link to="/settings" aria-label="Profile settings" className="flex h-9 w-9 items-center justify-center rounded-full bg-gradient-primary text-sm font-semibold text-primary-foreground">
              {initials || <User className="h-4 w-4" />}
            </Link>
          </div>
        </header>
        <main className="flex-1 p-4 md:p-6 lg:p-8">{children}</main>
      </div>
    </div>
  );
}
