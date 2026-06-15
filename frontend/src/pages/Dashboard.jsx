import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "@/lib/api";
import DashboardLayout from "@/components/DashboardLayout";
import { StatusBadge } from "@/components/StatusBadge";
import { Rocket, Globe, FolderGit2, ShoppingBag, ArrowUpRight, GitCommit, ShieldCheck } from "lucide-react";

function StatCard({ label, value, sub, icon: Icon, accent }) {
  return (
    <div data-testid={`stat-${label.toLowerCase().replace(/\s/g, "-")}`} className="dock-card p-5">
      <div className="flex items-start justify-between">
        <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">{label}</div>
        <Icon className={`w-4 h-4 ${accent || "text-muted-foreground"}`} />
      </div>
      <div className="mt-3 font-display text-4xl font-bold tracking-tighter">{value}</div>
      {sub && <div className="mt-1 text-xs text-muted-foreground font-mono">{sub}</div>}
    </div>
  );
}

export default function Dashboard() {
  const [data, setData] = useState(null);
  useEffect(() => { api.get("/dashboard/summary").then(r => setData(r.data)); }, []);

  if (!data) return <DashboardLayout><div className="text-muted-foreground">Loading dock...</div></DashboardLayout>;

  return (
    <DashboardLayout>
      <div className="mb-6">
        <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ command deck</div>
        <h1 className="font-display text-3xl md:text-4xl font-bold tracking-tighter mt-1">Welcome back, captain.</h1>
        <p className="text-sm text-muted-foreground mt-1">Here's what's shipping today.</p>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-px bg-border border border-border mb-8">
        <div className="bg-card"><StatCard label="Projects" value={data.stats.projects} icon={FolderGit2} /></div>
        <div className="bg-card"><StatCard label="Deployments" value={data.stats.deployments} sub={`${data.stats.successful} success / ${data.stats.failed} failed`} icon={Rocket} accent="text-emerald-500" /></div>
        <div className="bg-card"><StatCard label="Domains" value={data.stats.domains} icon={Globe} /></div>
        <div className="bg-card"><StatCard label="Purchased" value={data.stats.purchased} icon={ShoppingBag} accent="text-primary" /></div>
      </div>

      <div className="grid lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 dock-card">
          <div className="px-4 py-3 border-b border-border flex items-center justify-between">
            <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ recent deployments</div>
            <Link to="/deployments" className="text-xs text-primary flex items-center gap-1">View all <ArrowUpRight className="w-3 h-3" /></Link>
          </div>
          <div className="divide-y divide-border">
            {data.recent_deployments.map((d) => (
              <div key={d.id} data-testid={`recent-dep-${d.id}`} className="px-4 py-3 flex items-center gap-3 hover:bg-secondary/40">
                <StatusBadge status={d.status} />
                <div className="flex-1 min-w-0">
                  <div className="font-mono text-xs text-muted-foreground"><GitCommit className="w-3 h-3 inline" /> {d.commit_sha} <span className="text-foreground">{d.commit_message}</span></div>
                  <div className="text-xs text-muted-foreground mt-0.5 font-mono">{d.framework} · {d.duration_sec}s · {new Date(d.created_at).toLocaleString()}</div>
                </div>
                <Link to={`/deployments/${d.id}`} className="text-xs text-primary">Logs</Link>
              </div>
            ))}
          </div>
        </div>

        <div className="dock-card">
          <div className="px-4 py-3 border-b border-border text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ domain health</div>
          <div className="divide-y divide-border">
            {data.domain_health.map((d) => (
              <div key={d.id} className="px-4 py-3 flex items-center justify-between">
                <div>
                  <div className="font-mono text-sm">{d.domain}</div>
                  <div className="text-[10px] text-muted-foreground font-mono mt-0.5">{d.project_name} · SSL {d.ssl_status}</div>
                </div>
                <StatusBadge status={d.verification_status} />
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="mt-6 dock-card">
        <div className="px-4 py-3 border-b border-border text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ recent projects</div>
        <div className="grid md:grid-cols-2 lg:grid-cols-4 divide-x divide-y md:divide-y-0 divide-border">
          {data.recent_projects.map((p) => (
            <Link to={`/projects/${p.id}`} key={p.id} data-testid={`project-card-${p.slug}`} className="p-4 hover:bg-secondary/40">
              <div className="flex items-start justify-between">
                <div className="font-display font-semibold">{p.name}</div>
                <StatusBadge status={p.latest_status} />
              </div>
              <div className="text-xs text-muted-foreground font-mono mt-2">{p.framework}</div>
              <div className="text-xs text-primary font-mono mt-1">{p.primary_domain}</div>
            </Link>
          ))}
        </div>
      </div>
    </DashboardLayout>
  );
}
