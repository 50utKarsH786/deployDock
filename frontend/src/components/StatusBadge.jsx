import { cn } from "@/lib/utils";

const STATUS_MAP = {
  success: { label: "SUCCESS", cls: "text-emerald-500 border-emerald-500/40 bg-emerald-500/10" },
  active: { label: "ACTIVE", cls: "text-emerald-500 border-emerald-500/40 bg-emerald-500/10" },
  verified: { label: "VERIFIED", cls: "text-emerald-500 border-emerald-500/40 bg-emerald-500/10" },
  paid: { label: "PAID", cls: "text-emerald-500 border-emerald-500/40 bg-emerald-500/10" },
  propagated: { label: "PROPAGATED", cls: "text-emerald-500 border-emerald-500/40 bg-emerald-500/10" },
  building: { label: "BUILDING", cls: "text-amber-500 border-amber-500/40 bg-amber-500/10" },
  validating: { label: "VALIDATING", cls: "text-amber-500 border-amber-500/40 bg-amber-500/10" },
  pending: { label: "PENDING", cls: "text-amber-500 border-amber-500/40 bg-amber-500/10" },
  queued: { label: "QUEUED", cls: "text-sky-500 border-sky-500/40 bg-sky-500/10" },
  waiting: { label: "WAITING", cls: "text-sky-500 border-sky-500/40 bg-sky-500/10" },
  failed: { label: "FAILED", cls: "text-red-500 border-red-500/40 bg-red-500/10" },
  in_transfer: { label: "IN TRANSFER", cls: "text-purple-500 border-purple-500/40 bg-purple-500/10" },
  locked: { label: "LOCKED", cls: "text-zinc-400 border-zinc-400/30 bg-zinc-400/10" },
};

export function StatusBadge({ status, label, className }) {
  const s = STATUS_MAP[status] || { label: (label || status || "—").toUpperCase(), cls: "text-zinc-400 border-zinc-400/30 bg-zinc-400/5" };
  return (
    <span
      data-testid={`status-${status}`}
      className={cn(
        "inline-flex items-center gap-1.5 px-2 py-0.5 text-[10px] font-mono font-medium tracking-wider border rounded-sm",
        s.cls,
        className
      )}
    >
      <span className="w-1.5 h-1.5 rounded-full bg-current" />
      {label || s.label}
    </span>
  );
}
