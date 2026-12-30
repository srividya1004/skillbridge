import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Briefcase, Calendar, CheckCircle2, Clock, MapPin } from "lucide-react";
import AppShell from "../layouts/AppShell";
import BackButton from "../components/BackButton";
import Button from "../components/Button";
import { StatusBadge } from "../components/Status";
import { apiRequest } from "../services/apiClient";

const STATUS_TONE = {
  applied: "neutral",
  under_review: "info",
  shortlisted: "info",
  interview: "warning",
  selected: "success",
  rejected: "danger",
};

export default function ApplicationsPage() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    apiRequest("/applications")
      .then((d) => setItems(d.items || []))
      .catch((err) => setError(err.message || "Could not load applications."))
      .finally(() => setLoading(false));
  }, []);

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <BackButton fallbackTo="/seeker" label="Back to Dashboard" />
          <div className="sb-glass rounded-2xl border border-[var(--sb-border)] p-5 sm:p-6 flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="inline-flex items-center gap-2 text-xs font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] mb-1">
                <Briefcase className="w-4 h-4" /> My Applications
              </div>
              <h1 className="text-2xl sm:text-3xl font-bold text-[var(--sb-text)]">Internal Job Applications</h1>
              <p className="text-sm text-[var(--sb-text-muted)] mt-1">
                Track your submitted applications on SkillBridge. External job redirects are never marked as submitted here.
              </p>
            </div>
            <Link to="/seeker/jobs">
              <Button size="sm">Browse Jobs</Button>
            </Link>
          </div>
        </div>

        {error && <p className="text-sm text-red-600 dark:text-red-400">{error}</p>}

        {loading ? (
          <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-8 text-center text-sm text-[var(--sb-text-muted)]">
            Loading your applications...
          </div>
        ) : items.length === 0 ? (
          <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-8 text-center space-y-3">
            <p className="text-sm text-[var(--sb-text-muted)]">You have not applied to any SkillBridge internal jobs yet.</p>
            <Link to="/seeker/jobs">
              <Button size="sm" variant="secondary">Explore Open Jobs</Button>
            </Link>
          </div>
        ) : (
          <div className="space-y-4">
            {items.map((app) => (
              <div key={app.id} className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-3">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h2 className="font-bold text-base text-[var(--sb-text)]">{app.job_title}</h2>
                    <div className="flex flex-wrap items-center gap-3 text-xs text-[var(--sb-text-muted)] mt-1">
                      <span>{app.company_name}</span>
                      {app.location && (
                        <span className="inline-flex items-center gap-1"><MapPin className="w-3.5 h-3.5" /> {app.location}</span>
                      )}
                      {app.submitted_at && (
                        <span className="inline-flex items-center gap-1">
                          <Clock className="w-3.5 h-3.5" /> Applied {new Date(app.submitted_at).toLocaleDateString("en-IN", { day: "numeric", month: "short" })}
                        </span>
                      )}
                      {app.resume_name && <span>Resume: {app.resume_name}</span>}
                    </div>
                  </div>
                  <StatusBadge tone={STATUS_TONE[app.status] || "neutral"}>
                    {app.status.replace("_", " ").toUpperCase()}
                  </StatusBadge>
                </div>

                {app.interview_details && (
                  <div className="rounded-xl border border-[var(--sb-border)] border-l-4 border-l-[var(--sb-blue)] bg-[var(--sb-bg)] p-3 text-xs text-[var(--sb-text)] flex items-start gap-2">
                    <Calendar className="w-4 h-4 text-[var(--sb-blue)] shrink-0 mt-0.5" />
                    <div>
                      <span className="font-bold">Interview Details: </span>
                      {app.interview_details}
                    </div>
                  </div>
                )}

                {app.status_history?.length > 0 && (
                  <div className="flex flex-wrap gap-2 pt-1">
                    {app.status_history.map((h, i) => (
                      <span key={i} className="inline-flex items-center gap-1 text-[11px] px-2.5 py-1 rounded-full border border-[var(--sb-border)] bg-[var(--sb-bg)] text-[var(--sb-text-muted)]">
                        <CheckCircle2 className="w-3 h-3 text-[var(--sb-green)]" />
                        <span className="capitalize">{h.status.replace("_", " ")}</span>
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
