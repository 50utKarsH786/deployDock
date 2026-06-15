import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import DashboardLayout from "@/components/DashboardLayout";
import { StatusBadge } from "@/components/StatusBadge";
import { useAuth } from "@/contexts/AuthContext";
import { Bell, Rocket, Globe, ShoppingCart, CreditCard, ShieldCheck, Calendar, AlertCircle, Check, CheckCheck } from "lucide-react";

const ICONS = { rocket: Rocket, globe: Globe, "shopping-cart": ShoppingCart, "credit-card": CreditCard, "shield-check": ShieldCheck, calendar: Calendar, alert: AlertCircle };

export function Billing() {
  const [sub, setSub] = useState(null);
  const [invoices, setInvoices] = useState([]);
  const [plans, setPlans] = useState([]);
  const { refresh } = useAuth();
  const load = async () => {
    const [s, i, p] = await Promise.all([api.get("/billing/subscription"), api.get("/billing/invoices"), api.get("/billing/plans")]);
    setSub(s.data); setInvoices(i.data); setPlans(p.data);
  };
  useEffect(load, []);
  const upgrade = async (id) => { await api.post("/billing/upgrade", { plan_id: id }); await refresh(); load(); };
  if (!sub) return <DashboardLayout><div className="text-muted-foreground">Loading...</div></DashboardLayout>;

  return (
    <DashboardLayout>
      <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ billing</div>
      <h1 className="font-display text-3xl font-bold tracking-tighter mt-1 mb-6">Plan &amp; invoices</h1>

      <div className="dock-card p-5 mb-6">
        <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">Current plan</div>
        <div className="flex items-center gap-3 mt-2"><span className="font-display text-2xl font-bold">{sub.plan.name}</span><StatusBadge status={sub.status} /></div>
        <div className="text-xs text-muted-foreground font-mono mt-1">${sub.plan.price}/mo · {sub.plan.features.length} features included</div>
      </div>

      <div className="grid md:grid-cols-3 gap-3 mb-8">
        {plans.map((p) => (
          <div key={p.id} className={`dock-card p-5 ${p.id === sub.plan_id ? "border-primary" : ""}`}>
            <div className="flex items-center justify-between">
              <div className="font-display text-lg font-semibold">{p.name}</div>
              {p.id === sub.plan_id && <span className="text-[10px] font-mono text-primary">CURRENT</span>}
            </div>
            <div className="mt-2"><span className="font-display text-3xl font-bold">${p.price}</span><span className="text-sm text-muted-foreground">/mo</span></div>
            <ul className="mt-4 space-y-1.5 text-xs text-muted-foreground font-mono">
              {p.features.slice(0, 4).map((f) => <li key={f}>· {f}</li>)}
            </ul>
            {p.id !== sub.plan_id && (
              <button data-testid={`upgrade-${p.id}`} onClick={() => upgrade(p.id)} className="mt-4 w-full bg-primary text-primary-foreground py-2 rounded-sm text-sm font-medium">Switch to {p.name}</button>
            )}
          </div>
        ))}
      </div>

      <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground mb-2">/ invoice history</div>
      <div className="dock-card divide-y divide-border">
        {invoices.map((i) => (
          <div key={i.id} className="px-4 py-3 flex items-center justify-between">
            <div>
              <div className="font-mono text-sm">{i.description}</div>
              <div className="text-[10px] text-muted-foreground font-mono mt-0.5">{new Date(i.created_at).toLocaleDateString()} · {i.type}</div>
            </div>
            <div className="flex items-center gap-3">
              <span className="font-mono">${i.amount.toFixed(2)}</span>
              <StatusBadge status={i.status} />
            </div>
          </div>
        ))}
      </div>
    </DashboardLayout>
  );
}

export function Notifications() {
  const [data, setData] = useState({ items: [], unread: 0 });
  const [activity, setActivity] = useState([]);
  const load = async () => {
    const [n, a] = await Promise.all([api.get("/notifications"), api.get("/activity")]);
    setData(n.data); setActivity(a.data);
  };
  useEffect(load, []);
  return (
    <DashboardLayout>
      <div className="flex items-end justify-between mb-6">
        <div>
          <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ notifications</div>
          <h1 className="font-display text-3xl font-bold tracking-tighter mt-1">Activity feed</h1>
        </div>
        <button data-testid="mark-all-read" onClick={() => api.post("/notifications/read-all").then(load)} className="text-xs border border-border px-3 py-1.5 rounded-sm hover:bg-secondary flex items-center gap-1"><CheckCheck className="w-3.5 h-3.5" /> Mark all read</button>
      </div>
      <div className="grid lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 dock-card divide-y divide-border">
          {data.items.length === 0 ? (
            <div className="p-8 text-center text-muted-foreground text-sm">No notifications yet.</div>
          ) : data.items.map((n) => {
            const Icon = ICONS[n.icon] || Bell;
            return (
              <button key={n.id} onClick={() => api.post(`/notifications/${n.id}/read`).then(load)} className={`w-full text-left px-4 py-3 flex items-start gap-3 hover:bg-secondary/40 ${!n.read ? "bg-primary/5" : ""}`}>
                <div className={`w-8 h-8 rounded-sm flex items-center justify-center border ${!n.read ? "border-primary text-primary" : "border-border text-muted-foreground"}`}><Icon className="w-4 h-4" /></div>
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-medium">{n.title}</div>
                  <div className="text-xs text-muted-foreground mt-0.5">{n.body}</div>
                  <div className="text-[10px] text-muted-foreground font-mono mt-1">{new Date(n.created_at).toLocaleString()}</div>
                </div>
                {!n.read && <div className="w-1.5 h-1.5 rounded-full bg-primary mt-2" />}
              </button>
            );
          })}
        </div>
        <div className="dock-card">
          <div className="px-4 py-3 border-b border-border text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ activity timeline</div>
          <div className="divide-y divide-border">
            {activity.map((a) => (
              <div key={a.id} className="px-4 py-3">
                <div className="text-xs font-mono text-primary">{a.action}</div>
                <div className="text-sm">{a.target}</div>
                <div className="text-[10px] text-muted-foreground font-mono mt-0.5">{new Date(a.created_at).toLocaleString()}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}

export function Settings() {
  const { user } = useAuth();
  if (!user) return null;
  return (
    <DashboardLayout>
      <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ settings</div>
      <h1 className="font-display text-3xl font-bold tracking-tighter mt-1 mb-6">Account settings</h1>
      <div className="dock-card p-6 max-w-xl space-y-4">
        <div>
          <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">Name</div>
          <div className="font-medium mt-1">{user.name}</div>
        </div>
        <div>
          <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">Email</div>
          <div className="font-mono text-sm mt-1">{user.email}</div>
        </div>
        <div>
          <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">Role</div>
          <div className="font-mono text-sm mt-1 uppercase">{user.role}</div>
        </div>
        <div>
          <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">Plan</div>
          <div className="font-mono text-sm mt-1 uppercase">{user.plan_id}</div>
        </div>
        <div>
          <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">User ID</div>
          <div className="font-mono text-xs mt-1 text-muted-foreground">{user.id}</div>
        </div>
      </div>
    </DashboardLayout>
  );
}
