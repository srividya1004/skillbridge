import { useEffect, useState } from "react";
import { Briefcase, Users } from "lucide-react";
import AppShell from "../layouts/AppShell";
import BackButton from "../components/BackButton";
import { StatusBadge } from "../components/Status";
import { apiRequest } from "../services/apiClient";

export default function AdminUsersJobsPage() {
  const [users, setUsers] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [tab, setTab] = useState("users");
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      apiRequest("/admin/users").catch(() => ({ items: [] })),
      apiRequest("/admin/jobs").catch(() => ({ items: [] })),
    ]).then(([u, j]) => {
      setUsers(u.items || []);
      setJobs(j.items || []);
    });
  }, []);

  const toggleUserStatus = async (u) => {
    const next = u.status === "active" ? "suspended" : "active";
    try {
      await apiRequest(`/admin/users/${u.id}/status`, { method: "PATCH", body: { status: next } });
      setUsers((prev) => prev.map((x) => (x.id === u.id ? { ...x, status: next } : x)));
    } catch (err) {
      setError(err.message || "Could not update user status.");
    }
  };

  const moderateJob = async (j, nextStatus) => {
    try {
      await apiRequest(`/admin/jobs/${j.id}/moderation`, { method: "PATCH", body: { status: nextStatus } });
      setJobs((prev) => prev.map((x) => (x.id === j.id ? { ...x, status: nextStatus } : x)));
    } catch (err) {
      setError(err.message || "Could not moderate job.");
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <BackButton fallbackTo="/admin" label="Back to Overview" />
          <div className="sb-glass rounded-2xl border border-[var(--sb-border)] p-5 sm:p-6 flex flex-wrap items-center justify-between gap-4">
            <div>
              <h1 className="text-2xl sm:text-3xl font-bold text-[var(--sb-text)]">Users &amp; Job Moderation</h1>
              <p className="text-sm text-[var(--sb-text-muted)] mt-1">
                Manage account statuses and moderate active job listings across the platform.
              </p>
            </div>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => setTab("users")}
                className={`px-3.5 py-2 rounded-xl text-xs font-semibold border ${
                  tab === "users" ? "border-[var(--sb-blue)] bg-[var(--sb-blue)]/10 text-[var(--sb-text)]" : "border-[var(--sb-border)] text-[var(--sb-text-muted)]"
                }`}
              >
                <Users className="w-3.5 h-3.5 inline mr-1" /> Users ({users.length})
              </button>
              <button
                type="button"
                onClick={() => setTab("jobs")}
                className={`px-3.5 py-2 rounded-xl text-xs font-semibold border ${
                  tab === "jobs" ? "border-[var(--sb-blue)] bg-[var(--sb-blue)]/10 text-[var(--sb-text)]" : "border-[var(--sb-border)] text-[var(--sb-text-muted)]"
                }`}
              >
                <Briefcase className="w-3.5 h-3.5 inline mr-1" /> Jobs ({jobs.length})
              </button>
            </div>
          </div>
        </div>

        {error && <p className="text-sm text-red-600 dark:text-red-400">{error}</p>}

        {tab === "users" ? (
          <div className="space-y-2.5">
            {users.map((u) => (
              <div key={u.id} className="rounded-xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-4 flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="font-bold text-sm text-[var(--sb-text)]">{u.name}</div>
                  <div className="text-xs text-[var(--sb-text-muted)]">{u.email} · {u.role}</div>
                </div>
                <div className="flex items-center gap-3">
                  <StatusBadge tone={u.status === "active" ? "success" : "danger"}>{u.status}</StatusBadge>
                  {u.role !== "admin" && (
                    <button
                      type="button"
                      onClick={() => toggleUserStatus(u)}
                      className="text-xs font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] hover:underline"
                    >
                      {u.status === "active" ? "Suspend" : "Reactivate"}
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="space-y-2.5">
            {jobs.map((j) => (
              <div key={j.id} className="rounded-xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-4 flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="font-bold text-sm text-[var(--sb-text)]">{j.title}</div>
                  <div className="text-xs text-[var(--sb-text-muted)]">{j.company_name} · {j.source} · {j.industry}</div>
                </div>
                <div className="flex items-center gap-3">
                  <StatusBadge tone={j.status === "active" ? "success" : "neutral"}>{j.status}</StatusBadge>
                  {j.status === "active" ? (
                    <button type="button" onClick={() => moderateJob(j, "moderated")} className="text-xs font-semibold text-amber-600 hover:underline">
                      Hide / Moderate
                    </button>
                  ) : (
                    <button type="button" onClick={() => moderateJob(j, "active")} className="text-xs font-semibold text-[var(--sb-green)] hover:underline">
                      Restore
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
