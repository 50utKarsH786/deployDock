import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "@/lib/api";
import { openRazorpayCheckout } from "@/lib/razorpay";
import DashboardLayout from "@/components/DashboardLayout";
import { StatusBadge } from "@/components/StatusBadge";
import { Copy, Plus, Trash2, Search, ShieldCheck, Globe, RefreshCw, CheckCircle2, X } from "lucide-react";

function Copyable({ text }) {
  const [done, setDone] = useState(false);
  return (
    <button onClick={() => { navigator.clipboard.writeText(text); setDone(true); setTimeout(() => setDone(false), 1200); }}
      className="text-muted-foreground hover:text-foreground" title="Copy">
      {done ? <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500" /> : <Copy className="w-3.5 h-3.5" />}
    </button>
  );
}

export function ConnectedDomains() {
  const [items, setItems] = useState([]);
  const [projects, setProjects] = useState([]);
  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({ project_id: "", domain: "", set_primary: false });
  const [selected, setSelected] = useState(null);
  const load = () => api.get("/domains").then(r => setItems(r.data));
  useEffect(() => { load(); api.get("/projects").then(r => setProjects(r.data)); }, []);

  const attach = async (e) => {
    e.preventDefault();
    await api.post("/domains/attach", form);
    setShowAdd(false); setForm({ project_id: "", domain: "", set_primary: false }); load();
  };
  const verify = async (id) => { await api.post(`/domains/${id}/verify`); load(); if (selected?.id === id) {
    const updated = (await api.get("/domains")).data.find(x => x.id === id); setSelected(updated);
  } };
  const setPrimary = async (id) => { await api.post(`/domains/${id}/primary`); load(); };
  const remove = async (id) => { if (confirm("Remove domain?")) { await api.delete(`/domains/${id}`); load(); setSelected(null); } };

  return (
    <DashboardLayout>
      <div className="flex items-end justify-between mb-6">
        <div>
          <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ domains</div>
          <h1 className="font-display text-3xl font-bold tracking-tighter mt-1">Connected domains</h1>
        </div>
        <button data-testid="attach-domain-btn" onClick={() => setShowAdd(true)} className="bg-primary text-primary-foreground px-4 py-2 rounded-sm text-sm font-medium flex items-center gap-2"><Plus className="w-4 h-4" /> Attach domain</button>
      </div>

      <div className="dock-card divide-y divide-border">
        {items.map((d) => (
          <div key={d.id} className="px-4 py-3 grid grid-cols-[1fr_auto_auto_auto] gap-3 items-center">
            <div className="cursor-pointer" onClick={() => setSelected(d)}>
              <div className="font-mono text-sm flex items-center gap-2">
                {d.domain}
                {d.is_primary && <span className="text-[9px] text-primary border border-primary/40 px-1.5 py-0.5 rounded-sm font-mono">PRIMARY</span>}
              </div>
              <div className="text-[10px] text-muted-foreground font-mono mt-0.5">{d.project_name} · SSL {d.ssl_status} · DNS {d.dns_propagation}</div>
            </div>
            <StatusBadge status={d.verification_status} />
            <button onClick={() => verify(d.id)} className="text-xs border border-border px-2 py-1 rounded-sm hover:bg-secondary flex items-center gap-1"><RefreshCw className="w-3 h-3" /> Verify</button>
            {!d.is_primary && <button onClick={() => setPrimary(d.id)} className="text-xs text-primary">Set primary</button>}
          </div>
        ))}
      </div>

      {/* Detail drawer */}
      {selected && (
        <div className="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm flex justify-end" onClick={() => setSelected(null)}>
          <div className="w-full max-w-lg bg-card border-l border-border h-full overflow-y-auto p-6" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-start justify-between mb-4">
              <div>
                <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ domain</div>
                <h2 className="font-display text-2xl font-bold tracking-tighter">{selected.domain}</h2>
              </div>
              <button onClick={() => setSelected(null)}><X className="w-4 h-4" /></button>
            </div>
            <div className="space-y-4">
              <div className="flex gap-2"><StatusBadge status={selected.verification_status} /><StatusBadge status={selected.ssl_status} label={`SSL ${selected.ssl_status.toUpperCase()}`} /></div>
              <div>
                <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground mb-2">/ required DNS records</div>
                <div className="dock-card divide-y divide-border">
                  {(selected.verification_records || []).map((r, i) => (
                    <div key={i} className="px-3 py-2 grid grid-cols-[60px_1fr_auto] gap-2 items-center font-mono text-xs">
                      <span className="text-primary">{r.type}</span>
                      <div className="min-w-0">
                        <div className="truncate">{r.name}</div>
                        <div className="truncate text-muted-foreground">{r.value}</div>
                      </div>
                      <Copyable text={r.value} />
                    </div>
                  ))}
                </div>
              </div>
              <div className="flex gap-2">
                <button onClick={() => verify(selected.id)} className="flex-1 bg-primary text-primary-foreground py-2 rounded-sm text-sm font-medium">Verify ownership</button>
                <button onClick={() => remove(selected.id)} className="border border-red-500/40 text-red-500 px-3 py-2 rounded-sm text-sm"><Trash2 className="w-4 h-4" /></button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Attach modal */}
      {showAdd && (
        <div className="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4" onClick={() => setShowAdd(false)}>
          <form onSubmit={attach} className="w-full max-w-md bg-card border border-border p-6" onClick={(e) => e.stopPropagation()}>
            <h2 className="font-display text-xl font-bold mb-4">Attach domain</h2>
            <div className="space-y-3">
              <div>
                <label className="text-xs font-medium">Project</label>
                <select required value={form.project_id} onChange={(e) => setForm({ ...form, project_id: e.target.value })} className="mt-1 w-full bg-secondary border border-border rounded-sm px-3 py-2">
                  <option value="">Select project</option>
                  {projects.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
                </select>
              </div>
              <div>
                <label className="text-xs font-medium">Domain</label>
                <input data-testid="attach-domain-input" required value={form.domain} onChange={(e) => setForm({ ...form, domain: e.target.value })} placeholder="example.com" className="mt-1 w-full bg-secondary border border-border rounded-sm px-3 py-2 font-mono text-sm" />
              </div>
              <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.set_primary} onChange={(e) => setForm({ ...form, set_primary: e.target.checked })} /> Set as primary domain</label>
            </div>
            <div className="mt-5 flex gap-2 justify-end">
              <button type="button" onClick={() => setShowAdd(false)} className="px-4 py-2 text-sm border border-border rounded-sm">Cancel</button>
              <button type="submit" data-testid="attach-submit" className="px-4 py-2 text-sm bg-primary text-primary-foreground rounded-sm font-medium">Attach</button>
            </div>
          </form>
        </div>
      )}
    </DashboardLayout>
  );
}

export function Marketplace() {
  const [q, setQ] = useState("");
  const [res, setRes] = useState(null);
  const [buying, setBuying] = useState(null);
  const search = async (e) => {
    e?.preventDefault();
    if (!q.trim()) return;
    const { data } = await api.get("/marketplace/search", { params: { q } });
    setRes(data);
  };
  const buy = async (domain) => {
    setBuying(domain);
    openRazorpayCheckout({
      kind: "domain",
      body: { domain, years: 1, auto_renew: true },
      onSuccess: () => {
        setBuying(null);
        alert(`${domain} purchased! Check Purchased Domains.`);
        window.location.href = "/purchased";
      },
      onFailure: (msg) => {
        setBuying(null);
        if (msg && !msg.toLowerCase().includes("cancel")) alert(msg);
      },
    });
  };
  const fmtINR = (usd) => {
    // mirror backend rounding (price*83/49 → nearest 49 + 49)
    const inr = Math.round(usd * 83 / 49) * 49 + 49;
    return "₹" + inr.toLocaleString("en-IN");
  };
  return (
    <DashboardLayout>
      <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ marketplace</div>
      <h1 className="font-display text-3xl font-bold tracking-tighter mt-1 mb-1">Find your domain</h1>
      <p className="text-sm text-muted-foreground mb-6">Search across 10+ TLDs. Pay securely via Stripe.</p>
      <form onSubmit={search} className="dock-card p-2 flex gap-2 max-w-2xl">
        <Search className="w-5 h-5 text-muted-foreground self-center ml-2" />
        <input data-testid="domain-search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="yourdomain" className="flex-1 bg-transparent border-0 outline-none font-mono px-2" />
        <button data-testid="domain-search-submit" className="bg-primary text-primary-foreground px-5 py-2 rounded-sm font-medium">Search</button>
      </form>

      {res && (
        <>
          <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground mt-8 mb-3">/ results</div>
          <div className="dock-card divide-y divide-border">
            {res.results.map((r) => (
              <div key={r.domain} className="px-4 py-3 flex items-center justify-between">
                <div>
                  <div className="font-mono font-medium">{r.domain}</div>
                  <div className="text-[10px] text-muted-foreground font-mono mt-0.5">
                    {r.available ? (r.premium ? "PREMIUM AVAILABLE" : "AVAILABLE") : "TAKEN"}
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <div className="font-mono text-sm">{fmtINR(r.price)}/yr</div>
                  <button disabled={!r.available || buying === r.domain} onClick={() => buy(r.domain)} data-testid={`buy-${r.domain}`} className="bg-primary text-primary-foreground px-3 py-1.5 rounded-sm text-xs font-medium disabled:opacity-30">
                    {buying === r.domain ? "..." : r.available ? "Buy" : "Taken"}
                  </button>
                </div>
              </div>
            ))}
          </div>
          {res.suggestions?.length > 0 && (
            <>
              <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground mt-6 mb-3">/ alternatives</div>
              <div className="grid md:grid-cols-3 gap-3">
                {res.suggestions.map((s) => (
                  <div key={s.domain} className="dock-card p-3 flex items-center justify-between">
                    <span className="font-mono text-sm">{s.domain}</span>
                    <button onClick={() => buy(s.domain)} className="text-xs text-primary">{fmtINR(s.price)}</button>
                  </div>
                ))}
              </div>
            </>
          )}
        </>
      )}
    </DashboardLayout>
  );
}

export function Purchased() {
  const [items, setItems] = useState([]);
  const load = () => api.get("/marketplace/purchased").then(r => setItems(r.data));
  useEffect(load, []);
  const daysLeft = (d) => Math.floor((new Date(d) - Date.now()) / 86400000);
  const fmtINR = (n) => "₹" + Number(n).toLocaleString("en-IN");
  return (
    <DashboardLayout>
      <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ purchased domains</div>
      <h1 className="font-display text-3xl font-bold tracking-tighter mt-1 mb-6">Your domain portfolio</h1>
      <div className="dock-card overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">
            <tr className="border-b border-border">
              <th className="text-left px-4 py-3">Domain</th><th className="text-left px-4 py-3">Expires</th>
              <th className="text-left px-4 py-3">Auto-renew</th><th className="text-left px-4 py-3">Transfer</th><th className="px-4 py-3"></th>
            </tr>
          </thead>
          <tbody>
            {items.map((d) => {
              const dl = daysLeft(d.expires_at);
              return (
                <tr key={d.id} className="border-b border-border last:border-0">
                  <td className="px-4 py-3 font-mono">{d.domain}</td>
                  <td className="px-4 py-3 font-mono text-xs">
                    {new Date(d.expires_at).toLocaleDateString()}
                    <span className={`ml-2 ${dl < 60 ? "text-amber-500" : "text-muted-foreground"}`}>({dl}d)</span>
                  </td>
                  <td className="px-4 py-3"><button data-testid={`auto-renew-${d.id}`} onClick={() => api.post(`/marketplace/purchased/${d.id}/auto-renew`).then(load)} className={`text-xs font-mono px-2 py-0.5 border rounded-sm ${d.auto_renew ? "border-emerald-500/40 text-emerald-500" : "border-border text-muted-foreground"}`}>{d.auto_renew ? "ON" : "OFF"}</button></td>
                  <td className="px-4 py-3"><StatusBadge status={d.transfer_status} /></td>
                  <td className="px-4 py-3 text-right space-x-2">
                    <button onClick={() => api.post(`/marketplace/purchased/${d.id}/renew`).then(load)} className="text-xs text-primary">Renew</button>
                    <button onClick={() => api.post(`/marketplace/purchased/${d.id}/transfer`).then(() => alert("Transfer initiated. Auth code emailed."))} className="text-xs text-muted-foreground hover:text-foreground">Transfer</button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </DashboardLayout>
  );
}

export function DnsManager() {
  const [domains, setDomains] = useState([]);
  const [selected, setSelected] = useState(null);
  const [data, setData] = useState(null);
  const [form, setForm] = useState({ type: "A", name: "", value: "", ttl: 3600, priority: null });
  useEffect(() => { api.get("/domains").then(r => { setDomains(r.data); if (r.data[0]) setSelected(r.data[0].id); }); }, []);
  useEffect(() => { if (selected) api.get(`/domains/${selected}/dns`).then(r => setData(r.data)); }, [selected]);
  const add = async (e) => { e.preventDefault(); await api.post(`/domains/${selected}/dns`, form); api.get(`/domains/${selected}/dns`).then(r => setData(r.data)); setForm({ type: "A", name: "", value: "", ttl: 3600, priority: null }); };
  const del = async (rid) => { await api.delete(`/dns/${rid}`); api.get(`/domains/${selected}/dns`).then(r => setData(r.data)); };

  return (
    <DashboardLayout>
      <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ dns</div>
      <h1 className="font-display text-3xl font-bold tracking-tighter mt-1 mb-6">DNS records</h1>
      <div className="flex gap-2 mb-4 flex-wrap">
        {domains.map((d) => (
          <button key={d.id} data-testid={`dns-domain-${d.id}`} onClick={() => setSelected(d.id)} className={`text-xs font-mono px-3 py-1.5 rounded-sm border ${selected === d.id ? "border-primary text-primary" : "border-border text-muted-foreground"}`}>{d.domain}</button>
        ))}
      </div>
      {data && (
        <>
          <div className="grid md:grid-cols-3 gap-3 mb-5">
            <div className="dock-card p-4">
              <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">Nameservers</div>
              {data.nameservers.map((n) => <div key={n} className="font-mono text-xs mt-1">{n}</div>)}
            </div>
            <div className="dock-card p-4">
              <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">DNSSEC</div>
              <div className="font-mono text-sm mt-1 uppercase">{data.dnssec}</div>
            </div>
            <div className="dock-card p-4">
              <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">Verification</div>
              <div className="font-mono text-sm mt-1">{data.verification_records.length} records</div>
            </div>
          </div>

          <form onSubmit={add} className="dock-card p-3 grid grid-cols-[80px_1fr_2fr_80px_60px_auto] gap-2 items-center mb-4">
            <select value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value })} className="bg-secondary border border-border rounded-sm px-2 py-1.5 font-mono text-sm">
              {["A", "AAAA", "CNAME", "TXT", "MX"].map(t => <option key={t}>{t}</option>)}
            </select>
            <input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="name (e.g. @ or sub)" className="bg-secondary border border-border rounded-sm px-2 py-1.5 font-mono text-sm" />
            <input required value={form.value} onChange={(e) => setForm({ ...form, value: e.target.value })} placeholder="value" className="bg-secondary border border-border rounded-sm px-2 py-1.5 font-mono text-sm" />
            <input type="number" value={form.ttl} onChange={(e) => setForm({ ...form, ttl: +e.target.value })} className="bg-secondary border border-border rounded-sm px-2 py-1.5 font-mono text-sm" />
            <input type="number" value={form.priority || ""} placeholder="pri" onChange={(e) => setForm({ ...form, priority: e.target.value ? +e.target.value : null })} className="bg-secondary border border-border rounded-sm px-2 py-1.5 font-mono text-sm" />
            <button data-testid="add-dns" className="bg-primary text-primary-foreground px-3 py-1.5 rounded-sm text-xs font-medium">Add</button>
          </form>

          <div className="dock-card divide-y divide-border">
            {data.records.map((r) => (
              <div key={r.id} className="px-4 py-3 grid grid-cols-[80px_1fr_2fr_80px_60px_auto_auto] gap-3 items-center font-mono text-xs">
                <span className="text-primary">{r.type}</span>
                <span className="truncate">{r.name}</span>
                <span className="truncate text-muted-foreground">{r.value}</span>
                <span>{r.ttl}</span>
                <span>{r.priority || "-"}</span>
                <Copyable text={r.value} />
                <button onClick={() => del(r.id)} className="text-muted-foreground hover:text-red-500"><Trash2 className="w-3.5 h-3.5" /></button>
              </div>
            ))}
          </div>
        </>
      )}
    </DashboardLayout>
  );
}
