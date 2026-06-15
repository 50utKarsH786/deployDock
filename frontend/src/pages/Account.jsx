import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { api } from "@/lib/api";
import { openRazorpayCheckout, invoicePdfUrl } from "@/lib/razorpay";
import DashboardLayout from "@/components/DashboardLayout";
import { StatusBadge } from "@/components/StatusBadge";
import { useAuth } from "@/contexts/AuthContext";
import {
  Bell, Rocket, Globe, ShoppingCart, CreditCard, ShieldCheck, Calendar,
  AlertCircle, CheckCheck, Loader2, Download, Receipt,
} from "lucide-react";

const ICONS = {
  rocket: Rocket, globe: Globe, "shopping-cart": ShoppingCart,
  "credit-card": CreditCard, "shield-check": ShieldCheck, calendar: Calendar, alert: AlertCircle,
};

const fmtINR = (n) => "₹" + Number(n).toLocaleString("en-IN", { maximumFractionDigits: 2 });

export function Billing() {
  const [sub, setSub] = useState(null);
  const [invoices, setInvoices] = useState([]);
  const [plans, setPlans] = useState([]);
  const [interval, setInterval] = useState("month");
  const [checkingOut, setCheckingOut] = useState(null);
  const [previewInvoice, setPreviewInvoice] = useState(null);
  const [previewData, setPreviewData] = useState(null);
  const { refresh } = useAuth();
  const [params] = useSearchParams();
  const canceled = params.get("canceled");

  const load = async () => {
    const [s, i, p] = await Promise.all([
      api.get("/billing/subscription"),
      api.get("/billing/invoices"),
      api.get("/billing/plans"),
    ]);
    setSub(s.data); setInvoices(i.data); setPlans(p.data);
  };
  useEffect(() => { load(); }, []);

  const choose = async (planId) => {
    if (planId === sub.plan_id) return;
    setCheckingOut(planId);
    if (planId === "free") {
      try {
        await api.post("/billing/upgrade", { plan_id: "free" });
        await refresh(); await load();
      } finally { setCheckingOut(null); }
      return;
    }
    openRazorpayCheckout({
      kind: "plan",
      body: { plan_id: planId, interval },
      onSuccess: async () => {
        setCheckingOut(null);
        await refresh(); await load();
      },
      onFailure: (msg) => {
        setCheckingOut(null);
        if (msg && !msg.toLowerCase().includes("cancel")) alert(msg);
      },
    });
  };

  const openPreview = async (inv) => {
    setPreviewInvoice(inv); setPreviewData(null);
    try {
      const { data } = await api.get(`/invoices/${inv.id}/preview`);
      setPreviewData(data);
    } catch {}
  };

  if (!sub) return <DashboardLayout><div className="text-muted-foreground">Loading...</div></DashboardLayout>;

  return (
    <DashboardLayout>
      <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ billing</div>
      <h1 className="font-display text-3xl font-bold tracking-tighter mt-1 mb-6">Plan &amp; invoices</h1>

      {canceled && (
        <div data-testid="billing-canceled" className="dock-card border-amber-500/40 p-3 mb-4 text-sm">
          <span className="text-amber-500 font-mono text-[10px] tracking-widest">/ CANCELED · </span>
          Checkout was canceled. You weren't charged.
        </div>
      )}

      <div className="dock-card p-5 mb-6">
        <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">Current plan</div>
        <div className="flex items-center gap-3 mt-2">
          <span className="font-display text-2xl font-bold">{sub.plan.name}</span>
          <StatusBadge status={sub.status} />
        </div>
        <div className="text-xs text-muted-foreground font-mono mt-1">
          {sub.plan.price === 0 ? "Free forever" : `${fmtINR(sub.plan.price)}/mo · billed in INR · via Razorpay`}
        </div>
      </div>

      <div className="flex items-center justify-between mb-3">
        <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ change plan</div>
        <div className="inline-flex border border-border rounded-sm overflow-hidden text-xs font-mono">
          <button data-testid="interval-month" onClick={() => setInterval("month")} className={`px-3 py-1.5 ${interval === "month" ? "bg-primary text-primary-foreground" : "text-muted-foreground"}`}>MONTHLY</button>
          <button data-testid="interval-year" onClick={() => setInterval("year")} className={`px-3 py-1.5 ${interval === "year" ? "bg-primary text-primary-foreground" : "text-muted-foreground"}`}>YEARLY <span className="ml-1 text-[9px] tracking-widest opacity-80">−20%</span></button>
        </div>
      </div>

      <div className="grid md:grid-cols-3 gap-3 mb-8">
        {plans.map((p) => {
          const isCurrent = p.id === sub.plan_id;
          const monthly = interval === "year" ? Math.round(p.price_yearly / 12) : p.price;
          return (
            <div key={p.id} className={`dock-card p-5 ${isCurrent ? "border-primary" : ""}`}>
              <div className="flex items-center justify-between">
                <div className="font-display text-lg font-semibold">{p.name}</div>
                {isCurrent && <span className="text-[10px] font-mono text-primary">CURRENT</span>}
              </div>
              <div className="mt-2">
                <span className="font-display text-3xl font-bold">{fmtINR(monthly)}</span>
                <span className="text-sm text-muted-foreground">/mo</span>
              </div>
              {p.price > 0 && interval === "year" && (
                <div className="text-[10px] text-muted-foreground font-mono mt-1">{fmtINR(p.price_yearly)} billed yearly · incl. 18% GST</div>
              )}
              {p.price > 0 && interval === "month" && (
                <div className="text-[10px] text-muted-foreground font-mono mt-1">incl. 18% GST</div>
              )}
              <ul className="mt-4 space-y-1.5 text-xs text-muted-foreground font-mono">
                {p.features.slice(0, 4).map((f) => <li key={f}>· {f}</li>)}
              </ul>
              {!isCurrent && (
                <button data-testid={`upgrade-${p.id}`} disabled={checkingOut === p.id}
                  onClick={() => choose(p.id)}
                  className="mt-4 w-full bg-primary text-primary-foreground py-2 rounded-sm text-sm font-medium disabled:opacity-50 flex items-center justify-center gap-2">
                  {checkingOut === p.id && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
                  {p.price === 0 ? `Switch to ${p.name}` : `Pay via Razorpay — ${fmtINR(monthly)}/mo`}
                </button>
              )}
            </div>
          );
        })}
      </div>

      <div className="flex items-center justify-between mb-2">
        <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ invoice history</div>
        <div className="text-[10px] font-mono text-muted-foreground">GST-compliant tax invoices</div>
      </div>
      <div className="dock-card divide-y divide-border">
        {invoices.length === 0 ? (
          <div className="px-4 py-8 text-center text-sm text-muted-foreground">No invoices yet.</div>
        ) : invoices.map((i) => (
          <div key={i.id} className="px-4 py-3 flex items-center justify-between gap-3">
            <div className="min-w-0">
              <div className="font-mono text-sm truncate">{i.description}</div>
              <div className="text-[10px] text-muted-foreground font-mono mt-0.5">
                {i.number ? `${i.number} · ` : ""}{new Date(i.created_at).toLocaleDateString()} · {i.type}
              </div>
            </div>
            <div className="flex items-center gap-3 shrink-0">
              <span className="font-mono">{i.currency === "INR" ? fmtINR(i.amount) : `$${i.amount.toFixed(2)}`}</span>
              <StatusBadge status={i.status} />
              <button data-testid={`invoice-preview-${i.id}`} onClick={() => openPreview(i)}
                className="text-xs border border-border px-2 py-1 rounded-sm hover:bg-secondary flex items-center gap-1"
                title="View GST breakdown">
                <Receipt className="w-3.5 h-3.5" />
              </button>
              <a data-testid={`invoice-pdf-${i.id}`} href={invoicePdfUrl(i.id)} target="_blank" rel="noreferrer"
                className="text-xs bg-primary text-primary-foreground px-2 py-1 rounded-sm flex items-center gap-1"
                title="Download GST invoice PDF">
                <Download className="w-3.5 h-3.5" /> PDF
              </a>
            </div>
          </div>
        ))}
      </div>

      {/* GST preview drawer */}
      {previewInvoice && (
        <div className="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm flex justify-end" onClick={() => setPreviewInvoice(null)}>
          <div className="w-full max-w-md bg-card border-l border-border h-full overflow-y-auto p-6" onClick={(e) => e.stopPropagation()}>
            <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ tax invoice</div>
            <h2 className="font-display text-2xl font-bold tracking-tighter">
              {previewInvoice.number || previewInvoice.id.slice(0, 8).toUpperCase()}
            </h2>
            <div className="text-sm text-muted-foreground mt-1">{previewInvoice.description}</div>

            {!previewData ? (
              <div className="mt-6 text-muted-foreground text-sm flex items-center gap-2"><Loader2 className="w-4 h-4 animate-spin" /> Computing GST...</div>
            ) : (
              <div className="mt-6 space-y-4">
                <div className="dock-card p-4 font-mono text-xs space-y-1.5">
                  <div className="text-[10px] uppercase tracking-widest text-muted-foreground">From</div>
                  <div className="font-medium">{previewData.company.name}</div>
                  <div className="text-muted-foreground">{previewData.company.state}</div>
                  {previewData.company.gstin && <div>GSTIN: {previewData.company.gstin}</div>}
                </div>

                <div className="dock-card p-4 font-mono text-xs">
                  <div className="flex justify-between py-1"><span className="text-muted-foreground">HSN/SAC</span><span>{previewData.hsn}</span></div>
                  <div className="flex justify-between py-1"><span className="text-muted-foreground">Taxable value</span><span>{fmtINR(previewData.tax.taxable)}</span></div>
                  {previewData.tax.inter_state ? (
                    <div className="flex justify-between py-1"><span className="text-muted-foreground">IGST @ {(previewData.tax.rate * 100).toFixed(0)}%</span><span>{fmtINR(previewData.tax.igst)}</span></div>
                  ) : (
                    <>
                      <div className="flex justify-between py-1"><span className="text-muted-foreground">CGST @ {(previewData.tax.rate * 50).toFixed(0)}%</span><span>{fmtINR(previewData.tax.cgst)}</span></div>
                      <div className="flex justify-between py-1"><span className="text-muted-foreground">SGST @ {(previewData.tax.rate * 50).toFixed(0)}%</span><span>{fmtINR(previewData.tax.sgst)}</span></div>
                    </>
                  )}
                  <div className="flex justify-between py-2 mt-1 border-t border-border text-sm">
                    <span className="font-semibold">Grand total</span>
                    <span className="font-semibold">{fmtINR(previewData.tax.gross)}</span>
                  </div>
                  <div className="text-[10px] text-muted-foreground mt-2">
                    {previewData.tax.inclusive ? "GST inclusive pricing" : "GST added at checkout"}
                  </div>
                </div>

                <a href={invoicePdfUrl(previewInvoice.id)} target="_blank" rel="noreferrer"
                  className="block text-center bg-primary text-primary-foreground py-2 rounded-sm text-sm font-medium">
                  Download tax invoice PDF
                </a>
              </div>
            )}
          </div>
        </div>
      )}
    </DashboardLayout>
  );
}

export function BillingSuccess() {
  // Legacy Stripe redirect target; kept as a courteous redirect to /billing.
  const nav = useNavigate();
  useEffect(() => { const t = setTimeout(() => nav("/billing"), 800); return () => clearTimeout(t); }, [nav]);
  return (
    <DashboardLayout>
      <div className="text-center text-muted-foreground py-20 text-sm">Redirecting to billing…</div>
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
  useEffect(() => { load(); }, []);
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
        <div><div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">Name</div><div className="font-medium mt-1">{user.name}</div></div>
        <div><div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">Email</div><div className="font-mono text-sm mt-1">{user.email}</div></div>
        <div><div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">Role</div><div className="font-mono text-sm mt-1 uppercase">{user.role}</div></div>
        <div><div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">Plan</div><div className="font-mono text-sm mt-1 uppercase">{user.plan_id}</div></div>
        <div><div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">User ID</div><div className="font-mono text-xs mt-1 text-muted-foreground">{user.id}</div></div>
      </div>
    </DashboardLayout>
  );
}
