import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "@/lib/api";
import DashboardLayout from "@/components/DashboardLayout";
import { StatusBadge } from "@/components/StatusBadge";
import { Plus, GitCommit, Rocket, RefreshCw, ArrowUpRight, Trash2, Copy } from "lucide-react";

const FRAMEWORKS = ["Next.js", "React", "Vue", "SvelteKit", "Astro", "Nuxt", "Remix", "FastAPI", "Express", "Django"];

export function ProjectsList() {
  const [items, setItems] = useState(null);
  useEffect(() => { api.get("/projects").then(r => setItems(r.data)); }, []);
  return (
    <DashboardLayout>
      <div className="flex items-end justify-between mb-6">
        <div>
          <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ projects</div>
          <h1 className="font-display text-3xl font-bold tracking-tighter mt-1">All projects</h1>
        </div>
        <Link to="/projects/new" data-testid="new-project-link" className="bg-primary text-primary-foreground px-4 py-2 rounded-sm text-sm font-medium flex items-center gap-2">
          <Plus className="w-4 h-4" /> New project
        </Link>
      </div>
      {items === null ? (
        <div className="text-muted-foreground">Loading...</div>
      ) : items.length === 0 ? (
        <div className="dock-card p-12 text-center">
          <Rocket className="w-8 h-8 mx-auto text-muted-foreground" />
          <div className="mt-3 font-display text-lg font-semibold">No projects yet</div>
          <p className="text-sm text-muted-foreground mt-1">Create your first project to start shipping.</p>
          <Link to="/projects/new" className="inline-block mt-4 bg-primary text-primary-foreground px-4 py-2 rounded-sm text-sm font-medium">Create project</Link>
        </div>
      ) : (
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {items.map((p) => (
            <Link to={`/projects/${p.id}`} key={p.id} data-testid={`project-${p.slug}`} className="dock-card p-5 hover:border-primary/50 transition-colors">
              <div className="flex items-start justify-between">
                <div className="font-display text-lg font-semibold">{p.name}</div>
                <StatusBadge status={p.latest_status} />
              </div>
              <div className="text-xs text-muted-foreground font-mono mt-2">{p.framework} · {p.branch}</div>
              <div className="text-xs text-primary font-mono mt-3 truncate">{p.primary_domain}</div>
              <div className="text-[10px] text-muted-foreground font-mono mt-3 pt-3 border-t border-border">Created {new Date(p.created_at).toLocaleDateString()}</div>
            </Link>
          ))}
        </div>
      )}
    </DashboardLayout>
  );
}

