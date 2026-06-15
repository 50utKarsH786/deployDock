import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Anchor, Loader2 } from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";

function AuthShell({ title, subtitle, children, footer }) {
  return (
    <div className="min-h-screen bg-background flex">
      <div className="hidden md:flex md:w-1/2 relative border-r border-border bg-card flex-col p-12 justify-between">
        <Link to="/" className="flex items-center gap-2">
          <div className="w-7 h-7 bg-primary flex items-center justify-center rounded-sm"><Anchor className="w-4 h-4 text-primary-foreground" /></div>
          <span className="font-display font-bold">DeployDock</span>
        </Link>
        <div>
          <div className="text-[10px] font-mono tracking-widest text-muted-foreground mb-4">/ engineered for shippers</div>
          <p className="font-display text-3xl font-bold tracking-tight leading-tight max-w-md">
            "We replaced four vendors with DeployDock. Now we just ship."
          </p>
          <div className="mt-4 text-sm text-muted-foreground font-mono">— Aria Chen, indie builder</div>
        </div>
        <div className="text-[10px] font-mono text-muted-foreground">v2.0.0 / 2026</div>
      </div>
      <div className="flex-1 flex items-center justify-center p-6">
        <div className="w-full max-w-sm">
          <div className="md:hidden mb-8 flex items-center gap-2">
            <div className="w-7 h-7 bg-primary flex items-center justify-center rounded-sm"><Anchor className="w-4 h-4 text-primary-foreground" /></div>
            <span className="font-display font-bold">DeployDock</span>
          </div>
          <h1 className="font-display text-3xl font-bold tracking-tight">{title}</h1>
          {subtitle && <p className="text-muted-foreground text-sm mt-2">{subtitle}</p>}
          <div className="mt-8">{children}</div>
          {footer && <div className="mt-6 text-sm text-muted-foreground">{footer}</div>}
        </div>
      </div>
    </div>
  );
}

export function Login() {
  const { login, googleLogin } = useAuth();
  const [email, setEmail] = useState("alex@deploydock.io");
  const [password, setPassword] = useState("Demo@DeployDock2026");
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState("");
  const nav = useNavigate();

  const submit = async (e) => {
    e.preventDefault();
    setErr(""); setLoading(true);
    try { await login(email, password); nav("/dashboard"); }
    catch (e) { setErr(e.message); }
    finally { setLoading(false); }
  };

  return (
    <AuthShell title="Sign in" subtitle="Welcome back. Ship something today."
      footer={<>Need an account? <Link to="/signup" data-testid="link-signup" className="text-primary font-medium">Create one</Link></>}>
      <form onSubmit={submit} className="space-y-3">
        <div>
          <label className="text-xs font-mono uppercase tracking-widest text-muted-foreground">Email</label>
          <input data-testid="login-email" value={email} onChange={(e) => setEmail(e.target.value)} required type="email"
            className="mt-1 w-full bg-secondary border border-border rounded-sm px-3 py-2.5 focus:outline-none focus:ring-2 focus:ring-primary/40" />
        </div>
        <div>
          <div className="flex items-center justify-between">
            <label className="text-xs font-mono uppercase tracking-widest text-muted-foreground">Password</label>
            <Link to="/forgot" data-testid="link-forgot" className="text-xs text-primary">Forgot?</Link>
          </div>
          <input data-testid="login-password" value={password} onChange={(e) => setPassword(e.target.value)} required type="password"
            className="mt-1 w-full bg-secondary border border-border rounded-sm px-3 py-2.5 focus:outline-none focus:ring-2 focus:ring-primary/40" />
        </div>
        {err && <div data-testid="login-error" className="text-sm text-red-500 font-mono">{err}</div>}
        <button data-testid="login-submit" disabled={loading} className="w-full bg-primary text-primary-foreground py-2.5 rounded-sm font-semibold disabled:opacity-50 flex items-center justify-center gap-2">
          {loading && <Loader2 className="w-4 h-4 animate-spin" />} Sign in
        </button>
      </form>
      <div className="my-5 flex items-center gap-3">
        <div className="flex-1 h-px bg-border" />
        <span className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">or</span>
        <div className="flex-1 h-px bg-border" />
      </div>
      <button type="button" data-testid="google-login" onClick={googleLogin} className="w-full border border-border py-2.5 rounded-sm font-medium hover:bg-secondary">
        Continue with Google
      </button>
    </AuthShell>
  );
}

