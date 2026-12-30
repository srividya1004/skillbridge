import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { AlertTriangle, Award, CheckCircle2, Compass, FileText, Map, Sparkles, Target } from "lucide-react";
import AppShell from "../layouts/AppShell";
import BackButton from "../components/BackButton";
import Button from "../components/Button";
import SearchableCombobox from "../components/SearchableCombobox";
import { StatusBadge } from "../components/Status";
import { apiRequest } from "../services/apiClient";

export default function SkillGapPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const jobIdParam = searchParams.get("job_id") || "";

  const [roles, setRoles] = useState([]);
  const [resumes, setResumes] = useState([]);
  const [targetRole, setTargetRole] = useState("");
  const [resumeId, setResumeId] = useState("");
  const [jobId, setJobId] = useState(jobIdParam);

  const [report, setReport] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      apiRequest("/skills/catalog").catch(() => ({ roles: [] })),
      apiRequest("/resumes").catch(() => ({ items: [] })),
      apiRequest("/skills/gaps/history").catch(() => ({ items: [] })),
    ]).then(([cat, resData, histData]) => {
      const rList = cat.roles || [];
      setRoles(rList);
      const resList = resData.items || [];
      setResumes(resList);
      const active = resList.find((r) => r.is_active) || resList[0];
      if (active) setResumeId(active.id);
      const hist = histData.items || [];
      setHistory(hist);
      if (!jobIdParam && hist.length > 0 && !report) {
        setReport(hist[0]);
        if (hist[0].target_role) setTargetRole(hist[0].target_role);
      } else if (rList.length > 0 && !targetRole) {
        setTargetRole(rList[0]);
      }
    });
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const runAnalysis = useCallback(
    async (e) => {
      if (e) e.preventDefault();
      setLoading(true);
      setError("");
      try {
        const payload = {};
        if (jobId) payload.job_id = jobId;
        else if (targetRole.trim()) payload.target_role = targetRole.trim();
        if (resumeId) payload.resume_id = resumeId;
        const data = await apiRequest("/skills/gaps", { method: "POST", body: payload });
        setReport(data);
        const histData = await apiRequest("/skills/gaps/history").catch(() => ({ items: [] }));
        setHistory(histData.items || []);
      } catch (err) {
        setError(err.message || "Could not analyze skill gaps right now.");
      } finally {
        setLoading(false);
      }
    },
    [jobId, targetRole, resumeId]
  );

  useEffect(() => {
    if (jobIdParam) {
      setJobId(jobIdParam);
      runAnalysis();
    }
  }, [jobIdParam]); // eslint-disable-line react-hooks/exhaustive-deps

  const readiness = report?.readiness_score;

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <BackButton
            fallbackTo={jobIdParam ? "/seeker/jobs" : "/seeker"}
            label={jobIdParam ? "Back to Jobs" : "Back to Dashboard"}
          />
          <div className="sb-glass rounded-2xl border border-[var(--sb-border)] p-5 sm:p-6 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="min-w-0">
            <div className="inline-flex items-center gap-2 text-xs font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] mb-1">
              <Target className="w-4 h-4" /> Skill Gap Analyzer
            </div>
            <h1 className="text-2xl sm:text-3xl font-bold text-[var(--sb-text)]">Compare Your Skills to Your Target Role</h1>
            <p className="text-sm text-[var(--sb-text-muted)] mt-1">
              See which skills match, which ones need practice, and what to learn next—with or without a resume.
            </p>
          </div>
          <img
            src="/illustrations/feature-skillgap.webp"
            alt="Skill gap analysis illustration"
            loading="lazy"
            className="w-24 h-24 sm:w-28 sm:h-28 object-cover rounded-2xl border border-[var(--sb-border)] shrink-0 self-start lg:self-center"
          />
          </div>
        </div>

        <form onSubmit={runAnalysis} className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="min-w-0">
              <label className="block text-xs font-semibold text-[var(--sb-text-muted)] mb-1.5">Target Career Role</label>
              <SearchableCombobox
                value={targetRole}
                onChange={(v) => {
                  setJobId("");
                  setTargetRole(v);
                }}
                options={roles}
                placeholder="Choose or type a role (e.g. Digital Marketing Specialist)"
              />
            </div>
            <div className="min-w-0">
              <label className="block text-xs font-semibold text-[var(--sb-text-muted)] mb-1.5">Resume Source (Optional)</label>
              <select
                value={resumeId}
                onChange={(e) => setResumeId(e.target.value)}
                className="w-full h-11 rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] px-3 text-sm text-[var(--sb-text)]"
              >
                <option value="">Use saved profile skills only</option>
                {resumes.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.original_name} (v{r.version}{r.is_active ? " · Active" : ""})
                  </option>
                ))}
              </select>
            </div>
            <div className="flex items-end gap-2">
              <Button type="submit" disabled={loading} className="w-full sm:w-auto">
                {loading ? "Analyzing..." : "Analyze Skill Gaps"}
              </Button>
              {jobId && (
                <button
                  type="button"
                  onClick={() => setJobId("")}
                  className="text-xs font-medium text-[var(--sb-text-muted)] hover:text-[var(--sb-text)] underline shrink-0"
                >
                  Clear Job Link
                </button>
              )}
            </div>
          </div>
          {jobId && (
            <div className="text-xs text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] flex items-center gap-1.5">
              <Compass className="w-3.5 h-3.5" /> Analyzing against your selected Job Explorer listing.
            </div>
          )}
          {error && <p className="text-sm text-red-600 dark:text-red-400">{error}</p>}
        </form>

        {report && (
          <div className="space-y-6">
            {/* Summary & Readiness */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
              <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 flex flex-col justify-between min-w-0">
                <div>
                  <span className="text-xs font-semibold uppercase tracking-wide text-[var(--sb-text-muted)]">Role Readiness</span>
                  <h2 className="text-lg font-bold text-[var(--sb-text)] mt-1 truncate">{report.target_label}</h2>
                  <p className="text-xs text-[var(--sb-text-muted)]">{report.industry}</p>
                </div>
                <div className="mt-4">
                  {readiness !== null && readiness !== undefined ? (
                    <>
                      <div className="flex items-baseline justify-between mb-1.5">
                        <span className="text-3xl font-extrabold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]">{readiness}%</span>
                        <span className="text-xs text-[var(--sb-text-muted)]">Based on confirmed &amp; assessed skills</span>
                      </div>
                      <div className="h-2.5 w-full rounded-full bg-[var(--sb-bg)] overflow-hidden border border-[var(--sb-border)]">
                        <div
                          className="h-full rounded-full bg-gradient-to-r from-[var(--sb-blue)] to-[var(--sb-green)] transition-all duration-500"
                          style={{ width: `${Math.min(100, Math.max(4, readiness))}%` }}
                        />
                      </div>
                    </>
                  ) : (
                    <p className="text-sm text-[var(--sb-text-muted)]">Not enough job requirements listed to calculate readiness.</p>
                  )}
                </div>
              </div>

              <div className="lg:col-span-2 rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 flex flex-col justify-between gap-4 min-w-0">
                <div className="grid grid-cols-3 gap-3 text-center">
                  <div className="rounded-xl bg-[var(--sb-bg)] p-3 border border-[var(--sb-border)]">
                    <div className="text-2xl font-bold text-[var(--sb-green-accessible)] dark:text-[var(--sb-green)]">{report.matching_skills?.length || 0}</div>
                    <div className="text-xs text-[var(--sb-text-muted)]">Matching</div>
                  </div>
                  <div className="rounded-xl bg-[var(--sb-bg)] p-3 border border-[var(--sb-border)]">
                    <div className="text-2xl font-bold text-amber-600 dark:text-amber-400">{report.needs_improvement?.length || 0}</div>
                    <div className="text-xs text-[var(--sb-text-muted)]">Needs Practice</div>
                  </div>
                  <div className="rounded-xl bg-[var(--sb-bg)] p-3 border border-[var(--sb-border)]">
                    <div className="text-2xl font-bold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]">
                      {(report.missing_required?.length || 0) + (report.missing_preferred?.length || 0)}
                    </div>
                    <div className="text-xs text-[var(--sb-text-muted)]">To Learn</div>
                  </div>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Button onClick={() => navigate(`/seeker/roadmap?role=${encodeURIComponent(targetRole || report.target_label)}`)}>
                    <Map className="w-4 h-4 mr-1.5" /> Build Learning Roadmap
                  </Button>
                  <Link to="/seeker/assessments">
                    <Button variant="secondary">
                      <Award className="w-4 h-4 mr-1.5" /> Verify Skills with Assessment
                    </Button>
                  </Link>
                </div>
              </div>
            </div>

            {report.limitations?.length > 0 && (
              <div className="rounded-xl border border-[var(--sb-border)] border-l-4 border-l-[var(--sb-blue)] bg-[var(--sb-surface)] p-4 text-xs sm:text-sm text-[var(--sb-text)] space-y-1">
                <div className="font-semibold flex items-center gap-1.5 text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]">
                  <AlertTriangle className="w-4 h-4 shrink-0" /> What to keep in mind
                </div>
                {report.limitations.map((lim, idx) => (
                  <p key={idx} className="text-[var(--sb-text-muted)]">• {lim}</p>
                ))}
              </div>
            )}

            {/* Breakdown lists */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-3 min-w-0">
                <h3 className="font-bold text-[var(--sb-text)] flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-[var(--sb-green)]" /> Matching Skills
                </h3>
                {report.matching_skills?.length === 0 ? (
                  <p className="text-sm text-[var(--sb-text-muted)]">No matching skills confirmed yet. Add skills in Profile or upload a resume.</p>
                ) : (
                  <div className="space-y-2">
                    {report.matching_skills.map((m) => (
                      <div key={m.skill} className="flex items-center justify-between gap-2 rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] px-3 py-2">
                        <div className="min-w-0">
                          <span className="font-medium text-sm text-[var(--sb-text)]">{m.skill}</span>
                          <span className="ml-2 text-xs text-[var(--sb-text-muted)] capitalize">({m.priority})</span>
                        </div>
                        <StatusBadge status={m.evidence_type === "assessment_verified" ? "verified" : "active"}>
                          {m.evidence_type === "assessment_verified" ? `Assessed ${m.assessment_score}%` : m.proficiency}
                        </StatusBadge>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-3 min-w-0">
                <h3 className="font-bold text-[var(--sb-text)] flex items-center gap-2">
                  <Sparkles className="w-4 h-4 text-[var(--sb-blue)]" /> Missing &amp; Needs Practice
                </h3>
                {report.needs_improvement?.map((n) => (
                  <div key={n.skill} className="flex items-center justify-between gap-2 rounded-xl border border-amber-300/60 dark:border-amber-700/50 bg-[var(--sb-bg)] px-3 py-2">
                    <div className="min-w-0">
                      <div className="font-medium text-sm text-[var(--sb-text)]">{n.skill}</div>
                      <div className="text-xs text-[var(--sb-text-muted)]">{n.reason}</div>
                    </div>
                    <Link to={`/seeker/learning?skill=${encodeURIComponent(n.skill)}`} className="text-xs font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] shrink-0 hover:underline">
                      Practice
                    </Link>
                  </div>
                ))}
                {[...(report.missing_required || []), ...(report.missing_preferred || [])].length === 0 && (report.needs_improvement?.length || 0) === 0 ? (
                  <p className="text-sm text-[var(--sb-text-muted)]">No missing skills detected for the listed requirements.</p>
                ) : (
                  <div className="space-y-2">
                    {[...(report.missing_required || []), ...(report.missing_preferred || [])].map((m) => (
                      <div key={m.skill} className="flex items-center justify-between gap-2 rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] px-3 py-2">
                        <div className="min-w-0">
                          <span className="font-medium text-sm text-[var(--sb-text)]">{m.skill}</span>
                          <span className="ml-2 text-xs text-[var(--sb-text-muted)] capitalize">({m.priority})</span>
                          {m.prerequisites?.length > 0 && (
                            <div className="text-xs text-[var(--sb-text-muted)]">Learn first: {m.prerequisites.join(", ")}</div>
                          )}
                        </div>
                        <Link to={`/seeker/learning?skill=${encodeURIComponent(m.skill)}`} className="text-xs font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] shrink-0 hover:underline">
                          Resources
                        </Link>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            {history.length > 1 && (
              <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5">
                <h3 className="font-bold text-[var(--sb-text)] flex items-center gap-2 mb-3">
                  <FileText className="w-4 h-4 text-[var(--sb-blue)]" /> Recent Skill Gap Checks
                </h3>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                  {history.slice(0, 6).map((h) => (
                    <button
                      key={h.id}
                      type="button"
                      onClick={() => setReport(h)}
                      className="text-left rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] p-3 hover:border-[var(--sb-blue)] transition"
                    >
                      <div className="font-semibold text-sm text-[var(--sb-text)] truncate">{h.target_label}</div>
                      <div className="text-xs text-[var(--sb-text-muted)] mt-0.5">
                        Readiness: {h.readiness_score !== null && h.readiness_score !== undefined ? `${h.readiness_score}%` : "N/A"}
                      </div>
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </AppShell>
  );
}
