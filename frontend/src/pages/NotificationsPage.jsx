import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Bell, CheckCheck } from "lucide-react";
import AppShell from "../layouts/AppShell";
import BackButton from "../components/BackButton";
import Button from "../components/Button";
import { useAuth } from "../context/AuthContext";
import { apiRequest } from "../services/apiClient";

export default function NotificationsPage() {
  const { user } = useAuth();
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fallback = user?.role === "recruiter" ? "/recruiter" : user?.role === "admin" ? "/admin" : "/seeker";

  const load = () => {
    apiRequest("/notifications")
      .then((d) => setItems(d.items || []))
      .catch((err) => setError(err.message || "Could not load notifications."))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const markRead = async (id) => {
    await apiRequest(`/notifications/${id}/read`, { method: "PATCH" }).catch(() => {});
    setItems((prev) => prev.map((n) => (n.id === id ? { ...n, read: true } : n)));
  };

  const markAllRead = async () => {
    await apiRequest("/notifications/read-all", { method: "POST" }).catch(() => {});
    setItems((prev) => prev.map((n) => ({ ...n, read: true })));
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <BackButton fallbackTo={fallback} label="Back to Dashboard" />
          <div className="sb-glass rounded-2xl border border-[var(--sb-border)] p-5 sm:p-6 flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="inline-flex items-center gap-2 text-xs font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] mb-1">
                <Bell className="w-4 h-4" /> Notifications
              </div>
              <h1 className="text-2xl sm:text-3xl font-bold text-[var(--sb-text)]">In-App Alerts</h1>
              <p className="text-sm text-[var(--sb-text-muted)] mt-1">
                Application updates, interview details, and verification alerts appear here.
              </p>
            </div>
            {items.some((n) => !n.read) && (
              <Button size="sm" variant="secondary" onClick={markAllRead}>
                <CheckCheck className="w-4 h-4 mr-1.5" /> Mark All Read
              </Button>
            )}
          </div>
        </div>

        {error && <p className="text-sm text-red-600 dark:text-red-400">{error}</p>}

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
                className={`rounded-2xl border p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 ${
                  n.read
                    ? "border-[var(--sb-border)] bg-[var(--sb-surface)]"
                    : "border-[var(--sb-blue)] bg-[var(--sb-blue)]/5"
                }`}
              >
                <div className="space-y-1 min-w-0">
                  <div className="flex items-center gap-2">
                    {!n.read && <span className="w-2 h-2 rounded-full bg-[var(--sb-blue)] shrink-0" />}
                    <span className="font-bold text-sm text-[var(--sb-text)]">{n.title}</span>
                  </div>
                  <p className="text-xs text-[var(--sb-text-muted)]">{n.message}</p>
                </div>
                <div className="flex items-center gap-3 shrink-0">
                  {n.link && (
                    <Link to={n.link} className="text-xs font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] hover:underline">
                      Open
                    </Link>
                  )}
                  {!n.read && (
                    <button type="button" onClick={() => markRead(n.id)} className="text-xs text-[var(--sb-text-muted)] hover:text-[var(--sb-text)]">
                      Mark read
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
