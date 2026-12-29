export default function FormField({
  label,
  id,
  error,
  hint,
  required = false,
  children,
  className = "",
}) {
  return (
    <div className={`space-y-1.5 ${className}`}>
      {label && (
        <label
          htmlFor={id}
          className="block text-sm font-medium text-[var(--sb-text)]"
        >
          {label}
          {required && <span className="ml-1 text-rose-500">*</span>}
        </label>
      )}
      {children}
      {hint && !error && (
        <p className="text-xs text-[var(--sb-text-muted)]">{hint}</p>
      )}
      {error && (
        <p className="text-xs font-medium text-rose-500" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}

export const inputClassName =
  "sb-transition w-full rounded-xl border border-[var(--sb-border)] bg-[var(--sb-surface)] px-3.5 py-2.5 text-sm text-[var(--sb-text)] placeholder:text-[var(--sb-text-muted)]/70 focus:border-[var(--sb-blue)] focus:outline-none focus:ring-2 focus:ring-[var(--sb-blue)]/20";
