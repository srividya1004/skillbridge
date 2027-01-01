import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Bell, CheckCheck, Mail, Play, Settings2 } from "lucide-react";
import AppShell from "../layouts/AppShell";
import BackButton from "../components/BackButton";
import Button from "../components/Button";
import { StatusBadge } from "../components/Status";
import { useAuth } from "../context/AuthContext";
import { apiRequest } from "../services/apiClient";

export default function NotificationsPage() {
  const { user } = useAuth();
  const [searchParams] = useSearchParams();
  const unsubFlag = searchParams.get("unsubscribed");

  const [items, setItems] = useState([]);
  const [prefs, setPrefs] = useState(null);
  const [outbox, setOutbox] = useState([]);
  const [loading, setLoading] = useState(true);
  const [savingPrefs, setSavingPrefs] = useState(false);
  const [runningAlerts, setRunningAlerts] = useState(false);
  const [statusMsg, setStatusMsg] = useState(
    unsubFlag === "1"
      ? "You have been unsubscribed from SkillBridge job alert emails."
      : ""
  );
  const [error, setError] = useState("");

  const fallback =
    user?.role === "recruiter"
      ? "/recruiter"
      : user?.role === "admin"
      ? "/admin"
      : "/seeker";

  const load = useCallback(async () => {
    try {
      const [nRes, pRes, oRes] = await Promise.all([
        apiRequest("/notifications"),
        apiRequest("/notifications/preferences"),
        apiRequest("/notifications/outbox"),
      ]);
      setItems(nRes.items || []);
      setPrefs(pRes.preferences || null);
      setOutbox(oRes.items || []);
    } catch (err) {
      setError(err.message || "Could not load notifications.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const markRead = async (id) => {
    await apiRequest(`/notifications/${id}/read`, { method: "PATCH" }).catch(() => {});
    setItems((prev) => prev.map((n) => (n.id === id ? { ...n, read: true } : n)));
  };

  const markAllRead = async () => {
    await apiRequest("/notifications/read-all", { method: "POST" }).catch(() => {});
    setItems((prev) => prev.map((n) => ({ ...n, read: true })));
  };

  const updatePref = async (patch) => {
    const prevPrefs = prefs;
    setPrefs((cur) => (cur ? { ...cur, ...patch } : cur));
    setSavingPrefs(true);
    setError("");
    setStatusMsg("");
    try {
      const res = await apiRequest("/notifications/preferences", {
        method: "PATCH",
        body: patch,
      });
      setPrefs(res.preferences);
      setStatusMsg("Notification preferences updated.");
    } catch (err) {
      setPrefs(prevPrefs);
      setError(err.message || "Could not update preferences.");
    } finally {
      setSavingPrefs(false);
    }
  };

  const runJobAlertsNow = async () => {
    setRunningAlerts(true);
    setError("");
    setStatusMsg("");
    try {
      const res = await apiRequest("/notifications/job-alerts/run", {
        method: "POST",
      });
      if (res.matched > 0) {
        if (res.reason === "already_notified_today" || res.deduplicated) {
          setStatusMsg(`Found ${res.matched} matching job(s). You were already notified for today.`);
        } else {
          setStatusMsg(
            `Found ${res.matched} matching job(s). In-app alert created` +
              (res.outbox?.sent ? " and email sent." : res.outbox?.skipped_quota ? " (email paused due to daily quota)." : ".")
          );
        }
      } else {
        const reasonMap = {
          no_active_jobs: "No eligible fresh jobs are available right now. Try searching in Job Explorer first.",
          alerts_disabled: "Job alert emails are currently turned off in your preferences.",
          not_due_yet: "Your next scheduled job alert is not due yet based on your frequency setting.",
          no_matches_above_threshold: "No matching jobs scored above your minimum match threshold right now.",
        };
        setStatusMsg(reasonMap[res.reason] || "No matching jobs scored above your minimum match threshold right now.");
      }
      await load();
    } catch (err) {
      setError(err.message || "Could not check job alerts.");
    } finally {
      setRunningAlerts(false);
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <BackButton fallbackTo={fallback} label="Back to Dashboard" />
          <div className="sb-glass flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-[var(--sb-border)] p-5 sm:p-6">
            <div>
              <div className="mb-1 inline-flex items-center gap-2 text-xs font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]">
                <Bell className="h-4 w-4" /> Notifications & Alerts
              </div>
              <h1 className="text-2xl font-bold text-[var(--sb-text)] sm:text-3xl">
                Alerts & Preferences
              </h1>
              <p className="mt-1 text-sm text-[var(--sb-text-muted)]">
                Manage in-app notifications, personalized job alerts, and email updates.
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              {user?.role === "job_seeker" && (
                <Button size="sm" onClick={runJobAlertsNow} disabled={runningAlerts}>
                  <Play className="mr-1.5 h-3.5 w-3.5" />
                  {runningAlerts ? "Checking..." : "Check Job Alerts"}
                </Button>
              )}
              {items.some((n) => !n.read) && (
                <Button size="sm" variant="secondary" onClick={markAllRead}>
                  <CheckCheck className="mr-1.5 h-4 w-4" /> Mark All Read
                </Button>
              )}
            </div>
          </div>
        </div>

        {error && (
          <div role="alert" className="sb-alert-error rounded-xl p-3.5 text-sm font-medium">
            {error}
          </div>
        )}

        {statusMsg && (
          <div role="status" className="sb-alert-success rounded-xl p-3.5 text-sm font-medium">
            {statusMsg}
          </div>
        )}

        {/* Preferences Panel */}
        {prefs && (
          <section className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5">
            <div className="mb-4 flex items-center gap-2 text-sm font-bold text-[var(--sb-text)]">
              <Settings2 className="h-4 w-4 text-[var(--sb-blue)]" />
              Notification Preferences
            </div>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              <label className="flex items-center justify-between gap-3 rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] px-3.5 py-2.5 text-xs font-medium text-[var(--sb-text)]">
                <span>In-app notifications</span>
                <input
                  type="checkbox"
                  checked={prefs.in_app_enabled}
                  disabled={savingPrefs}
                  onChange={(e) => updatePref({ in_app_enabled: e.target.checked })}
                />
              </label>

              {user?.role === "job_seeker" && (
                <>
                  <label className="flex items-center justify-between gap-3 rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] px-3.5 py-2.5 text-xs font-medium text-[var(--sb-text)]">
                    <span>Application status emails</span>
                    <input
                      type="checkbox"
                      checked={prefs.email_application_updates}
                      disabled={savingPrefs}
                      onChange={(e) => updatePref({ email_application_updates: e.target.checked })}
                    />
                  </label>

                  <label className="flex items-center justify-between gap-3 rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] px-3.5 py-2.5 text-xs font-medium text-[var(--sb-text)]">
                    <span>Personalized job alert emails</span>
                    <input
                      type="checkbox"
                      checked={prefs.job_alerts_email}
                      disabled={savingPrefs}
                      onChange={(e) => updatePref({ job_alerts_email: e.target.checked })}
                    />
                  </label>

                  <div className="flex items-center justify-between gap-3 rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] px-3.5 py-2 text-xs font-medium text-[var(--sb-text)]">
                    <span>Alert frequency</span>
                    <select
                      aria-label="Job alert frequency"
                      value={prefs.job_alert_frequency}
                      disabled={savingPrefs}
                      onChange={(e) => updatePref({ job_alert_frequency: e.target.value })}
                      className="rounded-lg border border-[var(--sb-border)] bg-[var(--sb-surface)] px-2 py-1 text-xs"
                    >
                      <option value="daily">Daily</option>
                      <option value="weekly">Weekly</option>
                      <option value="off">Off</option>
                    </select>
                  </div>

                  <div className="flex items-center justify-between gap-3 rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] px-3.5 py-2 text-xs font-medium text-[var(--sb-text)]">
                    <span>Minimum match %</span>
                    <input
                      type="number"
                      aria-label="Minimum match percentage"
                      min={0}
                      max={95}
                      value={prefs.min_match_score}
                      disabled={savingPrefs}
                      onChange={(e) => updatePref({ min_match_score: Number(e.target.value) })}
                      className="w-16 rounded-lg border border-[var(--sb-border)] bg-[var(--sb-surface)] px-2 py-1 text-right text-xs"
                    />
                  </div>
                </>
              )}

              {user?.role === "recruiter" && (
                <label className="flex items-center justify-between gap-3 rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] px-3.5 py-2.5 text-xs font-medium text-[var(--sb-text)]">
                  <span>Company verification emails</span>
                  <input
                    type="checkbox"
                    checked={prefs.email_recruiter_updates}
                    disabled={savingPrefs}
                    onChange={(e) => updatePref({ email_recruiter_updates: e.target.checked })}
                  />
                </label>
              )}
            </div>
          </section>
        )}

        {/* In-App Alerts */}
        {loading ? (
          <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-8 text-center text-sm text-[var(--sb-text-muted)]">
            Loading notifications...
          </div>
        ) : items.length === 0 ? (
          <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-8 text-center text-sm text-[var(--sb-text-muted)]">
            No notifications yet.
          </div>
        ) : (
          <div className="space-y-3">
            {items.map((n) => (
              <div
                key={n.id}
                className={`flex flex-col justify-between gap-3 rounded-2xl border p-4 sm:flex-row sm:items-center ${
                  n.read
                    ? "border-[var(--sb-border)] bg-[var(--sb-surface)]"
                    : "border-[var(--sb-blue)] bg-[var(--sb-blue)]/5"
                }`}
              >
                <div className="min-w-0 space-y-1">
                  <div className="flex items-center gap-2">
                    {!n.read && <span className="h-2 w-2 shrink-0 rounded-full bg-[var(--sb-blue)]" />}
                    <span className="text-sm font-bold text-[var(--sb-text)]">{n.title}</span>
                  </div>
                  <p className="text-xs text-[var(--sb-text-muted)]">{n.message}</p>
                </div>
                <div className="flex shrink-0 items-center gap-3">
                  {n.link && (
                    <Link
                      to={n.link}
                      className="text-xs font-semibold text-[var(--sb-blue-accessible)] hover:underline dark:text-[var(--sb-cyan)]"
                    >
                      Open
                    </Link>
                  )}
                  {!n.read && (
                    <button
                      type="button"
                      onClick={() => markRead(n.id)}
                      className="text-xs font-medium text-[var(--sb-text-muted)] hover:text-[var(--sb-text)]"
                    >
                      Mark read
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Recent Email Delivery Log (Honest Outbox Status) */}
        {outbox.length > 0 && (
          <section className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5">
            <div className="mb-3 flex items-center gap-2 text-sm font-bold text-[var(--sb-text)]">
              <Mail className="h-4 w-4 text-[var(--sb-blue)]" />
              Recent Email Delivery Status
            </div>
            <div className="space-y-2">
              {outbox.map((row) => (
                <div
                  key={row.id}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] px-3.5 py-2 text-xs"
                >
                  <span className="font-medium text-[var(--sb-text)]">{row.subject}</span>
                  <StatusBadge
                    tone={
                      row.status === "sent"
                        ? "success"
                        : row.status === "skipped_quota"
                        ? "warning"
                        : row.status === "failed"
                        ? "danger"
                        : "info"
                    }
                  >
                    {row.status.replace("_", " ")}
                  </StatusBadge>
                </div>
              ))}
            </div>
          </section>
        )}
      </div>
    </AppShell>
  );
}
