export function StatusBadge({ tone = "neutral", children }) {
  const tones = {
    neutral: "bg-slate-100 text-slate-800 border-slate-300 dark:bg-slate-700/60 dark:text-slate-100 dark:border-slate-500/50",
    info: "bg-sky-100 text-[#044B6E] border-sky-300 dark:bg-sky-900/60 dark:text-sky-100 dark:border-sky-400/50",
    success: "bg-emerald-100 text-emerald-950 border-emerald-300 dark:bg-emerald-900/60 dark:text-emerald-100 dark:border-emerald-400/50",
    warning: "bg-amber-100 text-amber-950 border-amber-300 dark:bg-amber-900/60 dark:text-amber-100 dark:border-amber-400/50",
    danger: "bg-rose-100 text-rose-950 border-rose-300 dark:bg-rose-900/60 dark:text-rose-100 dark:border-rose-400/50",
  };

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${tones[tone] || tones.neutral}`}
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
