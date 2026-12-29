import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { motion } from "motion/react";
import { AlertCircle, Eye, EyeOff, Lock, Shield } from "lucide-react";
import BrandLogo from "../components/BrandLogo";
import Button from "../components/Button";
import FormField, { inputClassName } from "../components/FormField";
import ThemeToggle from "../components/ThemeToggle";
import { useAuth } from "../context/AuthContext";
import { apiRequest } from "../services/apiClient";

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
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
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
    setSearchParams({ mode: nextMode });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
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
          ...(role === "recruiter" ? { company_name: companyName, company_website: companyWebsite } : {}),
        });
      }
      if (loggedUser.role === "recruiter") navigate("/recruiter");
      else if (loggedUser.role === "admin") navigate("/admin");
      else if (!loggedUser.profile?.onboarding_completed) navigate("/seeker/onboarding");
      else navigate("/seeker");
    } catch (err) {
      setError(err.message || "Authentication failed.");
    } finally {
      setSubmitting(false);
    }
  };

  const googleConfigured = providers?.google_oauth?.configured;
  const emailConfigured = providers?.email_brevo?.configured;

  return (
    <div className="grid min-h-screen bg-[var(--sb-bg)] lg:grid-cols-12">
      {/* Left Brand Split Panel */}
      <div className="relative hidden flex-col justify-between overflow-hidden bg-gradient-to-br from-[#063B65] via-[#087DB4] to-[#00A9C5] p-10 text-white lg:col-span-5 lg:flex">
        <div className="flex items-center justify-between">
          <Link to="/" className="rounded-xl focus-visible:outline-2 focus-visible:outline-white">
            <BrandLogo size="md" />
          </Link>
        </div>

        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35 }}
          className="space-y-4"
        >
          <span className="inline-flex items-center gap-1.5 rounded-full bg-white/15 px-3 py-1 text-xs font-medium backdrop-blur-xs">
            <Shield className="h-3.5 w-3.5" /> Privacy-first academic pilot
          </span>
          <h1 className="text-3xl font-extrabold leading-tight">
            Connecting Talent to Tomorrow
          </h1>
          <p className="max-w-md text-sm leading-relaxed text-white/85">
            Sign in or create a Job Seeker or Recruiter account. Profiles stay private by default
            until you explicitly opt in to recruiter discovery.
          </p>
        </motion.div>

        <p className="text-xs text-white/75">
          Admin accounts are provisioned separately and cannot be registered publicly.
        </p>
      </div>

      {/* Right Auth Form Panel */}
      <div className="flex flex-col justify-between p-6 sm:p-10 lg:col-span-7">
        <div className="flex items-center justify-between">
          <div className="lg:hidden">
            <Link to="/">
              <BrandLogo size="sm" />
            </Link>
          </div>
          <div className="ml-auto flex items-center gap-3">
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
              className={`sb-transition flex-1 rounded-lg py-2 text-sm font-semibold ${
                mode === "login"
                  ? "bg-[var(--sb-blue-accessible)] text-white"
                  : "text-[var(--sb-text-muted)] hover:text-[var(--sb-text)]"
              }`}
            >
              Sign in
            </button>
            <button
              type="button"
              onClick={() => switchMode("register")}
              className={`sb-transition flex-1 rounded-lg py-2 text-sm font-semibold ${
                mode === "register"
                  ? "bg-[var(--sb-blue-accessible)] text-white"
                  : "text-[var(--sb-text-muted)] hover:text-[var(--sb-text)]"
              }`}
            >
              Create account
            </button>
          </div>

          <h2 className="text-2xl font-bold text-[var(--sb-text)]">
            {mode === "login" ? "Welcome back" : "Create your SkillBridge account"}
          </h2>
          <p className="mt-1 text-sm text-[var(--sb-text-muted)]">
            {mode === "login"
              ? "Enter your credentials to access your workspace."
              : "Choose your role to get started."}
          </p>

          {error && (
            <div
              role="alert"
              className="mt-4 flex items-start gap-2 rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-sm text-rose-600 dark:text-rose-400"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-5 space-y-4">
            {mode === "register" && (
              <>
                <FormField label="Account role" required>
                  <div className="grid grid-cols-2 gap-2.5">
                    {[
                      { id: "job_seeker", label: "Job Seeker" },
                      { id: "recruiter", label: "Recruiter" },
                    ].map((opt) => (
                      <button
                        key={opt.id}
                        type="button"
                        onClick={() => setRole(opt.id)}
                        className={`sb-transition rounded-xl border px-3 py-2.5 text-sm font-medium ${
                          role === opt.id
                            ? "border-[var(--sb-blue)] bg-[var(--sb-blue)]/12 text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]"
                            : "border-[var(--sb-border)] bg-[var(--sb-surface)] text-[var(--sb-text-muted)]"
                        }`}
                      >
                        {opt.label}
                      </button>
                    ))}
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
              hint={mode === "register" ? "At least 8 characters with 1 letter and 1 number." : undefined}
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

            <Button type="submit" className="w-full" disabled={submitting}>
              {submitting
                ? "Please wait..."
                : mode === "login"
                ? "Sign in"
                : "Create account"}
            </Button>
          </form>

          {/* Honest external integration status */}
          <div className="mt-6 space-y-2.5 border-t border-[var(--sb-border)] pt-5">
            <Button
              type="button"
              variant="secondary"
              className="w-full"
              disabled={!googleConfigured}
              onClick={() => {
                if (googleConfigured) window.location.href = "/api/v1/auth/google/start";
              }}
            >
              <Lock className="h-4 w-4" />
              {googleConfigured
                ? "Continue with Google"
                : "Google Sign-In (Unconfigured in this environment)"}
            </Button>

            <p className="text-center text-xs text-[var(--sb-text-muted)]">
              {emailConfigured
                ? "Email verification & password recovery are enabled."
                : "Password recovery email (Brevo) is not configured in this environment."}
            </p>
          </div>
        </motion.div>

        <p className="text-center text-xs text-[var(--sb-text-muted)]">
          Protected by HttpOnly session cookies and CSRF verification.
        </p>
      </div>
    </div>
  );
}
