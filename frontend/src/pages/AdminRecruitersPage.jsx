import { useCallback, useEffect, useState } from "react";
import { ShieldCheck } from "lucide-react";
import AppShell from "../layouts/AppShell";
import BackButton from "../components/BackButton";
import Button from "../components/Button";
import { StatusBadge } from "../components/Status";
import { apiRequest } from "../services/apiClient";

export default function AdminRecruitersPage() {
  const [statusFilter, setStatusFilter] = useState("");
  const [items, setItems] = useState([]);
  const [reasons, setReasons] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    setLoading(true);
    const q = statusFilter ? `?status=${encodeURIComponent(statusFilter)}` : "";
    apiRequest(`/admin/recruiters${q}`)
      .then((d) => setItems(d.items || []))
      .catch((err) => setError(err.message || "Could not load recruiters."))
      .finally(() => setLoading(false));
  }, [statusFilter]);

  useEffect(() => {
    load();
  }, [load]);

  const decide = async (userId, decision) => {
    setError("");
    try {
      await apiRequest(`/admin/recruiters/${userId}/verification`, {
        method: "PATCH",
        body: {
          verification_status: decision,
          correction_reason: decision === "approved" ? "" : reasons[userId] || "Please update company verification details.",
        },
      });
      load();
    } catch (err) {
      setError(err.message || "Action failed.");
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <BackButton fallbackTo="/admin" label="Back to Overview" />
          <div className="sb-glass rounded-2xl border border-[var(--sb-border)] p-5 sm:p-6 flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="inline-flex items-center gap-2 text-xs font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] mb-1">
                <ShieldCheck className="w-4 h-4" /> Recruiter Approvals
              </div>
              <h1 className="text-2xl sm:text-3xl font-bold text-[var(--sb-text)]">Company Verification Queue</h1>
              <p className="text-sm text-[var(--sb-text-muted)] mt-1">
                Review recruiter company details before granting job posting and candidate discovery access.
              </p>
            </div>
            <select
              aria-label="Filter recruiters by status"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="h-10 rounded-xl border border-[var(--sb-border)] bg-[var(--sb-surface)] px-3 text-sm text-[var(--sb-text)]"
            >
              <option value="">All statuses</option>
              <option value="pending">Pending</option>
              <option value="approved">Approved</option>
              <option value="correction_requested">Correction Requested</option>
              <option value="rejected">Rejected</option>
            </select>
          </div>
        </div>

        {error && <p className="text-sm text-red-600 dark:text-red-400">{error}</p>}

        {loading ? (
          <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-8 text-center text-sm text-[var(--sb-text-muted)]">
            Loading recruiters...
          </div>
        ) : items.length === 0 ? (
          <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-8 text-center text-sm text-[var(--sb-text-muted)]">
            No recruiter applications match this filter.
          </div>
        ) : (
          <div className="space-y-4">
            {items.map((r) => (
              <div key={r.user_id} className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-3">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h2 className="font-bold text-base text-[var(--sb-text)]">{r.company_name || "Unnamed Company"}</h2>
                    <p className="text-xs text-[var(--sb-text-muted)]">
                      Recruiter: {r.name} ({r.email}) · {r.industry || "Industry N/A"}
                    </p>
                    {r.company_website && (
                      <p className="text-xs text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] mt-0.5">{r.company_website}</p>
                    )}
                  </div>
                  <StatusBadge tone={r.verification_status === "approved" ? "success" : r.verification_status === "rejected" ? "danger" : "warning"}>
                    {r.verification_status.replace("_", " ").toUpperCase()}
                  </StatusBadge>
                </div>

                <div className="flex flex-col sm:flex-row gap-2 pt-2 border-t border-[var(--sb-border)]">
                  <input
                    type="text"
                    value={reasons[r.user_id] ?? r.correction_reason ?? ""}
                    onChange={(e) => setReasons({ ...reasons, [r.user_id]: e.target.value })}
                    placeholder="Reason (required for rejection or correction request)"
                    className="flex-1 h-9 rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] px-3 text-xs text-[var(--sb-text)]"
                  />
                  <div className="flex flex-wrap gap-2">
                    <Button size="sm" onClick={() => decide(r.user_id, "approved")}>Approve</Button>
                    <Button size="sm" variant="secondary" onClick={() => decide(r.user_id, "correction_requested")}>Request Correction</Button>
                    <Button size="sm" variant="ghost" onClick={() => decide(r.user_id, "rejected")}>Reject</Button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
