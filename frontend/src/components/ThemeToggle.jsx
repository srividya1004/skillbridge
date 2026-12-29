import { Moon, Sun } from "lucide-react";
import { useTheme } from "../context/ThemeContext";

export default function ThemeToggle({ className = "" }) {
  const { theme, toggleTheme } = useTheme();
  const isDark = theme === "dark";

  return (
    <button
      type="button"
      onClick={toggleTheme}
      aria-label={isDark ? "Switch to light theme" : "Switch to dark theme"}
      title={isDark ? "Switch to light theme" : "Switch to dark theme"}
      className={`sb-transition inline-flex h-9 w-9 items-center justify-center rounded-lg border border-[var(--sb-border)] bg-[var(--sb-surface)] text-[var(--sb-text)] hover:border-[var(--sb-blue)] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--sb-blue)] ${className}`}
    >
      {isDark ? <Sun className="h-4 w-4 text-[var(--sb-lime)]" /> : <Moon className="h-4 w-4 text-[var(--sb-navy)]" />}
    </button>
  );
}
