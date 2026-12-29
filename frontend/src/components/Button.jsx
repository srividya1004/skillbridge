export default function Button({
  children,
  variant = "primary",
  size = "md",
  type = "button",
  className = "",
  disabled = false,
  ...props
}) {
  const base =
    "sb-transition inline-flex items-center justify-center gap-2 rounded-xl font-medium cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--sb-blue)]";

  const variants = {
    primary:
      "bg-[var(--sb-blue-accessible)] text-white hover:bg-[var(--sb-navy)] shadow-sm",
    secondary:
      "border border-[var(--sb-border)] bg-[var(--sb-surface)] text-[var(--sb-text)] hover:border-[var(--sb-blue)] hover:bg-[var(--sb-surface-subtle)]",
    accent:
      "bg-[var(--sb-green-accessible)] text-white hover:opacity-95 shadow-sm",
    ghost:
      "text-[var(--sb-text-muted)] hover:text-[var(--sb-text)] hover:bg-[var(--sb-surface-subtle)]",
    danger:
      "bg-rose-600 text-white hover:bg-rose-700",
  };

  const sizes = {
    sm: "px-3 py-1.5 text-sm",
    md: "px-4 py-2.5 text-sm",
    lg: "px-5 py-3 text-base",
  };

  return (
    <button
      type={type}
      disabled={disabled}
      className={`${base} ${variants[variant] || variants.primary} ${sizes[size] || sizes.md} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}
