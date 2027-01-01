import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { motion } from "motion/react";
import {
  AlertCircle,
  Briefcase,
  CheckCircle2,
  Compass,
  Eye,
  EyeOff,
  ShieldCheck,
  UserCheck,
} from "lucide-react";
import BrandLogo from "../components/BrandLogo";
import Button from "../components/Button";
import FormField, { inputClassName } from "../components/FormField";
import ThemeToggle from "../components/ThemeToggle";
import { useAuth } from "../context/AuthContext";
import { apiRequest } from "../services/apiClient";

const ROLE_HIGHLIGHTS = {
  job_seeker: {
    badge: "Job Seeker Workspace",
    title: "Build a verified, privacy-first career profile",
    description:
      "Track your target roles, confirm your skills, and prepare for industry opportunities without exposing your profile prematurely.",
    points: [
      "Private by default—opt in to recruiter discovery only when ready",
      "Tailored onboarding for students, freshers, and experienced professionals",
      "Resume analysis, ATS checks, job matching, and personalized learning roadmaps included",
    ],
    icon: Compass,
  },
  recruiter: {
    badge: "Recruiter Workspace",
    title: "Connect with opted-in, skill-verified candidates",
    description:
      "Submit your company details for verification to post roles and discover candidates matched strictly on job-relevant qualifications.",
    points: [
      "Company verification protects candidate trust and platform quality",
      "Explainable skill-based matching with transparent missing-skill context",
      "Job management and candidate discovery tools unlocking after approval",
    ],
    icon: Briefcase,
  },
};

