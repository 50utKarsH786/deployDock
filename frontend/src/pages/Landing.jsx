import { Link } from "react-router-dom";
import { Anchor, Github, Globe, Rocket, ShieldCheck, Zap, Network, ArrowRight, Check, ChevronDown } from "lucide-react";
import { useState } from "react";

const PLANS = [
  { id: "free", name: "Free", price: 0, tagline: "Start shipping today",
    features: ["5 projects", "200 deployments / mo", "1 custom domain", "deploydock.app subdomains", "Community support"] },
  { id: "pro", name: "Pro", price: 699, tagline: "For indie hackers", highlighted: true,
    features: ["25 projects", "5,000 deployments / mo", "25 custom domains", "Preview environments", "Priority builds", "Email support"] },
  { id: "business", name: "Business", price: 2499, tagline: "For growing teams",
    features: ["Unlimited everything", "SSO + audit logs", "99.99% SLA", "Dedicated support", "Compliance ready", "Advanced RBAC"] },
];

const FAQS = [
  { q: "How is DeployDock different from a regular host?",
    a: "We bundle deploys + domain registration + DNS + SSL into one workflow. Buy a domain, attach it, and ship — no five-tab dance between registrar, DNS, and host." },
  { q: "Can I bring my own domain?",
    a: "Yes. Attach any domain you already own. We generate the DNS records, verify with TXT/CNAME, then issue SSL automatically." },
  { q: "Do you support GitHub deploys?",
    a: "Yes — push to main, get a deployment. Preview URLs for every PR on Pro and Business plans." },
  { q: "What frameworks work?",
    a: "Next.js, React, Vue, Svelte, Astro, Nuxt, Remix, FastAPI, Express, Django — and anything that builds to static assets or runs on Node/Python." },
  { q: "Can I transfer domains in or out?",
    a: "Transfers in are one click. Transfer-out auth codes are generated instantly on request." },
];