export function CreateProject() {
  const nav = useNavigate();
  const [form, setForm] = useState({ name: "", framework: "Next.js", repo_url: "", branch: "main", build_command: "yarn build", install_command: "yarn install", output_dir: "build" });
  const [envs, setEnvs] = useState([{ key: "NODE_ENV", value: "production" }]);
  const [err, setErr] = useState("");
  const [loading, setLoading] = useState(false);
  const submit = async (e) => {
    e.preventDefault();
    setLoading(true); setErr("");
    try {
      const { data } = await api.post("/projects", { ...form, env_vars: envs.filter(e => e.key) });
      nav(`/projects/${data.project.id}`);
    } catch (e) { setErr(e.response?.data?.detail || e.message); }
    finally { setLoading(false); }
  };
  return (
    <DashboardLayout>
      <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ projects / new</div>
      <h1 className="font-display text-3xl font-bold tracking-tighter mt-1 mb-6">Create project</h1>
      <form onSubmit={submit} className="max-w-2xl space-y-5">
        <div className="dock-card p-5 space-y-4">
          <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ source</div>
          <div>
            <label className="text-xs font-medium">Project name</label>
            <input data-testid="cp-name" required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="my-awesome-app"
              className="mt-1 w-full bg-secondary border border-border rounded-sm px-3 py-2 focus:outline-none focus:ring-2 focus:ring-primary/40" />
          </div>
          <div>
            <label className="text-xs font-medium">GitHub repo</label>
            <input data-testid="cp-repo" value={form.repo_url} onChange={(e) => setForm({ ...form, repo_url: e.target.value })} placeholder="github.com/user/repo (optional)"
              className="mt-1 w-full bg-secondary border border-border rounded-sm px-3 py-2 font-mono text-sm focus:outline-none focus:ring-2 focus:ring-primary/40" />
            <div className="text-[10px] text-muted-foreground mt-1 font-mono">Leave empty for manual upload</div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs font-medium">Framework</label>
              <select data-testid="cp-framework" value={form.framework} onChange={(e) => setForm({ ...form, framework: e.target.value })}
                className="mt-1 w-full bg-secondary border border-border rounded-sm px-3 py-2 focus:outline-none focus:ring-2 focus:ring-primary/40">
                {FRAMEWORKS.map((f) => <option key={f}>{f}</option>)}
              </select>
            </div>
            <div>
              <label className="text-xs font-medium">Branch</label>
              <input data-testid="cp-branch" value={form.branch} onChange={(e) => setForm({ ...form, branch: e.target.value })}
                className="mt-1 w-full bg-secondary border border-border rounded-sm px-3 py-2 font-mono text-sm focus:outline-none focus:ring-2 focus:ring-primary/40" />
            </div>
          </div>
        </div>

        <div className="dock-card p-5 space-y-4">
          <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ build</div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs font-medium">Install command</label>
              <input value={form.install_command} onChange={(e) => setForm({ ...form, install_command: e.target.value })}
                className="mt-1 w-full bg-secondary border border-border rounded-sm px-3 py-2 font-mono text-sm" />
            </div>
            <div>
              <label className="text-xs font-medium">Build command</label>
              <input value={form.build_command} onChange={(e) => setForm({ ...form, build_command: e.target.value })}
                className="mt-1 w-full bg-secondary border border-border rounded-sm px-3 py-2 font-mono text-sm" />
            </div>
            <div className="col-span-2">
              <label className="text-xs font-medium">Output directory</label>
              <input value={form.output_dir} onChange={(e) => setForm({ ...form, output_dir: e.target.value })}
                className="mt-1 w-full bg-secondary border border-border rounded-sm px-3 py-2 font-mono text-sm" />
            </div>
          </div>
        </div>

        <div className="dock-card p-5 space-y-3">
          <div className="flex items-center justify-between">
            <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ environment variables</div>
            <button type="button" onClick={() => setEnvs([...envs, { key: "", value: "" }])} className="text-xs text-primary flex items-center gap-1"><Plus className="w-3 h-3" /> Add</button>
          </div>
          {envs.map((e, i) => (
            <div key={i} className="grid grid-cols-[1fr_1fr_auto] gap-2">
              <input value={e.key} placeholder="KEY" onChange={(ev) => { const c = [...envs]; c[i].key = ev.target.value; setEnvs(c); }} className="bg-secondary border border-border rounded-sm px-3 py-1.5 font-mono text-sm" />
              <input value={e.value} placeholder="value" onChange={(ev) => { const c = [...envs]; c[i].value = ev.target.value; setEnvs(c); }} className="bg-secondary border border-border rounded-sm px-3 py-1.5 font-mono text-sm" />
              <button type="button" onClick={() => setEnvs(envs.filter((_, j) => j !== i))} className="text-muted-foreground hover:text-red-500"><Trash2 className="w-4 h-4" /></button>
            </div>
          ))}
        </div>

        {err && <div className="text-sm text-red-500 font-mono">{String(err)}</div>}
        <button data-testid="cp-submit" disabled={loading} className="bg-primary text-primary-foreground px-5 py-2.5 rounded-sm font-semibold disabled:opacity-50">
          {loading ? "Deploying..." : "Create & deploy"}
        </button>
      </form>
    </DashboardLayout>
  );
}