export default function AuthPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialMode = searchParams.get("mode") === "register" ? "register" : "login";
  const initialRole = searchParams.get("role") === "recruiter" ? "recruiter" : "job_seeker";

  const [mode, setMode] = useState(initialMode);
  const [role, setRole] = useState(initialRole);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [companyName, setCompanyName] = useState("");
  const [companyWebsite, setCompanyWebsite] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState(() => searchParams.get("oauth_error") || "");
  const [submitting, setSubmitting] = useState(false);
  const [wakingUp, setWakingUp] = useState(false);
  const [providers, setProviders] = useState(null);

  const { login, register } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    apiRequest("/auth/providers")
      .then(setProviders)
      .catch(() => setProviders(null));
  }, []);

  const switchMode = (nextMode) => {
    setMode(nextMode);
    setError("");
    setSearchParams({ mode: nextMode, ...(nextMode === "register" ? { role } : {}) });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    setWakingUp(false);
    const wakeTimer = setTimeout(() => setWakingUp(true), 3500);
    try {
      let loggedUser;
      if (mode === "login") {
        loggedUser = await login({ email, password });
      } else {
        loggedUser = await register({
          name,
          email,
          password,
          role,
          ...(role === "recruiter"
            ? { company_name: companyName, company_website: companyWebsite }
            : {}),
        });
      }
      const safeNext = (() => {
        const raw = searchParams.get("next") || "";
        if (!raw.startsWith("/") || raw.startsWith("//") || raw.includes("\\") || raw.startsWith("/auth")) return "";
        if (loggedUser.role === "job_seeker" && (raw.startsWith("/seeker") || raw.startsWith("/notifications"))) return raw;
        if (loggedUser.role === "recruiter" && (raw.startsWith("/recruiter") || raw.startsWith("/notifications"))) return raw;
        if (loggedUser.role === "admin" && (raw.startsWith("/admin") || raw.startsWith("/notifications"))) return raw;
        return "";
      })();

      if (safeNext) navigate(safeNext, { replace: true });
      else if (loggedUser.role === "recruiter") navigate("/recruiter");
      else if (loggedUser.role === "admin") navigate("/admin");
      else if (!loggedUser.profile?.onboarding_completed) navigate("/seeker/onboarding");
      else navigate("/seeker");
    } catch (err) {
      setError(err.message || "Authentication failed.");
    } finally {
      clearTimeout(wakeTimer);
      setWakingUp(false);
      setSubmitting(false);
    }
  };

  const googleConfigured = providers?.google_oauth?.configured;
  const emailConfigured = providers?.email_brevo?.configured;
  const activeHighlight =
    mode === "register" ? ROLE_HIGHLIGHTS[role] : ROLE_HIGHLIGHTS.job_seeker;
  const HighlightIcon = activeHighlight.icon;

  return (
    <div className="grid min-h-screen bg-[var(--sb-bg)] lg:grid-cols-12">
      {/* Left Brand Split Panel with Animated Visual & Role-Specific Messaging */}
      <div className="relative hidden flex-col justify-between overflow-hidden bg-gradient-to-br from-[#063B65] via-[#087DB4] to-[#00A9C5] p-10 text-white lg:col-span-5 lg:flex xl:p-14">
        {/* Decorative abstract connected-node SVG backdrop */}
        <svg
          aria-hidden="true"
          viewBox="0 0 400 400"
          className="pointer-events-none absolute -bottom-12 -right-12 h-[360px] w-[360px] opacity-20"
        >
          <line x1="60" y1="320" x2="180" y2="210" stroke="#B6D934" strokeWidth="3" strokeDasharray="6 8" className="sb-animate-dash" />
          <line x1="180" y1="210" x2="310" y2="120" stroke="#FFFFFF" strokeWidth="2.5" />
          <line x1="180" y1="210" x2="320" y2="280" stroke="#B6D934" strokeWidth="2" />
          <circle cx="60" cy="320" r="10" fill="#FFFFFF" />
          <circle cx="180" cy="210" r="14" fill="#B6D934" />
          <circle cx="310" cy="120" r="10" fill="#FFFFFF" />
          <circle cx="320" cy="280" r="8" fill="#FFFFFF" />
        </svg>

        <div className="relative z-10 flex items-center justify-between">
          <Link
            to="/"
            className="inline-flex items-center rounded-lg focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-white"
          >
            <BrandLogo size="md" onDark />
          </Link>
        </div>

        <motion.div
          key={mode === "register" ? role : "login"}
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.28 }}
          className="relative z-10 my-auto space-y-6 py-8"
        >
          <span className="inline-flex items-center gap-2 rounded-full bg-white/15 px-3.5 py-1.5 text-xs font-semibold backdrop-blur-xs">
            <HighlightIcon className="h-3.5 w-3.5 text-[#B6D934]" />
            {mode === "login" ? "Welcome to SkillBridge" : activeHighlight.badge}
          </span>

          <h1 className="text-3xl font-extrabold leading-tight xl:text-4xl">
            {mode === "login"
              ? "Connecting Talent to Tomorrow"
              : activeHighlight.title}
          </h1>

          <p className="max-w-md text-sm leading-relaxed text-white/90 xl:text-base">
            {mode === "login"
              ? "Sign in to continue building your career profile, reviewing target roles, or managing your verified company workspace."
              : activeHighlight.description}
          </p>

          <div className="space-y-3 rounded-2xl border border-white/20 bg-white/10 p-5 backdrop-blur-xs">
            {activeHighlight.points.map((pt) => (
              <div key={pt} className="flex items-start gap-2.5 text-xs leading-relaxed text-white/95 sm:text-sm">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#B6D934]" />
                <span>{pt}</span>
              </div>
            ))}
          </div>
        </motion.div>

        <div className="relative z-10 flex items-center gap-2 text-xs text-white/80">
          <ShieldCheck className="h-4 w-4 shrink-0 text-[#B6D934]" />
          <span>Your profile stays private by default until you choose to share it.</span>
        </div>
      </div>

      {/* Right Auth Form Panel */}
      <div className="flex flex-col justify-between p-6 sm:p-10 lg:col-span-7 xl:p-14">
        <div className="flex items-center justify-between">
          <div className="lg:hidden">
            <Link to="/">
              <BrandLogo size="sm" />
            </Link>
          </div>
          <div className="ml-auto flex items-center gap-3">
            <Link
              to="/"
              className="text-xs font-medium text-[var(--sb-text-muted)] hover:text-[var(--sb-text)]"
            >
              Back to home
            </Link>
            <ThemeToggle />
          </div>
        </div>

        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.25 }}
          className="mx-auto my-8 w-full max-w-md"
        >
          <div className="mb-6 flex rounded-xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-1">
            <button
              type="button"
              onClick={() => switchMode("login")}
              className={`sb-transition flex-1 rounded-lg py-2.5 text-sm font-semibold ${
                mode === "login"
                  ? "bg-[var(--sb-blue-accessible)] text-white shadow-xs"
                  : "text-[var(--sb-text-muted)] hover:text-[var(--sb-text)]"
              }`}
            >
              Sign in
            </button>
            <button
              type="button"
              onClick={() => switchMode("register")}
              className={`sb-transition flex-1 rounded-lg py-2.5 text-sm font-semibold ${
                mode === "register"
                  ? "bg-[var(--sb-blue-accessible)] text-white shadow-xs"
                  : "text-[var(--sb-text-muted)] hover:text-[var(--sb-text)]"
              }`}
            >
              Create account
            </button>
          </div>

          <h2 className="text-2xl font-bold text-[var(--sb-text)]">
            {mode === "login" ? "Welcome back" : "Create your SkillBridge account"}
          </h2>
          <p className="mt-1.5 text-sm text-[var(--sb-text-muted)]">
            {mode === "login"
              ? "Enter your email and password to access your workspace."
              : role === "recruiter"
              ? "Register your company account. Admin verification is required before posting jobs."
              : "Set up your private job seeker account in under a minute."}
          </p>

          {error && (
            <div
              role="alert"
              className="sb-alert-error mt-4 flex items-start gap-2 rounded-xl p-3.5 text-sm font-medium"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            {mode === "register" && (
              <>
                <FormField label="Account role" required>
                  <div className="grid grid-cols-2 gap-3">
                    {[
                      { id: "job_seeker", label: "Job Seeker", icon: UserCheck },
                      { id: "recruiter", label: "Recruiter", icon: Briefcase },
                    ].map((opt) => {
                      const RoleIcon = opt.icon;
                      const active = role === opt.id;
                      return (
                        <button
                          key={opt.id}
                          type="button"
                          onClick={() => setRole(opt.id)}
                          className={`sb-transition flex items-center justify-center gap-2 rounded-xl border px-3 py-2.5 text-sm font-medium ${
                            active
                              ? "border-[var(--sb-blue)] bg-[var(--sb-blue)]/12 text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]"
                              : "border-[var(--sb-border)] bg-[var(--sb-surface)] text-[var(--sb-text-muted)] hover:border-[var(--sb-blue)]/50"
                          }`}
                        >
                          <RoleIcon className="h-4 w-4" />
                          {opt.label}
                        </button>
                      );
                    })}
                  </div>
                </FormField>

                <FormField id="name" label="Full name" required>
                  <input
                    id="name"
                    type="text"
                    required
                    minLength={2}
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Srividya G M"
                    className={inputClassName}
                  />
                </FormField>
              </>
            )}

            <FormField id="email" label="Email address" required>
              <input
                id="email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className={inputClassName}
              />
            </FormField>

            <FormField
              id="password"
              label="Password"
              required
              hint={
                mode === "register"
                  ? "At least 8 characters including 1 letter and 1 number."
                  : undefined
              }
            >
              <div className="relative">
                <input
                  id="password"
                  type={showPassword ? "text" : "password"}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className={`${inputClassName} pr-10`}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((s) => !s)}
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-[var(--sb-text-muted)] hover:text-[var(--sb-text)]"
                >
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
              {mode === "login" && (
                <div className="mt-1.5 text-right">
                  <Link
                    to="/forgot-password"
                    className="text-xs font-medium text-[var(--sb-blue-accessible)] hover:underline dark:text-[var(--sb-cyan)]"
                  >
                    Forgot password?
                  </Link>
                </div>
              )}
            </FormField>

            {mode === "register" && role === "recruiter" && (
              <>
                <FormField id="companyName" label="Company name" required>
                  <input
                    id="companyName"
                    type="text"
                    required
                    value={companyName}
                    onChange={(e) => setCompanyName(e.target.value)}
                    placeholder="Acme Technologies"
                    className={inputClassName}
                  />
                </FormField>
                <FormField id="companyWebsite" label="Company website (optional)">
                  <input
                    id="companyWebsite"
                    type="url"
                    value={companyWebsite}
                    onChange={(e) => setCompanyWebsite(e.target.value)}
                    placeholder="https://example.com"
                    className={inputClassName}
                  />
                </FormField>
              </>
            )}

            <Button type="submit" size="lg" className="w-full" disabled={submitting}>
              {submitting
                ? wakingUp
                  ? "Waking up server..."
                  : "Please wait..."
                : mode === "login"
                ? "Sign in"
                : "Create account"}
            </Button>
            {submitting && wakingUp && (
              <p className="text-center text-xs text-[var(--sb-text-muted)]" role="status">
                Connecting to the SkillBridge backend — free-tier cold starts can take 30–50 seconds.
              </p>
            )}
          </form>

          <div className="mt-5 space-y-4">
            <div className="relative flex items-center py-1">
              <div className="flex-grow border-t border-[var(--sb-border)]" />
              <span className="mx-3 shrink-0 text-xs font-semibold uppercase tracking-wider text-[var(--sb-text-muted)]">
                OR
              </span>
              <div className="flex-grow border-t border-[var(--sb-border)]" />
            </div>

            <Button
              type="button"
              variant="secondary"
              className="w-full"
              disabled={!googleConfigured}
              onClick={() => {
                if (googleConfigured) {
                  const nextParam = searchParams.get("next") || "";
                  const nextQuery = nextParam ? `&next=${encodeURIComponent(nextParam)}` : "";
                  window.location.href = `/api/v1/auth/google/start?role=${encodeURIComponent(role)}&mode=${encodeURIComponent(mode)}${nextQuery}`;
                }
              }}
            >
              <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" aria-hidden="true">
                <path
                  fill="#4285F4"
                  d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
                />
                <path
                  fill="#34A853"
                  d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
                />
                <path
                  fill="#FBBC05"
                  d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"
                />
                <path
                  fill="#EA4335"
                  d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"
                />
              </svg>
              {googleConfigured
                ? "Continue with Google"
                : "Google Sign-In (Not configured)"}
            </Button>

            <p className="text-center text-xs text-[var(--sb-text-muted)]">
              {emailConfigured
                ? "Email verification and password recovery are enabled."
                : "Password recovery email is not configured in this environment."}
            </p>
          </div>
        </motion.div>

        <p className="text-center text-xs text-[var(--sb-text-muted)]">
          SkillBridge — Connecting Talent to Tomorrow
        </p>
      </div>
    </div>
  );
}