export default function Landing() {
  const [open, setOpen] = useState(null);
  return (
    <div className="min-h-screen bg-background text-foreground">
      {/* Header */}
      <header className="border-b border-border sticky top-0 z-20 bg-background/80 backdrop-blur-md">
        <div className="max-w-6xl mx-auto flex items-center justify-between px-6 h-16">
          <Link to="/" data-testid="brand-link" className="flex items-center gap-2">
            <div className="w-7 h-7 bg-primary flex items-center justify-center rounded-sm"><Anchor className="w-4 h-4 text-primary-foreground" /></div>
            <span className="font-display font-bold text-lg">DeployDock</span>
          </Link>
          <nav className="hidden md:flex items-center gap-6 text-sm text-muted-foreground">
            <a href="#features" className="hover:text-foreground">Features</a>
            <a href="#pricing" className="hover:text-foreground">Pricing</a>
            <a href="#faq" className="hover:text-foreground">FAQ</a>
            <a href="https://github.com" className="hover:text-foreground flex items-center gap-1"><Github className="w-4 h-4" /> GitHub</a>
          </nav>
          <div className="flex items-center gap-2">
            <Link to="/login" data-testid="header-login" className="text-sm px-3 py-1.5 hover:text-foreground text-muted-foreground">Sign in</Link>
            <Link to="/signup" data-testid="header-signup" className="text-sm px-3 py-1.5 bg-primary text-primary-foreground rounded-sm font-medium">Start free</Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="relative border-b border-border overflow-hidden">
        <div className="absolute inset-0 grid-bg opacity-30" />
        <div className="relative max-w-6xl mx-auto px-6 py-24 md:py-32 grid md:grid-cols-12 gap-8">
          <div className="md:col-span-8">
            <div className="inline-flex items-center gap-2 text-xs font-mono uppercase tracking-widest text-muted-foreground border border-border px-2 py-1 rounded-sm mb-8">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 pulse-dot text-emerald-500" />
              v2.0 — Domain marketplace is live
            </div>
            <h1 className="font-display text-5xl md:text-7xl font-bold tracking-tighter leading-[0.95]">
              Deploy &amp; own your<br />
              <span className="text-primary">infrastructure</span> from<br />
              one console.
            </h1>
            <p className="mt-6 text-lg text-muted-foreground max-w-xl leading-relaxed">
              DeployDock is the engineering dock for indie hackers and small teams. Ship from GitHub, attach domains in seconds, and run DNS + SSL from one place. Stop jumping between five vendors.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <Link to="/signup" data-testid="hero-cta" className="bg-primary text-primary-foreground px-5 py-3 rounded-sm font-semibold flex items-center gap-2 hover:opacity-90">
                Deploy your first project <ArrowRight className="w-4 h-4" />
              </Link>
              <Link to="/login" data-testid="hero-demo" className="border border-border px-5 py-3 rounded-sm font-semibold hover:bg-secondary">
                Try the live demo
              </Link>
            </div>
            <div className="mt-6 text-xs font-mono text-muted-foreground">
              Demo creds: <span className="text-foreground">alex@deploydock.io</span> / <span className="text-foreground">Demo@DeployDock2026</span>
            </div>
          </div>

          {/* status panel */}
          <div className="md:col-span-4 dock-card p-0 self-start">
            <div className="px-4 py-2 border-b border-border flex items-center justify-between">
              <span className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ live dock</span>
              <span className="text-[10px] font-mono text-emerald-500">● ONLINE</span>
            </div>
            <div className="p-4 space-y-3 text-sm">
              {[
                { n: "nimbus.shop", s: "ACTIVE", c: "text-emerald-500" },
                { n: "app.getpulse.io", s: "ACTIVE", c: "text-emerald-500" },
                { n: "docs.lumen.dev", s: "BUILDING", c: "text-amber-500" },
                { n: "api.cargoship.app", s: "VALIDATING", c: "text-amber-500" },
                { n: "staging.lumen.dev", s: "PENDING", c: "text-sky-500" },
              ].map((row) => (
                <div key={row.n} className="flex items-center justify-between font-mono text-xs">
                  <span>{row.n}</span>
                  <span className={`${row.c} text-[10px] tracking-widest`}>● {row.s}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="border-b border-border">
        <div className="max-w-6xl mx-auto px-6 py-24">
          <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ 01 — capabilities</div>
          <h2 className="font-display text-3xl md:text-5xl font-bold tracking-tight mt-3 max-w-3xl">Everything between <span className="text-primary">git push</span> and your customers.</h2>
          <div className="mt-12 grid md:grid-cols-3 gap-px bg-border border border-border">
            {[
              { i: Rocket, t: "Zero-config deploys", d: "Connect GitHub, pick a framework, ship. Preview environments, redeploys, instant rollbacks." },
              { i: Globe, t: "Domain marketplace", d: "Search across 10+ TLDs, buy in one click, renew on autopilot, transfer in and out." },
              { i: Network, t: "DNS as code", d: "A, AAAA, CNAME, TXT, MX — all in one panel. Copy-to-clipboard records, DNSSEC ready." },
              { i: ShieldCheck, t: "Automatic SSL", d: "TXT/CNAME verification, certs issued in seconds, renewed forever. Visible health states." },
              { i: Zap, t: "Build pipelines", d: "Async builders simulate real CI: queue, build, deploy with full streaming logs." },
              { i: ShieldCheck, t: "Admin & audit", d: "Full audit log, user management, revenue tracking, expiring-domain alerts." },
            ].map((f, idx) => (
              <div key={idx} className="bg-card p-7 hover:bg-secondary/30 transition-colors">
                <f.i className="w-5 h-5 text-primary mb-4" />
                <div className="font-display text-lg font-semibold">{f.t}</div>
                <p className="mt-2 text-sm text-muted-foreground leading-relaxed">{f.d}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Pricing */}
      <section id="pricing" className="border-b border-border">
        <div className="max-w-6xl mx-auto px-6 py-24">
          <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ 02 — pricing</div>
          <h2 className="font-display text-3xl md:text-5xl font-bold tracking-tight mt-3">Honest pricing. No surprises.</h2>
          <div className="mt-12 grid md:grid-cols-3 gap-4">
            {PLANS.map((p) => (
              <div key={p.id} data-testid={`plan-${p.id}`} className={`dock-card p-7 flex flex-col ${p.highlighted ? "border-primary" : ""}`}>
                {p.highlighted && <span className="text-[10px] font-mono tracking-widest text-primary mb-2">/ MOST POPULAR</span>}
                <div className="font-display text-2xl font-bold">{p.name}</div>
                <div className="text-sm text-muted-foreground">{p.tagline}</div>
                <div className="mt-6 flex items-baseline gap-1">
                  <span className="font-display text-5xl font-bold tracking-tighter">₹{p.price.toLocaleString("en-IN")}</span>
                  <span className="text-sm text-muted-foreground">/mo</span>
                </div>
                <ul className="mt-6 space-y-2.5 text-sm flex-1">
                  {p.features.map((f) => (
                    <li key={f} className="flex items-start gap-2"><Check className="w-4 h-4 text-primary shrink-0 mt-0.5" /> {f}</li>
                  ))}
                </ul>
                <Link to="/signup" data-testid={`plan-cta-${p.id}`} className={`mt-7 text-center py-2.5 rounded-sm font-medium ${p.highlighted ? "bg-primary text-primary-foreground" : "border border-border hover:bg-secondary"}`}>
                  {p.price === 0 ? "Start free" : "Choose " + p.name}
                </Link>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* FAQ */}
      <section id="faq" className="border-b border-border">
        <div className="max-w-3xl mx-auto px-6 py-24">
          <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ 03 — questions</div>
          <h2 className="font-display text-3xl md:text-5xl font-bold tracking-tight mt-3">Frequently asked.</h2>
          <div className="mt-10 divide-y divide-border border-t border-b border-border">
            {FAQS.map((f, i) => (
              <button key={i} data-testid={`faq-${i}`} onClick={() => setOpen(open === i ? null : i)} className="w-full text-left py-5 flex items-start justify-between gap-4">
                <div>
                  <div className="font-medium">{f.q}</div>
                  {open === i && <p className="mt-3 text-sm text-muted-foreground leading-relaxed">{f.a}</p>}
                </div>
                <ChevronDown className={`w-4 h-4 mt-1 shrink-0 transition-transform ${open === i ? "rotate-180" : ""}`} />
              </button>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="border-b border-border">
        <div className="max-w-4xl mx-auto px-6 py-24 text-center">
          <h2 className="font-display text-4xl md:text-6xl font-bold tracking-tighter">Stop juggling vendors.<br /><span className="text-primary">Start shipping.</span></h2>
          <p className="mt-4 text-muted-foreground max-w-xl mx-auto">DeployDock is free to start. Bring your repo, get a URL in 60 seconds.</p>
          <Link to="/signup" data-testid="footer-cta" className="inline-flex items-center gap-2 mt-8 bg-primary text-primary-foreground px-6 py-3 rounded-sm font-semibold">
            Create your account <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </section>

      <footer className="max-w-6xl mx-auto px-6 py-8 text-xs font-mono text-muted-foreground flex flex-wrap justify-between gap-4">
        <span>© 2026 DeployDock Labs — engineered for shippers.</span>
        <span>v2.0.0 / mocked services / ready for AWS + reseller APIs</span>
      </footer>
    </div>
  );
}
