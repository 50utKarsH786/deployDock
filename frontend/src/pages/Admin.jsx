import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import DashboardLayout from "@/components/DashboardLayout";
import { StatusBadge } from "@/components/StatusBadge";
import { Users, Rocket, Globe, ShoppingBag, AlertTriangle, DollarSign, FolderGit2 } from "lucide-react";

function Stat({ label, value, icon: Icon, accent }) {
  return (
    <div className="dock-card p-5">
      <div className="flex items-start justify-between">
        <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">{label}</div>
        <Icon className={`w-4 h-4 ${accent || "text-muted-foreground"}`} />
      </div>
      <div className="mt-3 font-display text-3xl font-bold tracking-tighter">{value}</div>
    </div>
  );
}

export function AdminOverview() {
  const [data, setData] = useState(null);
  const [activity, setActivity] = useState([]);
  useEffect(() => {
    api.get("/admin/overview").then(r => setData(r.data));
    api.get("/admin/activity").then(r => setActivity(r.data));
  }, []);
  if (!data) return <DashboardLayout><div className="text-muted-foreground">Loading admin data...</div></DashboardLayout>;
  return (
    <DashboardLayout>
      <div className="text-[10px] font-mono uppercase tracking-widest text-primary">/ admin · platform health</div>
      <h1 className="font-display text-3xl font-bold tracking-tighter mt-1 mb-6">Platform overview</h1>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-px bg-border border border-border mb-6">
        <Stat label="Users" value={data.stats.users} icon={Users} />
        <Stat label="Projects" value={data.stats.projects} icon={FolderGit2} />
        <Stat label="Deployments" value={data.stats.deployments} icon={Rocket} />
        <Stat label="Failed deploys" value={data.stats.failed_deployments} icon={AlertTriangle} accent="text-red-500" />
        <Stat label="Connected domains" value={data.stats.connected_domains} icon={Globe} />
        <Stat label="Purchased domains" value={data.stats.purchased_domains} icon={ShoppingBag} />
        <Stat label="Revenue (USD)" value={`$${data.stats.revenue_usd}`} icon={DollarSign} accent="text-primary" />
        <Stat label="Expiring (60d)" value={data.expiring_domains.length} icon={AlertTriangle} accent="text-amber-500" />
      </div>

      <div className="grid lg:grid-cols-2 gap-4">
        <div className="dock-card">
          <div className="px-4 py-3 border-b border-border text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ domains expiring soon</div>
          <div className="divide-y divide-border">
            {data.expiring_domains.length === 0 ? (
              <div className="p-6 text-center text-sm text-muted-foreground">All clear.</div>
            ) : data.expiring_domains.map((d, i) => (
              <div key={i} className="px-4 py-3 flex items-center justify-between">
                <span className="font-mono text-sm">{d.domain}</span>
                <span className="text-xs font-mono text-amber-500">{Math.ceil((new Date(d.expires_at) - Date.now()) / 86400000)}d</span>
              </div>
            ))}
          </div>
        </div>
        <div className="dock-card">
          <div className="px-4 py-3 border-b border-border text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ audit log</div>
          <div className="divide-y divide-border max-h-96 overflow-y-auto">
            {activity.map((a) => (
              <div key={a.id} className="px-4 py-2.5">
                <div className="font-mono text-xs text-primary">{a.action}</div>
                <div className="text-sm">{a.target}</div>
                <div className="text-[10px] text-muted-foreground font-mono">{new Date(a.created_at).toLocaleString()}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}

export function AdminUsers() {
  const [users, setUsers] = useState([]);
  useEffect(() => { api.get("/admin/users").then(r => setUsers(r.data)); }, []);
  return (
    <DashboardLayout>
      <div className="text-[10px] font-mono uppercase tracking-widest text-primary">/ admin · users</div>
      <h1 className="font-display text-3xl font-bold tracking-tighter mt-1 mb-6">User management</h1>
      <div className="dock-card overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">
            <tr className="border-b border-border">
              <th className="text-left px-4 py-3">User</th><th className="text-left px-4 py-3">Email</th>
              <th className="text-left px-4 py-3">Role</th><th className="text-left px-4 py-3">Plan</th>
              <th className="text-left px-4 py-3">Projects</th><th className="text-left px-4 py-3">Domains</th>
              <th className="text-left px-4 py-3">Joined</th>
            </tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id} className="border-b border-border last:border-0 hover:bg-secondary/30">
                <td className="px-4 py-3 font-medium">{u.name}</td>
                <td className="px-4 py-3 font-mono text-xs">{u.email}</td>
                <td className="px-4 py-3"><StatusBadge status={u.role === "admin" ? "active" : "verified"} label={u.role.toUpperCase()} /></td>
                <td className="px-4 py-3 font-mono text-xs uppercase">{u.plan_id}</td>
                <td className="px-4 py-3 font-mono">{u.projects}</td>
                <td className="px-4 py-3 font-mono">{u.domains}</td>
                <td className="px-4 py-3 font-mono text-xs text-muted-foreground">{new Date(u.created_at).toLocaleDateString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </DashboardLayout>
  );
}
