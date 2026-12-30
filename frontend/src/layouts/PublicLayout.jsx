import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { Menu, X } from "lucide-react";
import BrandLogo from "../components/BrandLogo";
import Button from "../components/Button";
import ThemeToggle from "../components/ThemeToggle";
import { useAuth } from "../context/AuthContext";

const SECTION_LINKS = [
  { id: "features", label: "Features" },
  { id: "how-it-works", label: "How it works" },
  { id: "for-recruiters", label: "For recruiters" },
];

export default function PublicLayout({ children }) {
  const { user } = useAuth();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();

  const handleSectionClick = (e, id) => {
    e.preventDefault();
    setMobileMenuOpen(false);
    if (location.pathname !== "/") {
      navigate(`/#${id}`);
      setTimeout(() => {
        document.getElementById(id)?.scrollIntoView({ behavior: "smooth" });
      }, 60);
      return;
    }
    document.getElementById(id)?.scrollIntoView({ behavior: "smooth" });
  };

  const dashboardPath =
    user?.role === "recruiter" ? "/recruiter" : user?.role === "admin" ? "/admin" : "/seeker";

  return (
    <div className="flex min-h-screen flex-col bg-[var(--sb-bg)] text-[var(--sb-text)]">
      <header className="sb-glass sticky top-0 z-40 border-b border-[var(--sb-border)]">
        <div className="sb-container flex h-16 items-center justify-between gap-3 sm:h-18">
          <Link
            to="/"
            className="inline-flex shrink-0 items-center rounded-lg focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-[var(--sb-blue)]"
          >
            <BrandLogo size="sm" />
          </Link>

          {/* Desktop Section Links */}
          <nav className="hidden items-center gap-7 md:flex" aria-label="Primary navigation">
            {SECTION_LINKS.map((item) => (
              <a
                key={item.id}
                href={`/#${item.id}`}
                onClick={(e) => handleSectionClick(e, item.id)}
                className="sb-transition group relative py-1 text-sm font-medium text-[var(--sb-text-muted)] hover:text-[var(--sb-text)] focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-[var(--sb-blue)]"
              >
                {item.label}
                <span className="sb-transition absolute inset-x-0 -bottom-0.5 h-0.5 origin-left scale-x-0 rounded-full bg-gradient-to-r from-[#087DB4] via-[#00A9C5] to-[#10B981] group-hover:scale-x-100" />
              </a>
            ))}
          </nav>

          {/* Desktop Actions */}
          <div className="hidden items-center gap-2.5 md:flex">
            <ThemeToggle />
            {user ? (
              <Link to={dashboardPath}>
                <Button size="sm">Dashboard</Button>
              </Link>
            ) : (
              <>
                <Link to="/auth?mode=login">
                  <Button variant="ghost" size="sm">
                    Sign in
                  </Button>
                </Link>
                <Link to="/auth?mode=register">
                  <Button size="sm">Get Started</Button>
                </Link>
              </>
            )}
          </div>

          {/* Mobile Controls */}
          <div className="flex items-center gap-2 md:hidden">
            <ThemeToggle />
            <button
              type="button"
              onClick={() => setMobileMenuOpen((o) => !o)}
              aria-expanded={mobileMenuOpen}
              aria-label={mobileMenuOpen ? "Close menu" : "Open menu"}
              className="sb-transition inline-flex h-10 w-10 items-center justify-center rounded-xl border border-[var(--sb-border)] bg-[var(--sb-surface)] text-[var(--sb-text)]"
            >
              {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>

        {/* Mobile Dropdown Menu */}
        {mobileMenuOpen && (
          <div className="border-t border-[var(--sb-border)] bg-[var(--sb-surface)] px-4 py-4 md:hidden">
            <nav className="flex flex-col space-y-1.5" aria-label="Mobile navigation">
              {SECTION_LINKS.map((item) => (
                <a
                  key={item.id}
                  href={`/#${item.id}`}
                  onClick={(e) => handleSectionClick(e, item.id)}
                  className="rounded-xl px-3 py-2.5 text-sm font-medium text-[var(--sb-text)] hover:bg-[var(--sb-surface-subtle)]"
                >
                  {item.label}
                </a>
              ))}
              <div className="mt-2 flex flex-col gap-2 border-t border-[var(--sb-border)] pt-3">
                {user ? (
                  <Link to={dashboardPath} onClick={() => setMobileMenuOpen(false)}>
                    <Button className="w-full">Go to Dashboard</Button>
                  </Link>
                ) : (
                  <>
                    <Link to="/auth?mode=login" onClick={() => setMobileMenuOpen(false)}>
                      <Button variant="secondary" className="w-full">
                        Sign in
                      </Button>
                    </Link>
                    <Link to="/auth?mode=register" onClick={() => setMobileMenuOpen(false)}>
                      <Button className="w-full">Get Started</Button>
                    </Link>
                  </>
                )}
              </div>
            </nav>
          </div>
        )}
      </header>

      <main className="flex-1">{children}</main>

      <footer className="border-t border-[var(--sb-border)] bg-[var(--sb-surface)]/75 py-10 sm:py-12">
        <div className="sb-container">
          <div className="grid gap-8 sm:grid-cols-2 lg:grid-cols-4">
            <div className="space-y-2.5 sm:col-span-2 lg:col-span-1">
              <p className="font-heading text-base font-bold text-[var(--sb-text)]">SkillBridge</p>
              <p className="max-w-xs text-xs leading-relaxed text-[var(--sb-text-muted)]">
                AI-powered career intelligence connecting verified skills with industry opportunities.
              </p>
            </div>

            <div className="space-y-2.5">
              <p className="text-xs font-semibold uppercase tracking-wider text-[var(--sb-text)]">
                Platform
              </p>
              <ul className="space-y-2 text-sm text-[var(--sb-text-muted)]">
                {SECTION_LINKS.map((item) => (
                  <li key={item.id}>
                    <a
                      href={`/#${item.id}`}
                      onClick={(e) => handleSectionClick(e, item.id)}
                      className="sb-transition hover:text-[var(--sb-text)]"
                    >
                      {item.label}
                    </a>
                  </li>
                ))}
              </ul>
            </div>

            <div className="space-y-2.5">
              <p className="text-xs font-semibold uppercase tracking-wider text-[var(--sb-text)]">
                Support
              </p>
              <ul className="space-y-2 text-sm text-[var(--sb-text-muted)]">
                <li>
                  <Link to="/auth?mode=login" className="sb-transition hover:text-[var(--sb-text)]">
                    Sign in
                  </Link>
                </li>
                <li>
                  <Link to="/auth?mode=register" className="sb-transition hover:text-[var(--sb-text)]">
                    Create account
                  </Link>
                </li>
              </ul>
            </div>

            <div className="space-y-2.5">
              <p className="text-xs font-semibold uppercase tracking-wider text-[var(--sb-text)]">
                Legal
              </p>
              <ul className="space-y-2 text-sm text-[var(--sb-text-muted)]">
                <li>
                  <Link to="/privacy" className="sb-transition hover:text-[var(--sb-text)]">
                    Privacy Policy
                  </Link>
                </li>
                <li>
                  <Link to="/terms" className="sb-transition hover:text-[var(--sb-text)]">
                    Terms of Service
                  </Link>
                </li>
              </ul>
            </div>
          </div>

          <div className="mt-8 flex flex-col items-start justify-between gap-2 border-t border-[var(--sb-border)] pt-6 text-xs text-[var(--sb-text-muted)] sm:flex-row sm:items-center">
            <p>© {new Date().getFullYear()} SkillBridge. All rights reserved.</p>
            <p>Connecting Talent to Tomorrow</p>
          </div>
        </div>
      </footer>
    </div>
  );
}
