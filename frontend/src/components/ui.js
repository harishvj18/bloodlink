export function Logo({ light = false }) {
  return (
    <span className="inline-flex items-center gap-2.5">
      <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#DC2626] text-white shadow-sm">
        <svg viewBox="0 0 24 24" className="h-4 w-4" fill="currentColor" aria-hidden="true">
          <path d="M12 21s-6.7-4.4-6.7-9.2A4.3 4.3 0 0 1 9.6 7.5c1.2 0 2.3.5 3 1.4a4 4 0 0 1 3-1.4 4.3 4.3 0 0 1 4.3 4.3C18.9 16.6 12 21 12 21z" />
        </svg>
      </span>
      <span className={`text-base font-semibold tracking-tight ${light ? "text-white" : "text-[#0F172A]"}`}>
        BloodLink
      </span>
    </span>
  );
}

export const inputClass =
  "w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 shadow-sm outline-none transition placeholder:text-slate-400 focus:border-red-500 focus:ring-4 focus:ring-red-100";

export const labelClass = "mb-1.5 block text-sm font-medium text-slate-700";

const variants = {
  primary:
    "bg-[#DC2626] text-white shadow-sm hover:bg-red-700 focus-visible:outline-red-600",
  navy: "bg-[#0F172A] text-white shadow-sm hover:bg-slate-800 focus-visible:outline-slate-900",
  secondary:
    "border border-slate-200 bg-white text-slate-800 shadow-sm hover:bg-slate-50 focus-visible:outline-slate-400",
  success: "bg-[#16A34A] text-white shadow-sm hover:bg-green-700 focus-visible:outline-green-700",
  ghost: "text-slate-700 hover:bg-slate-100 focus-visible:outline-slate-400",
};

export function Button({ children, variant = "primary", className = "", type = "button", ...props }) {
  return (
    <button
      type={type}
      className={`inline-flex items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 disabled:cursor-not-allowed disabled:opacity-60 ${variants[variant]} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}

export function Field({ label, children }) {
  return (
    <label className="block">
      <span className={labelClass}>{label}</span>
      {children}
    </label>
  );
}

export function Skeleton({ className = "" }) {
  return <div className={`animate-pulse rounded-xl bg-slate-200/80 ${className}`} />;
}

export function EmptyState({ title, body }) {
  return (
    <div className="rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-14 text-center">
      <h3 className="text-base font-semibold text-slate-900">{title}</h3>
      <p className="mx-auto mt-2 max-w-md text-sm leading-6 text-slate-500">{body}</p>
    </div>
  );
}

export function Card({ children, className = "" }) {
  return <section className={`rounded-2xl border border-slate-200 bg-white shadow-card ${className}`}>{children}</section>;
}

const statusStyles = {
  open: "bg-sky-50 text-sky-700",
  responses_received: "bg-indigo-50 text-indigo-700",
  in_progress: "bg-amber-50 text-amber-800",
  fulfilled: "bg-green-50 text-green-700",
  cancelled: "bg-slate-100 text-slate-600",
  pending: "bg-amber-50 text-amber-800",
  verified: "bg-green-50 text-green-700",
  rejected: "bg-red-50 text-red-700",
  accepted: "bg-green-50 text-green-700",
  declined: "bg-slate-100 text-slate-600",
  contacted: "bg-sky-50 text-sky-700",
  donation_confirmed: "bg-emerald-50 text-emerald-700",
  critical: "bg-red-50 text-red-700",
  urgent: "bg-amber-50 text-amber-800",
  normal: "bg-slate-100 text-slate-700",
  active: "bg-green-50 text-green-700",
  suspended: "bg-red-50 text-red-700",
  in_stock: "bg-green-50 text-green-700",
  low: "bg-amber-50 text-amber-800",
  out: "bg-red-50 text-red-700",
};

export function StatusBadge({ value }) {
  const key = String(value || "").toLowerCase();
  const label = key.replaceAll("_", " ");
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-1 text-xs font-semibold capitalize ${statusStyles[key] || "bg-slate-100 text-slate-700"}`}>
      {label}
    </span>
  );
}

export function PageSkeletons() {
  return (
    <div className="space-y-4">
      <Skeleton className="h-8 w-56" />
      <div className="grid gap-4 sm:grid-cols-3">
        <Skeleton className="h-28" />
        <Skeleton className="h-28" />
        <Skeleton className="h-28" />
      </div>
      <Skeleton className="h-64" />
    </div>
  );
}

export function ConfirmDialog({ open, title, body, confirmLabel = "Confirm", onConfirm, onClose, busy }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-[60] flex items-end justify-center bg-slate-900/40 p-4 sm:items-center">
      <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl" role="dialog" aria-modal="true">
        <h3 className="text-lg font-semibold text-slate-900">{title}</h3>
        <p className="mt-2 text-sm leading-6 text-slate-600">{body}</p>
        <div className="mt-6 flex justify-end gap-2">
          <Button variant="secondary" onClick={onClose} disabled={busy}>
            Cancel
          </Button>
          <Button onClick={onConfirm} disabled={busy}>
            {busy ? "Saving..." : confirmLabel}
          </Button>
        </div>
      </div>
    </div>
  );
}

export function Modal({ open, title, onClose, children }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-[60] flex items-end justify-center bg-slate-900/40 p-4 sm:items-center">
      <div className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-2xl bg-white p-6 shadow-xl" role="dialog" aria-modal="true">
        <div className="flex items-center justify-between gap-4 border-b border-slate-100 pb-3">
          <h3 className="text-lg font-semibold text-[#0F172A]">{title}</h3>
          <button type="button" onClick={onClose} className="rounded-lg px-2 py-1 text-sm font-medium text-slate-500 hover:bg-slate-100">
            Close
          </button>
        </div>
        <div className="mt-4">{children}</div>
      </div>
    </div>
  );
}
