import { Link } from "react-router-dom";
import BrandLogo from "../components/BrandLogo";
import Button from "../components/Button";
import ThemeToggle from "../components/ThemeToggle";
import { useAuth } from "../context/AuthContext";

export default function PublicLayout({ children }) {
  const { user } = useAuth();

  return (
    <div className="flex min-h-screen flex-col bg-[var(--sb-bg)] text-[var(--sb-text)]">
      <header className="sb-glass sticky top-0 z-30 border-b border-[var(--sb-border)]">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3 sm:px-6">
          <Link to="/" className="focus-visible:outline-2 focus-visible:outline-[var(--sb-blue)] rounded-xl">
            <BrandLogo size="sm" />
          </Link>

          <nav className="flex items-center gap-2 sm:gap-3">
            <ThemeToggle />
            {user ? (
              <Link to={user.role === "recruiter" ? "/recruiter" : user.role === "admin" ? "/admin" : "/seeker"}>
                <Button size="sm">Go to Dashboard</Button>
              </Link>
            ) : (
              <>
                <Link to="/auth?mode=login">
                  <Button variant="ghost" size="sm">Sign in</Button>
                </Link>
                <Link to="/auth?mode=register">
                  <Button size="sm">Get Started</Button>
                </Link>
              </>
            )}
          </nav>
        </div>
      </header>

      <main className="flex-1">{children}</main>

      <footer className="border-t border-[var(--sb-border)] bg-[var(--sb-surface)]/70 py-8">
        <div className="mx-auto flex max-w-6xl flex-col items-start justify-between gap-4 px-4 text-sm text-[var(--sb-text-muted)] sm:flex-row sm:items-center sm:px-6">
          <div className="flex items-center gap-3">
            <BrandLogo size="sm" />
            <span>SkillBridge — Bridging Skills with Industry</span>
          </div>
          <div className="flex gap-5">
            <Link to="/privacy" className="hover:text-[var(--sb-text)]">Privacy</Link>
            <Link to="/terms" className="hover:text-[var(--sb-text)]">Terms</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
