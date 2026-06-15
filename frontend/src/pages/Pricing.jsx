import { Link } from "react-router-dom";
import { useState } from "react";
import { Anchor, Check, ArrowLeft } from "lucide-react";

const PLANS = [
  { id: "free", name: "Free", monthly: 0, yearly: 0, tagline: "Start shipping today",
    features: ["5 projects", "200 deployments / mo", "1 custom domain", "deploydock.app subdomains", "Community support"] },
  { id: "pro", name: "Pro", monthly: 699, yearly: 6710, tagline: "For indie hackers", highlighted: true,
    features: ["25 projects", "5,000 deployments / mo", "25 custom domains", "Preview environments", "Priority builds", "Email support"] },
  { id: "business", name: "Business", monthly: 2499, yearly: 23990, tagline: "For growing teams",
    features: ["Unlimited everything", "SSO + audit logs", "99.99% SLA", "Dedicated support", "Compliance ready", "Advanced RBAC"] },
];

const fmtINR = (n) => "₹" + Number(n).toLocaleString("en-IN");

export default function Pricing() {
  const [interval, setInterval] = useState("month");
  return (
    <div className="min-h-screen">
      <header className="border-b border-border h-16 flex items-center px-6 max-w-6xl mx-auto">
        <Link to="/" className="flex items-center gap-2"><div className="w-7 h-7 bg-primary flex items-center justify-center rounded-sm"><Anchor className="w-4 h-4 text-primary-foreground" /></div><span className="font-display font-bold">DeployDock</span></Link>
        <Link to="/" className="ml-auto text-sm text-muted-foreground flex items-center gap-1"><ArrowLeft className="w-4 h-4" /> Back</Link>
      </header>
      <div className="max-w-6xl mx-auto px-6 py-16">
        <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ pricing</div>
        <h1 className="font-display text-4xl md:text-6xl font-bold tracking-tighter mt-2">Affordable.<br />Built for builders.</h1>
        <p className="text-muted-foreground mt-4 max-w-xl">Priced in INR. 5 free projects on the free plan. Pay only when you outgrow it.</p>

        <div className="mt-8 inline-flex border border-border rounded-sm overflow-hidden text-xs font-mono">
          <button data-testid="pricing-month" onClick={() => setInterval("month")} className={`px-4 py-2 ${interval === "month" ? "bg-primary text-primary-foreground" : "text-muted-foreground"}`}>MONTHLY</button>
          <button data-testid="pricing-year" onClick={() => setInterval("year")} className={`px-4 py-2 ${interval === "year" ? "bg-primary text-primary-foreground" : "text-muted-foreground"}`}>YEARLY <span className="ml-1 text-[9px] tracking-widest opacity-80">−20%</span></button>
        </div>

        <div className="mt-8 grid md:grid-cols-3 gap-4">
          {PLANS.map((p) => {
            const monthly = interval === "year" ? Math.round(p.yearly / 12) : p.monthly;
            return (
              <div key={p.id} data-testid={`pricing-plan-${p.id}`} className={`dock-card p-7 flex flex-col ${p.highlighted ? "border-primary" : ""}`}>
                {p.highlighted && <span className="text-[10px] font-mono tracking-widest text-primary mb-2">/ MOST POPULAR</span>}
                <div className="font-display text-2xl font-bold">{p.name}</div>
                <div className="text-sm text-muted-foreground">{p.tagline}</div>
                <div className="mt-6 flex items-baseline gap-1">
                  <span className="font-display text-5xl font-bold tracking-tighter">{fmtINR(monthly)}</span>
                  <span className="text-sm text-muted-foreground">/mo</span>
                </div>
                {p.monthly > 0 && interval === "year" && (
                  <div className="text-[10px] text-muted-foreground font-mono mt-1">{fmtINR(p.yearly)} billed yearly</div>
                )}
                <ul className="mt-6 space-y-2.5 text-sm flex-1">
                  {p.features.map((f) => <li key={f} className="flex gap-2"><Check className="w-4 h-4 text-primary shrink-0 mt-0.5" /> {f}</li>)}
                </ul>
                <Link to={p.id === "free" ? "/signup" : "/billing"} className={`mt-7 text-center py-2.5 rounded-sm font-medium ${p.highlighted ? "bg-primary text-primary-foreground" : "border border-border hover:bg-secondary"}`}>{p.monthly === 0 ? "Start free" : "Choose " + p.name}</Link>
              </div>
            );
          })}
        </div>

        <p className="text-xs font-mono text-muted-foreground mt-8">All payments processed securely via Stripe. Cancel anytime. GST/VAT shown at checkout.</p>
      </div>
    </div>
  );
}
