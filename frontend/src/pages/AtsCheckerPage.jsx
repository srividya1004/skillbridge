import { useCallback, useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import {
  AlertTriangle,
  Award,
  CheckCircle2,
  Download,
  FileSearch,
  Info,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import AtsGauge from "../components/AtsGauge";
import BackButton from "../components/BackButton";
import Button from "../components/Button";
import Card from "../components/Card";
import FormField, { inputClassName } from "../components/FormField";
import { EmptyState, StatusBadge } from "../components/Status";
import AppShell from "../layouts/AppShell";
import { apiRequest } from "../services/apiClient";

const DEFAULT_ROLES = [
  "Software Engineer",
  "Backend Developer",
  "Frontend Developer",
  "Data Analyst",
  "ML Engineer",
  "Product Analyst",
  "Other",
];

export default function AtsCheckerPage() {
  const location = useLocation();
  const navState = location.state || {};
  const [resumes, setResumes] = useState([]);
  const [selectedResumeId, setSelectedResumeId] = useState("");
  const [roleOptions, setRoleOptions] = useState(DEFAULT_ROLES);
  const [targetRole, setTargetRole] = useState(navState.targetRole || "Backend Developer");
  const [customRole, setCustomRole] = useState("");
  const [mode, setMode] = useState(navState.mode === "job_specific" ? "job_specific" : "general");
  const [jobDescription, setJobDescription] = useState(navState.jobDescription || "");

  const [result, setResult] = useState(null);
  const [staleWarning, setStaleWarning] = useState(false);
  const [history, setHistory] = useState([]);
  const [rewrites, setRewrites] = useState([]);
  const [selectedRewrites, setSelectedRewrites] = useState({});
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const loadInitialData = useCallback(async () => {
    try {
      const [resData, profData, histData] = await Promise.all([
        apiRequest("/resumes"),
        apiRequest("/users/me/profile").catch(() => null),
        apiRequest("/ats/history").catch(() => ({ items: [] })),
      ]);

      const rItems = resData?.items || [];
      setResumes(rItems);
      const active = rItems.find((r) => r.is_active) || rItems[0];
      if (active) setSelectedResumeId(active.id);

      if (profData?.target_roles?.length) {
        const merged = Array.from(new Set([...profData.target_roles, ...DEFAULT_ROLES]));
        setRoleOptions(merged);
        setTargetRole(profData.target_roles[0]);
        if (profData.other_role) setCustomRole(profData.other_role);
      }

      const hItems = histData?.items || [];
      setHistory(hItems);
      if (hItems.length) setResult(hItems[0]);
    } catch {
      // Handled gracefully
    }
  }, []);

  useEffect(() => {
    loadInitialData();
  }, [loadInitialData]);

  const effectiveRole = targetRole === "Other" ? customRole.trim() : targetRole;

  const markStaleIfResultMismatch = (nextMode, nextResumeId) => {
    if (!result) return;
    if (result.mode !== nextMode || (nextResumeId && result.resume_id !== nextResumeId)) {
      setStaleWarning(true);
    }
  };

  const handleEvaluate = async (e) => {
    e.preventDefault();
    setRunning(true);
    setError("");
    setNotice("");
    setRewrites([]);
    setStaleWarning(false);
    try {
      const data = await apiRequest("/ats/evaluate", {
        method: "POST",
        body: {
          resume_id: selectedResumeId || undefined,
          mode,
          ...(mode === "job_specific"
            ? { target_role: effectiveRole, job_description: jobDescription }
            : {}),
        },
      });
      setResult(data);
      const hist = await apiRequest("/ats/history");
      setHistory(hist.items || []);
    } catch (err) {
      setError(err.message || "ATS evaluation failed.");
    } finally {
      setRunning(false);
    }
  };

  const handleFetchRewrites = async () => {
    if (!result?.id) return;
    setError("");
    try {
      const data = await apiRequest(`/ats/${result.id}/rewrite-suggestions`, { method: "POST" });
      setRewrites(data.suggestions || []);
      setSelectedRewrites({});
    } catch (err) {
      setError(err.message);
    }
  };

  const handleApplyRewrites = async () => {
    const approvedBullets = rewrites
      .filter((r) => selectedRewrites[r.id] && r.section === "Experience / Projects")
      .map((r) => r.proposed);
    if (!approvedBullets.length) {
      setNotice("Select at least one Experience / Projects rewrite to apply.");
      return;
    }
    try {
      await apiRequest(`/ats/${result.id}/apply-rewrites`, {
        method: "POST",
        body: { experience: approvedBullets },
      });
      setNotice("Approved rewrites saved to the evaluated resume. Re-run ATS evaluation to compare updated score.");
    } catch (err) {
      setError(err.message);
    }
  };

  const severityTone = (sev) =>
    sev === "high" ? "danger" : sev === "medium" ? "warning" : "info";

  return (
    <AppShell>
      <div className="space-y-6">
        <BackButton fallbackTo="/seeker" label="Back to Dashboard" />
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-[var(--sb-text)]">ATS Checker & Rewriter</h1>
            <p className="text-sm text-[var(--sb-text-muted)]">
              Evaluate any uploaded resume against a target role or pasted job description using explainable weighted rubrics.
            </p>
          </div>
          <Link to="/seeker/resume">
            <Button variant="secondary" size="sm">Manage Resumes</Button>
          </Link>
        </div>

        {error && (
          <div role="alert" className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-3.5 text-sm text-rose-500">
            {error}
          </div>
        )}
        {notice && (
          <div className="flex items-center gap-2 rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-3.5 text-sm text-emerald-600 dark:text-emerald-400">
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            <span>{notice}</span>
          </div>
        )}

        {/* Evaluation Controls */}
        <Card>
          <form onSubmit={handleEvaluate} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              <FormField id="resumeSelect" label="Select Resume to Evaluate">
                <select
                  id="resumeSelect"
                  value={selectedResumeId}
                  onChange={(e) => {
                    setSelectedResumeId(e.target.value);
                    markStaleIfResultMismatch(mode, e.target.value);
                  }}
                  className={inputClassName}
                >
                  {resumes.length === 0 && <option value="">No resumes uploaded</option>}
                  {resumes.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.original_name} (v{r.version}){r.is_active ? " — Active" : ""}
                    </option>
                  ))}
                </select>
              </FormField>

              {mode === "job_specific" && (
                <FormField id="roleSelect" label="Target Career Role">
                  <select
                    id="roleSelect"
                    value={targetRole}
                    onChange={(e) => setTargetRole(e.target.value)}
                    className={inputClassName}
                  >
                    {roleOptions.map((r) => (
                      <option key={r} value={r}>{r}</option>
                    ))}
                  </select>
                </FormField>
              )}

              {mode === "job_specific" && targetRole === "Other" && (
                <FormField id="customRoleInput" label="Specify Other Role">
                  <input
                    id="customRoleInput"
                    value={customRole}
                    onChange={(e) => setCustomRole(e.target.value)}
                    placeholder="e.g., Clinical Data Coordinator"
                    className={inputClassName}
                  />
                </FormField>
              )}
            </div>

            <div className="flex flex-wrap gap-2">
              {[
                { id: "general", label: "General ATS Score" },
                { id: "job_specific", label: "Job-Specific ATS Score" },
              ].map((m) => (
                <button
                  key={m.id}
                  type="button"
                  onClick={() => {
                    setMode(m.id);
                    markStaleIfResultMismatch(m.id, selectedResumeId);
                  }}
                  className={`sb-transition rounded-xl border px-4 py-2 text-sm font-medium ${
                    mode === m.id
                      ? "border-[var(--sb-blue)] bg-[var(--sb-blue)]/12 text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]"
                      : "border-[var(--sb-border)] bg-[var(--sb-surface)] text-[var(--sb-text-muted)]"
                  }`}
                >
                  {m.label}
                </button>
              ))}
            </div>

            {mode === "job_specific" && (
              <FormField
                id="jdInput"
                label="Paste Target Job Description"
                required
                hint="Evaluated against your selected resume using required/preferred skill coverage and keyword relevance."
              >
                <textarea
                  id="jdInput"
                  rows={5}
                  required
                  value={jobDescription}
                  onChange={(e) => setJobDescription(e.target.value)}
                  placeholder="Paste required skills, responsibilities, and qualifications..."
                  className={inputClassName}
                />
              </FormField>
            )}

            <Button type="submit" disabled={running || resumes.length === 0}>
              <FileSearch className="h-4 w-4" />
              {running ? "Evaluating..." : "Run ATS Evaluation"}
            </Button>
          </form>
        </Card>

        {staleWarning && result && (
          <Card className="border-amber-500/40 bg-amber-500/10">
            <div className="flex items-center gap-2.5 text-xs text-[var(--sb-text)]">
              <AlertTriangle className="h-4 w-4 shrink-0 text-amber-500" />
              <span>
                You changed the evaluation mode or selected resume. Click <strong>Run ATS Evaluation</strong> above to generate a fresh result—do not confuse the previous{" "}
                <strong>{result.mode === "job_specific" ? "Job-Specific" : "General"}</strong> score below with your new selection.
              </span>
            </div>
          </Card>
        )}

        {!result ? (
          <EmptyState
            icon={TrendingUp}
            title="No ATS evaluation yet"
            description="Upload a resume in Resume Analyzer, select your target role above, and run General or Job-Specific ATS evaluation."
          />
        ) : (
          <div className="grid gap-6 lg:grid-cols-12">
            {/* Main Results Column */}
            <div className="space-y-5 lg:col-span-8">
              {/* Gauge + Summary */}
              <Card className="grid items-center gap-6 sm:grid-cols-12">
                <div className="sm:col-span-5">
                  <AtsGauge score={result.total_score} />
                </div>
                <div className="space-y-2.5 sm:col-span-7">
                  <div className="flex flex-wrap items-center gap-2">
                    <StatusBadge tone="info">
                      {result.mode === "job_specific" ? "Job-Specific" : "General"} • v{result.resume_version}
                    </StatusBadge>
                    {result.comparable && result.score_delta !== null && (
                      <StatusBadge tone={result.score_delta >= 0 ? "success" : "warning"}>
                        {result.score_delta >= 0 ? `+${result.score_delta}` : result.score_delta} vs{" "}
                        {result.compared_same_resume
                          ? "prior run"
                          : result.compared_resume_name
                          ? `${result.compared_resume_name} (different resume)`
                          : "prior version"}
                      </StatusBadge>
                    )}
                  </div>
                  <p className="text-sm leading-relaxed text-[var(--sb-text)]">
                    {result.summary}
                  </p>
                  <p className="text-xs text-[var(--sb-text-muted)]">
                    Resume: <strong>{result.resume_name}</strong>
                    {result.target_role ? ` • Target Role: ${result.target_role}` : ""}
                  </p>
                  <div className="pt-1">
                    <a href={`/api/v1/ats/${result.id}/report`} target="_blank" rel="noreferrer">
                      <Button variant="secondary" size="sm">
                        <Download className="h-4 w-4" /> Download PDF Report
                      </Button>
                    </a>
                  </div>
                </div>
              </Card>

              {/* Graphical Section-Wise Scores */}
              <Card className="space-y-3.5">
                <h2 className="text-base font-bold text-[var(--sb-text)]">Section-Wise Score Breakdown</h2>
                {(result.breakdown || []).map((c) => (
                  <div key={c.criterion} className="space-y-1">
                    <div className="flex justify-between text-xs font-medium text-[var(--sb-text)]">
                      <span>{c.label}</span>
                      <span>
                        {c.points} / {c.weight} ({Math.round(c.fraction * 100)}%)
                      </span>
                    </div>
                    <div className="h-2.5 overflow-hidden rounded-full bg-[var(--sb-surface-subtle)]">
                      <div
                        className="sb-transition h-full rounded-full bg-gradient-to-r from-[#087DB4] via-[#00A9C5] to-[#10B981]"
                        style={{ width: `${Math.round(c.fraction * 100)}%` }}
                      />
                    </div>
                    <p className="text-[11px] text-[var(--sb-text-muted)]">{c.evidence}</p>
                  </div>
                ))}
              </Card>

              {/* Potential ATS Issues & Achievement Impact */}
              <div className="grid gap-5 sm:grid-cols-2">
                <Card className="space-y-3">
                  <h2 className="text-base font-bold text-[var(--sb-text)]">Potential ATS Issues</h2>
                  {result.issues?.length ? (
                    <div className="space-y-2.5">
                      {result.issues.map((iss, i) => (
                        <div key={`${iss.section}-${i}`} className="rounded-xl border border-[var(--sb-border)] p-3 text-xs">
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-bold text-[var(--sb-text)]">{iss.section}</span>
                            <StatusBadge tone={severityTone(iss.severity)}>{iss.severity}</StatusBadge>
                          </div>
                          <p className="mt-1 text-[var(--sb-text)]">{iss.message}</p>
                          {iss.evidence && <p className="mt-0.5 text-[11px] text-[var(--sb-text-muted)]">{iss.evidence}</p>}
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-xs text-[var(--sb-text-muted)]">No major ATS issues detected.</p>
                  )}
                </Card>

                <Card className="space-y-3">
                  <div className="flex items-center gap-2">
                    <Award className="h-4 w-4 text-[var(--sb-green)]" />
                    <h2 className="text-base font-bold text-[var(--sb-text)]">Achievement & Readability</h2>
                  </div>
                  <div className="grid grid-cols-2 gap-2 text-xs">
                    <div className="rounded-xl bg-[var(--sb-surface-subtle)] p-2.5">
                      <p className="text-[var(--sb-text-muted)]">Quantified Bullets</p>
                      <p className="text-base font-bold text-[var(--sb-text)]">
                        {result.achievement_analysis?.impact_bullets_count ?? 0} / {result.achievement_analysis?.total_work_bullets ?? 0}
                      </p>
                    </div>
                    <div className="rounded-xl bg-[var(--sb-surface-subtle)] p-2.5">
                      <p className="text-[var(--sb-text-muted)]">Action-Verb Starts</p>
                      <p className="text-base font-bold text-[var(--sb-text)]">
                        {result.achievement_analysis?.action_verb_bullets ?? 0}
                      </p>
                    </div>
                  </div>
                  <div className="space-y-1.5 pt-1 text-xs text-[var(--sb-text-muted)]">
                    {(result.readability_notes || []).map((n) => (
                      <p key={n} className="flex items-start gap-1.5">
                        <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--sb-blue)]" />
                        <span>{n}</span>
                      </p>
                    ))}
                  </div>
                </Card>
              </div>

              {/* Keywords */}
              {(result.matched_skills?.length > 0 || result.missing_skills?.length > 0) && (
                <Card className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <p className="mb-2 text-xs font-bold text-[var(--sb-text)]">Strong / Matched Skills</p>
                    <div className="flex flex-wrap gap-1.5">
                      {result.matched_skills.map((s) => (
                        <StatusBadge key={s} tone="success">{s}</StatusBadge>
                      ))}
                    </div>
                  </div>
                  {result.missing_skills?.length > 0 && (
                    <div>
                      <p className="mb-2 text-xs font-bold text-[var(--sb-text)]">Missing / Un-evidenced Keywords</p>
                      <div className="flex flex-wrap gap-1.5">
                        {result.missing_skills.map((s) => (
                          <StatusBadge key={s} tone="warning">{s}</StatusBadge>
                        ))}
                      </div>
                    </div>
                  )}
                </Card>
              )}

              {/* Rewriting */}
              <Card className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="text-base font-bold text-[var(--sb-text)]">
                    Non-Fabricating Rewrite Suggestions
                  </h2>
                  <Button size="sm" variant="secondary" onClick={handleFetchRewrites}>
                    <Sparkles className="h-3.5 w-3.5" /> Generate Rewrite Suggestions
                  </Button>
                </div>

                {rewrites.length > 0 && (
                  <div className="space-y-3 border-t border-[var(--sb-border)] pt-3">
                    {rewrites.map((rw) => (
                      <label
                        key={rw.id}
                        className="flex cursor-pointer items-start gap-3 rounded-xl border border-[var(--sb-border)] p-3 text-xs"
                      >
                        <input
                          type="checkbox"
                          checked={Boolean(selectedRewrites[rw.id])}
                          onChange={(e) =>
                            setSelectedRewrites({ ...selectedRewrites, [rw.id]: e.target.checked })
                          }
                          className="mt-1 h-4 w-4 accent-[var(--sb-blue)]"
                        />
                        <div className="space-y-1">
                          <span className="font-bold text-[var(--sb-text)]">{rw.section}</span>
                          <p className="text-[var(--sb-text-muted)] line-through">{rw.original}</p>
                          <p className="font-medium text-[var(--sb-text)]">{rw.proposed}</p>
                          <p className="text-[11px] text-[var(--sb-text-muted)]">{rw.reason}</p>
                        </div>
                      </label>
                    ))}
                    <Button size="sm" onClick={handleApplyRewrites}>
                      Apply Approved Edits
                    </Button>
                  </div>
                )}
              </Card>
            </div>

            {/* History Sidebar */}
            <div className="space-y-3 lg:col-span-4">
              <h2 className="text-sm font-bold uppercase tracking-wider text-[var(--sb-text-muted)]">
                Analysis History
              </h2>
              {history.map((h) => (
                <Card
                  key={h.id}
                  className={`cursor-pointer p-4 sb-transition ${
                    result?.id === h.id ? "border-[var(--sb-blue)]" : ""
                  }`}
                >
                  <div
                    onClick={() => {
                      setResult(h);
                      setStaleWarning(false);
                    }}
                    className="flex items-center justify-between gap-2"
                  >
                    <div className="min-w-0">
                      <p className="text-sm font-bold text-[var(--sb-text)]">
                        {h.total_score} / 100
                      </p>
                      <p className="truncate text-xs text-[var(--sb-text-muted)]">
                        {h.mode === "job_specific" ? "Job-Specific" : "General"} • {h.resume_name} (v{h.resume_version})
                      </p>
                      {h.target_role && (
                        <p className="truncate text-[11px] text-[var(--sb-text-muted)]">
                          Role: {h.target_role}
                        </p>
                      )}
                    </div>
                    {h.comparable && h.score_delta !== null && (
                      <StatusBadge tone={h.score_delta >= 0 ? "success" : "warning"}>
                        {h.score_delta >= 0 ? `+${h.score_delta}` : h.score_delta}
                      </StatusBadge>
                    )}
                  </div>
                </Card>
              ))}
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
