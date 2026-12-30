import { useState } from "react";
import { Link } from "react-router-dom";
import { AlertCircle, CheckCircle2, Mail } from "lucide-react";
import BrandLogo from "../components/BrandLogo";
import Button from "../components/Button";
import FormField, { inputClassName } from "../components/FormField";
import ThemeToggle from "../components/ThemeToggle";
import { apiRequest } from "../services/apiClient";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [sentMessage, setSentMessage] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSentMessage("");
    setSubmitting(true);
    try {
      const res = await apiRequest("/auth/forgot-password", {
        method: "POST",
        body: { email },
      });
      setSentMessage(
        res.message ||
          "If an account exists for that email, password reset instructions have been sent."
      );
    } catch (err) {
      setError(err.message || "Could not process password recovery request.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-[var(--sb-bg)] px-4 py-8">
      <div className="w-full max-w-md space-y-6">
        <div className="flex items-center justify-between">
          <Link to="/" aria-label="SkillBridge home">
            <BrandLogo size="sm" />
          </Link>
          <ThemeToggle />
        </div>

        <div className="sb-glass rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-6 shadow-xl sm:p-8">
          <div className="flex items-center gap-2.5 text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]">
            <Mail className="h-5 w-5" />
            <h1 className="text-xl font-bold text-[var(--sb-text)]">
              Forgot password
            </h1>
          </div>
          <p className="mt-2 text-sm text-[var(--sb-text-muted)]">
            Enter your account email address and we will send you a single-use link to reset your password.
          </p>

          {error && (
            <div
              role="alert"
              className="mt-4 flex items-start gap-2 rounded-xl border border-rose-300 bg-rose-50 p-3 text-xs font-medium text-rose-900 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-200"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {sentMessage && (
            <div
              role="status"
              className="mt-4 flex items-start gap-2 rounded-xl border border-emerald-400 bg-emerald-50 p-3.5 text-xs font-semibold text-emerald-950 dark:border-emerald-500/40 dark:bg-emerald-950/60 dark:text-emerald-100"
            >
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{sentMessage}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-5 space-y-4">
            <FormField id="recoveryEmail" label="Email address" required>
              <input
                id="recoveryEmail"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className={inputClassName}
              />
            </FormField>

            <Button type="submit" size="lg" className="w-full" disabled={submitting}>
              {submitting ? "Sending..." : "Send reset link"}
            </Button>
          </form>

          <div className="mt-5 text-center">
            <Link
              to="/auth?mode=login"
              className="text-xs font-medium text-[var(--sb-blue-accessible)] hover:underline dark:text-[var(--sb-cyan)]"
            >
              Back to Sign in
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