export function ProjectDetail() {
  const { id } = useParams();
  const [project, setProject] = useState(null);
  const [deployments, setDeployments] = useState([]);
  const [tab, setTab] = useState("deployments");
  const [redeploying, setRedeploying] = useState(false);
  const [domains, setDomains] = useState([]);

  const load = async () => {
    const [p, d, dom] = await Promise.all([
      api.get(`/projects/${id}`),
      api.get(`/projects/${id}/deployments`),
      api.get(`/domains`),
    ]);
    setProject(p.data); setDeployments(d.data);
    setDomains(dom.data.filter(x => x.project_id === id));
  };
  useEffect(() => { load(); }, [id]);

  const redeploy = async () => {
    setRedeploying(true);
    try { await api.post(`/projects/${id}/redeploy`); setTimeout(load, 1000); }
    finally { setRedeploying(false); }
  };

  if (!project) return <DashboardLayout><div className="text-muted-foreground">Loading...</div></DashboardLayout>;

  return (
    <DashboardLayout>
      <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">
        <Link to="/projects" className="hover:text-foreground">projects</Link> / {project.slug}
      </div>
      <div className="flex items-start justify-between mt-1 mb-6">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="font-display text-3xl font-bold tracking-tighter">{project.name}</h1>
            <StatusBadge status={project.latest_status} />
          </div>
          <div className="text-xs text-muted-foreground font-mono mt-1">{project.framework} · {project.branch} · {project.repo_url || "no repo"}</div>
          <a href={`https://${project.primary_domain}`} className="text-sm text-primary font-mono mt-1 flex items-center gap-1">{project.primary_domain} <ArrowUpRight className="w-3 h-3" /></a>
        </div>
        <button data-testid="redeploy-btn" disabled={redeploying} onClick={redeploy} className="bg-primary text-primary-foreground px-4 py-2 rounded-sm text-sm font-medium flex items-center gap-2 disabled:opacity-50">
          <RefreshCw className={`w-4 h-4 ${redeploying ? "animate-spin" : ""}`} /> Redeploy
        </button>
      </div>

      <div className="border-b border-border flex gap-6 mb-5">
        {["deployments", "env", "domains", "settings"].map((t) => (
          <button key={t} data-testid={`tab-${t}`} onClick={() => setTab(t)} className={`pb-3 text-sm uppercase tracking-widest font-mono ${tab === t ? "border-b-2 border-primary text-foreground" : "text-muted-foreground"}`}>{t}</button>
        ))}
      </div>

      {tab === "deployments" && (
        <div className="dock-card divide-y divide-border">
          {deployments.map((d) => (
            <Link key={d.id} to={`/deployments/${d.id}`} className="px-4 py-3 flex items-center gap-3 hover:bg-secondary/40">
              <StatusBadge status={d.status} />
              <div className="flex-1 min-w-0">
                <div className="text-sm"><span className="font-mono text-xs text-muted-foreground">{d.commit_sha}</span> {d.commit_message}</div>
                <div className="text-[10px] text-muted-foreground font-mono mt-0.5">{d.trigger} · {d.duration_sec}s · {new Date(d.created_at).toLocaleString()}</div>
              </div>
            </Link>
          ))}
        </div>
      )}
      {tab === "env" && (
        <div className="dock-card divide-y divide-border">
          {(project.env_vars || []).map((e) => (
            <div key={e.id} className="px-4 py-3 grid grid-cols-[200px_1fr_auto] gap-3 items-center font-mono text-sm">
              <span className="text-primary">{e.key}</span>
              <span className="text-muted-foreground truncate">{e.value}</span>
              <button onClick={() => api.delete(`/projects/${project.id}/env/${e.id}`).then(load)} className="text-muted-foreground hover:text-red-500"><Trash2 className="w-4 h-4" /></button>
            </div>
          ))}
        </div>
      )}
      {tab === "domains" && (
        <div className="dock-card divide-y divide-border">
          {domains.length === 0 ? (
            <div className="p-6 text-sm text-muted-foreground">No domains attached. <Link to="/domains" className="text-primary">Attach one</Link>.</div>
          ) : domains.map((d) => (
            <div key={d.id} className="px-4 py-3 flex items-center justify-between">
              <div>
                <div className="font-mono text-sm">{d.domain} {d.is_primary && <span className="ml-2 text-[10px] text-primary border border-primary/40 px-1.5 py-0.5 rounded-sm font-mono">PRIMARY</span>}</div>
                <div className="text-[10px] text-muted-foreground font-mono mt-0.5">SSL: {d.ssl_status}</div>
              </div>
              <StatusBadge status={d.verification_status} />
            </div>
          ))}
        </div>
      )}
      {tab === "settings" && (
        <div className="dock-card p-5 space-y-3">
          <div><span className="text-xs font-mono uppercase tracking-widest text-muted-foreground">Project ID</span><div className="font-mono text-sm mt-1">{project.id}</div></div>
          <div><span className="text-xs font-mono uppercase tracking-widest text-muted-foreground">Slug</span><div className="font-mono text-sm mt-1">{project.slug}</div></div>
          <div className="pt-4 border-t border-border">
            <button data-testid="delete-project" onClick={async () => { if (confirm("Delete project?")) { await api.delete(`/projects/${project.id}`); window.location.href = "/projects"; } }} className="text-sm text-red-500 border border-red-500/40 px-3 py-1.5 rounded-sm">Delete project</button>
          </div>
        </div>
      )}
    </DashboardLayout>
  );
}

