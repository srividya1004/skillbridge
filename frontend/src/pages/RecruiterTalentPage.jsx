import { useEffect, useState } from "react";
import { Award, CheckCircle2, Info, Users } from "lucide-react";
import AppShell from "../layouts/AppShell";
import BackButton from "../components/BackButton";
import { StatusBadge } from "../components/Status";
import { apiRequest } from "../services/apiClient";

export default function RecruiterTalentPage() {
  const [jobs, setJobs] = useState([]);
  const [selectedJobId, setSelectedJobId] = useState("");
  const [candidates, setCandidates] = useState([]);
  const [disclaimer, setDisclaimer] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    apiRequest("/recruiter/jobs")
      .then((d) => {
        const list = d.items || [];
        setJobs(list);
        if (list.length > 0) setSelectedJobId(list[0].id);
      })
      .catch((err) => setError(err.message || "Only approved recruiters can discover talent."))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!selectedJobId) return;
    setLoading(true);
    apiRequest(`/recruiter/jobs/${selectedJobId}/candidates`)
      .then((d) => {
        setCandidates(d.items || []);
        setDisclaimer(d.disclaimer || "");
      })
      .catch((err) => setError(err.message || "Could not rank candidates."))
      .finally(() => setLoading(false));
  }, [selectedJobId]);

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <BackButton fallbackTo="/recruiter" label="Back to Dashboard" />
          <div className="sb-glass rounded-2xl border border-[var(--sb-border)] p-5 sm:p-6">
            <div className="inline-flex items-center gap-2 text-xs font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] mb-1">
              <Users className="w-4 h-4" /> Consent-Aware Candidate Discovery
            </div>
            <h1 className="text-2xl sm:text-3xl font-bold text-[var(--sb-text)]">Candidate Matching</h1>
            <p className="text-sm text-[var(--sb-text-muted)] mt-1">
              Shows only job seekers who explicitly opted in to recruiter discovery, ranked strictly on job-relevant qualifications.
            </p>
          </div>
        </div>

        <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 flex flex-col sm:flex-row sm:items-center gap-3 justify-between">
          <div className="flex-1 min-w-0">
            <label className="block text-xs font-semibold text-[var(--sb-text-muted)] mb-1.5">Select Your Job Opening</label>
            <select
              aria-label="Select job for candidate matching"
              value={selectedJobId}
              onChange={(e) => setSelectedJobId(e.target.value)}
              className="w-full h-11 rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] px-3 text-sm text-[var(--sb-text)]"
            >
              {jobs.length === 0 && <option value="">No jobs posted yet</option>}
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>{j.title} ({j.status})</option>
              ))}
            </select>
          </div>
        </div>

        {disclaimer && (
          <div className="rounded-xl border border-[var(--sb-border)] border-l-4 border-l-[var(--sb-blue)] bg-[var(--sb-surface)] p-3.5 text-xs text-[var(--sb-text)] flex items-center gap-2">
            <Info className="w-4 h-4 text-[var(--sb-blue)] shrink-0" />
            <span>{disclaimer}</span>
          </div>
        )}

        {error && <p className="text-sm text-red-600 dark:text-red-400">{error}</p>}

        {loading ? (
          <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-8 text-center text-sm text-[var(--sb-text-muted)]">
            Ranking opted-in candidates...
          </div>
        ) : candidates.length === 0 ? (
          <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-8 text-center text-sm text-[var(--sb-text-muted)]">
            No opted-in candidates available for this job yet.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {candidates.map((c) => (
              <div key={c.user_id} className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-3 min-w-0">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <h2 className="font-bold text-base text-[var(--sb-text)] truncate">{c.display_name}</h2>
                    <p className="text-xs text-[var(--sb-text-muted)] capitalize">
                      {c.career_stage} · {c.location || "Location N/A"}
                    </p>
                  </div>
                  <div className="text-right shrink-0">
                    <div className="text-xl font-extrabold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]">
                      {c.match_score}%
                    </div>
                    <div className="text-[10px] text-[var(--sb-text-muted)]">Relevance</div>
                  </div>
                </div>

                {c.verified_matched_skills?.length > 0 && (
                  <div className="space-y-1">
                    <div className="text-[11px] font-semibold text-[var(--sb-green-accessible)] dark:text-[var(--sb-green)] flex items-center gap-1">
                      <Award className="w-3.5 h-3.5" /> Assessment-Verified Matches
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {c.verified_matched_skills.map((s) => (
                        <StatusBadge key={s} tone="success">{s} ({c.assessed_skills[s]?.score_pct}%)</StatusBadge>
                      ))}
                    </div>
                  </div>
                )}

                {c.self_reported_matched_skills?.length > 0 && (
                  <div className="space-y-1">
                    <div className="text-[11px] font-semibold text-[var(--sb-text-muted)] flex items-center gap-1">
                      <CheckCircle2 className="w-3.5 h-3.5" /> Self-Reported / Resume Matches
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {c.self_reported_matched_skills.map((s) => (
                        <StatusBadge key={s} tone="info">{s}</StatusBadge>
                      ))}
                    </div>
                  </div>
                )}

                {c.missing_skills?.length > 0 && (
                  <div className="text-xs text-[var(--sb-text-muted)]">
                    <strong>Missing:</strong> {c.missing_skills.join(", ")}
                  </div>
                )}

                {c.unknown_criteria?.length > 0 && (
                  <div className="text-[11px] text-[var(--sb-text-muted)]">
                    Not specified by candidate: {c.unknown_criteria.join(", ")}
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
