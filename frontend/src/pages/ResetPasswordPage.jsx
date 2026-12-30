import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { AlertCircle, CheckCircle2, Eye, EyeOff, KeyRound } from "lucide-react";
import BrandLogo from "../components/BrandLogo";
import Button from "../components/Button";
import FormField, { inputClassName } from "../components/FormField";
import ThemeToggle from "../components/ThemeToggle";
import { apiRequest } from "../services/apiClient";

export default function ResetPasswordPage() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") || "";

  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [doneMessage, setDoneMessage] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    if (!token) {
      setError("Reset token is missing from the link. Please request a new password reset.");
      return;
    }
    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    setSubmitting(true);
    try {
      const res = await apiRequest("/auth/reset-password", {
        method: "POST",
        body: { token, password },
      });
      setDoneMessage(
        res.message || "Your password has been updated. Please sign in with your new password."
      );
    } catch (err) {
      setError(err.message || "Could not reset password.");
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
            <KeyRound className="h-5 w-5" />
            <h1 className="text-xl font-bold text-[var(--sb-text)]">
              Create a new password
            </h1>
          </div>
          <p className="mt-2 text-sm text-[var(--sb-text-muted)]">
            Choose a strong password (at least 8 characters including 1 letter and 1 number).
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

          {doneMessage ? (
            <div className="mt-5 space-y-4">
              <div
                role="status"
                className="flex items-start gap-2 rounded-xl border border-emerald-400 bg-emerald-50 p-3.5 text-xs font-semibold text-emerald-950 dark:border-emerald-500/40 dark:bg-emerald-950/60 dark:text-emerald-100"
              >
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{doneMessage}</span>
              </div>
              <Link to="/auth?mode=login" className="block">
                <Button size="lg" className="w-full">
                  Sign in with new password
                </Button>
              </Link>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="mt-5 space-y-4">
              <FormField id="newPassword" label="New password" required>
                <div className="relative">
                  <input
                    id="newPassword"
                    type={showPassword ? "text" : "password"}
                    required
                    minLength={8}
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

              <FormField id="confirmPassword" label="Confirm new password" required>
                <input
                  id="confirmPassword"
                  type={showPassword ? "text" : "password"}
                  required
                  minLength={8}
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  placeholder="••••••••"
                  className={inputClassName}
                />
              </FormField>

              <Button type="submit" size="lg" className="w-full" disabled={submitting}>
                {submitting ? "Updating..." : "Update password"}
              </Button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