export function Signup() {
  const { register } = useAuth();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [err, setErr] = useState("");
  const [loading, setLoading] = useState(false);
  const nav = useNavigate();

  const submit = async (e) => {
    e.preventDefault();
    setErr(""); setLoading(true);
    try { await register(name, email, password); nav("/dashboard"); }
    catch (e) { setErr(e.message); }
    finally { setLoading(false); }
  };

  return (
    <AuthShell title="Create account" subtitle="60-second setup. Free forever tier."
      footer={<>Already have one? <Link to="/login" data-testid="link-login" className="text-primary font-medium">Sign in</Link></>}>
      <form onSubmit={submit} className="space-y-3">
        <div>
          <label className="text-xs font-mono uppercase tracking-widest text-muted-foreground">Name</label>
          <input data-testid="signup-name" required value={name} onChange={(e) => setName(e.target.value)}
            className="mt-1 w-full bg-secondary border border-border rounded-sm px-3 py-2.5 focus:outline-none focus:ring-2 focus:ring-primary/40" />
        </div>
        <div>
          <label className="text-xs font-mono uppercase tracking-widest text-muted-foreground">Email</label>
          <input data-testid="signup-email" required type="email" value={email} onChange={(e) => setEmail(e.target.value)}
            className="mt-1 w-full bg-secondary border border-border rounded-sm px-3 py-2.5 focus:outline-none focus:ring-2 focus:ring-primary/40" />
        </div>
        <div>
          <label className="text-xs font-mono uppercase tracking-widest text-muted-foreground">Password</label>
          <input data-testid="signup-password" required type="password" minLength={6} value={password} onChange={(e) => setPassword(e.target.value)}
            className="mt-1 w-full bg-secondary border border-border rounded-sm px-3 py-2.5 focus:outline-none focus:ring-2 focus:ring-primary/40" />
        </div>
        {err && <div data-testid="signup-error" className="text-sm text-red-500 font-mono">{err}</div>}
        <button data-testid="signup-submit" disabled={loading} className="w-full bg-primary text-primary-foreground py-2.5 rounded-sm font-semibold disabled:opacity-50 flex items-center justify-center gap-2">
          {loading && <Loader2 className="w-4 h-4 animate-spin" />} Create account
        </button>
      </form>
    </AuthShell>
  );
}

export function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(null);
  const [loading, setLoading] = useState(false);
  const submit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const { api } = await import("@/lib/api");
      const { data } = await api.post("/auth/forgot-password", { email });
      setSent(data);
    } finally { setLoading(false); }
  };
  return (
    <AuthShell title="Reset password" subtitle="We'll send you a reset link."
      footer={<><Link to="/login" data-testid="back-login" className="text-primary font-medium">Back to sign in</Link></>}>
      {sent ? (
        <div data-testid="forgot-sent" className="border border-border rounded-sm p-4 text-sm">
          <div className="font-medium mb-1">Check your inbox</div>
          <p className="text-muted-foreground">If an account exists for that email, a reset link has been sent.</p>
          {sent.demo_reset_token && (
            <div className="mt-3 p-2 bg-secondary rounded-sm text-xs font-mono break-all">
              <div className="text-muted-foreground text-[10px] uppercase tracking-widest mb-1">demo token (dev only)</div>
              {sent.demo_reset_token}
            </div>
          )}
        </div>
      ) : (
        <form onSubmit={submit} className="space-y-3">
          <div>
            <label className="text-xs font-mono uppercase tracking-widest text-muted-foreground">Email</label>
            <input data-testid="forgot-email" required type="email" value={email} onChange={(e) => setEmail(e.target.value)}
              className="mt-1 w-full bg-secondary border border-border rounded-sm px-3 py-2.5 focus:outline-none focus:ring-2 focus:ring-primary/40" />
          </div>
          <button data-testid="forgot-submit" disabled={loading} className="w-full bg-primary text-primary-foreground py-2.5 rounded-sm font-semibold disabled:opacity-50">
            Send reset link
          </button>
        </form>
      )}
    </AuthShell>
  );
}

export function AuthCallback() {
  // Emergent google redirects with #session_id=... - AuthContext handles it
  return (
    <div className="min-h-screen flex items-center justify-center text-muted-foreground">
      <Loader2 className="w-5 h-5 animate-spin mr-2" /> Completing sign in...
    </div>
  );
}
