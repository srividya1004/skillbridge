export function StatusBadge({ tone = "neutral", children }) {
  const tones = {
    neutral: "bg-slate-100 text-slate-700 border-slate-300 dark:bg-slate-500/15 dark:text-slate-200 dark:border-slate-500/35",
    info: "bg-sky-50 text-[#06628E] border-sky-300 dark:bg-[#087DB4]/20 dark:text-sky-200 dark:border-[#087DB4]/40",
    success: "bg-emerald-50 text-emerald-900 border-emerald-300 dark:bg-emerald-500/20 dark:text-emerald-200 dark:border-emerald-500/40",
    warning: "bg-amber-50 text-amber-900 border-amber-300 dark:bg-amber-500/20 dark:text-amber-200 dark:border-amber-500/40",
    danger: "bg-rose-50 text-rose-900 border-rose-300 dark:bg-rose-500/20 dark:text-rose-200 dark:border-rose-500/40",
  };

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${tones[tone] || tones.neutral}`}
    >
      {children}
    </span>
  );
}

export function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-[var(--sb-border)] bg-[var(--sb-surface-subtle)]/60 p-8 text-center">
      {Icon && (
        <div className="mb-3 rounded-xl bg-[var(--sb-surface)] p-3 text-[var(--sb-blue)] shadow-sm">
          <Icon className="h-6 w-6" />
        </div>
      )}
      <h3 className="text-base font-semibold text-[var(--sb-text)]">{title}</h3>
      {description && (
        <p className="mt-1 max-w-md text-sm text-[var(--sb-text-muted)]">{description}</p>
      )}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function Skeleton({ className = "h-4 w-full" }) {
  return (
    <div
      className={`animate-pulse rounded-lg bg-[var(--sb-border)]/60 ${className}`}
      aria-hidden="true"
    />
  );
}
