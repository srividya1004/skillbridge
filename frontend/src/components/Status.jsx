export function StatusBadge({ tone = "neutral", children }) {
  const tones = {
    neutral: "bg-slate-500/10 text-[var(--sb-text-muted)] border-[var(--sb-border)]",
    info: "bg-[#087DB4]/12 text-[#087DB4] border-[#087DB4]/30",
    success: "bg-[#10B981]/12 text-[#10B981] border-[#10B981]/30",
    warning: "bg-amber-500/12 text-amber-600 dark:text-amber-400 border-amber-500/30",
    danger: "bg-rose-500/12 text-rose-600 dark:text-rose-400 border-rose-500/30",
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