export function DeploymentDetail() {
  const { id } = useParams();
  const [d, setD] = useState(null);
  useEffect(() => { api.get(`/deployments/${id}`).then(r => setD(r.data)); }, [id]);
  if (!d) return <DashboardLayout><div className="text-muted-foreground">Loading...</div></DashboardLayout>;
  return (
    <DashboardLayout>
      <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground"><Link to="/deployments">deployments</Link> / {d.commit_sha}</div>
      <div className="flex items-center gap-3 mt-1 mb-1">
        <h1 className="font-display text-2xl font-bold tracking-tighter">{d.commit_message}</h1>
        <StatusBadge status={d.status} />
      </div>
      <div className="text-xs font-mono text-muted-foreground mb-4">{d.framework} · {d.branch} · {d.duration_sec}s · {new Date(d.created_at).toLocaleString()}</div>
      <button data-testid="rollback-btn" onClick={async () => { await api.post(`/deployments/${d.id}/rollback`); alert("Rollback queued."); }} className="text-xs border border-border px-3 py-1.5 rounded-sm hover:bg-secondary mb-4">Rollback to this</button>
      <div className="dock-card overflow-hidden">
        <div className="px-4 py-2 border-b border-border flex items-center justify-between bg-zinc-950">
          <span className="text-[10px] font-mono uppercase tracking-widest text-zinc-500">/ build logs</span>
          <span className="text-[10px] font-mono text-zinc-500">{d.logs?.length || 0} lines</span>
        </div>
        <div className="terminal p-4 max-h-[500px] overflow-y-auto">
          {(d.logs || []).map((l, i) => (
            <div key={i} className={`log-${l.level}`}>
              <span className="log-ts">{new Date(l.ts).toLocaleTimeString()}</span>
              {l.text}
            </div>
          ))}
        </div>
      </div>
    </DashboardLayout>
  );
}

export function DeploymentsHistory() {
  const [items, setItems] = useState([]);
  const [filter, setFilter] = useState("all");
  useEffect(() => { api.get("/deployments").then(r => setItems(r.data)); }, []);
  const filtered = filter === "all" ? items : items.filter(i => i.status === filter);
  return (
    <DashboardLayout>
      <div className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">/ deployments</div>
      <h1 className="font-display text-3xl font-bold tracking-tighter mt-1 mb-5">All deployments</h1>
      <div className="flex gap-2 mb-4">
        {["all", "success", "building", "failed", "queued"].map(f => (
          <button key={f} data-testid={`filter-${f}`} onClick={() => setFilter(f)} className={`text-xs font-mono uppercase tracking-widest px-3 py-1.5 rounded-sm border ${filter === f ? "border-primary text-primary" : "border-border text-muted-foreground"}`}>{f}</button>
        ))}
      </div>
      <div className="dock-card divide-y divide-border">
        {filtered.map((d) => (
          <Link to={`/deployments/${d.id}`} key={d.id} className="px-4 py-3 flex items-center gap-3 hover:bg-secondary/40">
            <StatusBadge status={d.status} />
            <div className="flex-1 min-w-0">
              <div className="text-sm"><span className="font-mono text-xs text-muted-foreground">{d.commit_sha}</span> {d.commit_message}</div>
              <div className="text-[10px] text-muted-foreground font-mono mt-0.5">{d.framework} · {d.duration_sec}s · {new Date(d.created_at).toLocaleString()}</div>
            </div>
          </Link>
        ))}
      </div>
    </DashboardLayout>
  );
}
