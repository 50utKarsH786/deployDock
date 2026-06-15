import { NavLink, useNavigate } from "react-router-dom";
import { useEffect, useState } from "react";
import {
  LayoutDashboard, FolderGit2, Rocket, Globe, Search, ShoppingBag, Network,
  CreditCard, Bell, Settings, ShieldCheck, Users, LogOut, Moon, Sun, Anchor, Plus, ChevronDown,
} from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import { useTheme } from "@/contexts/ThemeContext";
import { cn } from "@/lib/utils";
import { api } from "@/lib/api";

const navUser = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/projects", label: "Projects", icon: FolderGit2 },
  { to: "/deployments", label: "Deployments", icon: Rocket },
  { to: "/domains", label: "Connected Domains", icon: Globe },
  { to: "/marketplace", label: "Domain Search", icon: Search },
  { to: "/purchased", label: "Purchased Domains", icon: ShoppingBag },
  { to: "/dns", label: "DNS Manager", icon: Network },
  { to: "/billing", label: "Billing", icon: CreditCard },
  { to: "/notifications", label: "Notifications", icon: Bell },
  { to: "/settings", label: "Settings", icon: Settings },
];

const navAdmin = [
  { to: "/admin", label: "Admin Overview", icon: ShieldCheck },
  { to: "/admin/users", label: "Users", icon: Users },
];

export function Sidebar() {
  const { user, logout } = useAuth();
  if (!user) return null;
  return (
    <aside data-testid="sidebar" className="fixed left-0 top-0 h-screen w-60 border-r border-border bg-card flex flex-col z-30">
      <div className="px-5 py-5 border-b border-border flex items-center gap-2">
        <div className="w-7 h-7 bg-primary flex items-center justify-center rounded-sm">
          <Anchor className="w-4 h-4 text-primary-foreground" />
        </div>
        <div>
          <div className="font-display text-base font-bold leading-none">DeployDock</div>
          <div className="text-[10px] font-mono tracking-widest text-muted-foreground mt-1">v2.0 / SHIP</div>
        </div>
      </div>

      <nav className="flex-1 overflow-y-auto py-3 px-2">
        <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground px-3 py-2">Workspace</div>
        {navUser.map((n) => (
          <NavLink
            key={n.to}
            to={n.to}
            data-testid={`nav-${n.label.toLowerCase().replace(/\s/g, "-")}`}
            className={({ isActive }) => cn(
              "flex items-center gap-2.5 px-3 py-2 text-sm rounded-sm transition-colors",
              isActive ? "bg-primary/10 text-primary border-l-2 border-primary" : "text-muted-foreground hover:bg-secondary hover:text-foreground border-l-2 border-transparent"
            )}
          >
            <n.icon className="w-4 h-4" />
            {n.label}
          </NavLink>
        ))}
        {user.role === "admin" && (
          <>
            <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground px-3 py-2 mt-3 border-t border-border pt-3">Admin</div>
            {navAdmin.map((n) => (
              <NavLink key={n.to} to={n.to}
                data-testid={`nav-${n.label.toLowerCase().replace(/\s/g, "-")}`}
                className={({ isActive }) => cn(
                  "flex items-center gap-2.5 px-3 py-2 text-sm rounded-sm transition-colors",
                  isActive ? "bg-primary/10 text-primary border-l-2 border-primary" : "text-muted-foreground hover:bg-secondary hover:text-foreground border-l-2 border-transparent"
                )}>
                <n.icon className="w-4 h-4" />
                {n.label}
              </NavLink>
            ))}
          </>
        )}
      </nav>

      <button data-testid="logout-btn" onClick={logout} className="m-3 px-3 py-2 text-sm flex items-center gap-2 text-muted-foreground hover:text-foreground hover:bg-secondary rounded-sm border border-border">
        <LogOut className="w-4 h-4" /> Sign out
      </button>
    </aside>
  );
}

export function Topbar() {
  const { user } = useAuth();
  const { theme, toggle } = useTheme();
  const [unread, setUnread] = useState(0);
  const nav = useNavigate();

  useEffect(() => {
    if (!user) return;
    api.get("/notifications").then((r) => setUnread(r.data.unread || 0)).catch(() => {});
  }, [user]);

  return (
    <header className="sticky top-0 z-20 h-14 border-b border-border bg-card/80 backdrop-blur-md flex items-center px-6">
      <div className="flex-1 max-w-md relative">
        <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground" />
        <input
          data-testid="global-search"
          placeholder="Search projects, domains, deployments..."
          className="w-full pl-9 pr-3 py-1.5 bg-secondary border border-border rounded-sm text-sm focus:outline-none focus:ring-2 focus:ring-primary/40"
        />
      </div>
      <div className="flex items-center gap-2 ml-4">
        <button data-testid="theme-toggle" onClick={toggle} className="w-8 h-8 flex items-center justify-center border border-border rounded-sm hover:bg-secondary">
          {theme === "dark" ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
        </button>
        <button data-testid="notifications-btn" onClick={() => nav("/notifications")} className="relative w-8 h-8 flex items-center justify-center border border-border rounded-sm hover:bg-secondary">
          <Bell className="w-4 h-4" />
          {unread > 0 && <span className="absolute -top-1 -right-1 bg-primary text-primary-foreground text-[9px] w-4 h-4 rounded-full flex items-center justify-center font-mono">{unread}</span>}
        </button>
        <button data-testid="new-project-btn" onClick={() => nav("/projects/new")} className="ml-1 px-3 py-1.5 bg-primary text-primary-foreground text-sm font-medium rounded-sm hover:opacity-90 flex items-center gap-1.5">
          <Plus className="w-4 h-4" /> New
        </button>
        <div className="ml-2 pl-3 border-l border-border flex items-center gap-2">
          <div className="w-7 h-7 bg-secondary border border-border rounded-sm flex items-center justify-center font-mono text-xs font-bold uppercase">
            {user?.name?.[0] || "U"}
          </div>
          <div className="hidden md:block text-xs leading-tight">
            <div className="font-medium">{user?.name}</div>
            <div className="text-muted-foreground font-mono">{user?.plan_id}</div>
          </div>
        </div>
      </div>
    </header>
  );
}

export default function DashboardLayout({ children }) {
  return (
    <div className="min-h-screen bg-background">
      <Sidebar />
      <div className="pl-60">
        <Topbar />
        <main className="px-6 py-6 max-w-[1400px]">{children}</main>
      </div>
    </div>
  );
}
