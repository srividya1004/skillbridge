import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  Award,
  Bookmark,
  BookOpen,
  Building2,
  Compass,
  FileSearch,
  FileText,
  Lock,
  Map as MapIcon,
  ShieldCheck,
  Target,
  UserCheck,
} from "lucide-react";
import Button from "../components/Button";
import Card from "../components/Card";
import { EmptyState, StatusBadge } from "../components/Status";
import { useAuth } from "../context/AuthContext";
import AppShell from "../layouts/AppShell";
import PublicLayout from "../layouts/PublicLayout";
import { apiRequest } from "../services/apiClient";

export function SeekerDashboard() {
  const { user } = useAuth();
  const [dash, setDash] = useState(null);
  const [loading, setLoading] = useState(true);
  const [wakingUp, setWakingUp] = useState(false);

  useEffect(() => {
    const wakeTimer = setTimeout(() => setWakingUp(true), 3500);
    apiRequest("/users/me/dashboard")
      .then((d) => setDash(d))
      .catch(() => null)
      .finally(() => {
        clearTimeout(wakeTimer);
        setWakingUp(false);
        setLoading(false);
      });
  }, []);

  const onboardingDone = dash ? dash.onboarding_completed : user?.profile?.onboarding_completed;

  const readiness = dash?.gap_summary?.readiness_score;
  const rmPct =
    dash?.active_roadmap && dash.active_roadmap.total_count > 0
      ? Math.round((dash.active_roadmap.completed_count / dash.active_roadmap.total_count) * 100)
      : 0;

  return (
    <AppShell>
      <div className="space-y-6">
        {/* Welcome Banner */}
        <div className="sb-glass rounded-2xl border border-[var(--sb-border)] p-5 sm:p-6 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="space-y-1.5 min-w-0">
            <h1 className="text-2xl sm:text-3xl font-bold text-[var(--sb-text)]">Welcome back, {user?.name}</h1>
            <p className="text-sm text-[var(--sb-text-muted)]">
              Your personalized career overview across resume readiness, job matches, skill gaps, and learning progress.
            </p>
            <div className="flex flex-wrap gap-2 pt-2">
              <Link to="/seeker/resume">
                <Button size="sm" variant="secondary"><FileText className="w-3.5 h-3.5 mr-1.5" /> Resume Analyzer</Button>
              </Link>
              <Link to="/seeker/ats">
                <Button size="sm" variant="secondary"><FileSearch className="w-3.5 h-3.5 mr-1.5" /> ATS Checker</Button>
              </Link>
              <Link to="/seeker/jobs">
                <Button size="sm" variant="secondary"><Compass className="w-3.5 h-3.5 mr-1.5" /> Job Explorer</Button>
              </Link>
              <Link to="/seeker/onboarding">
                <Button size="sm">Edit Profile &amp; Goals</Button>
              </Link>
            </div>
          </div>
          <img
            src="/illustrations/hero-ecosystem.webp"
            alt="SkillBridge career overview"
            loading="lazy"
            className="w-28 h-20 sm:w-36 sm:h-24 object-cover rounded-2xl border border-[var(--sb-border)] shrink-0 self-start lg:self-center"
          />
        </div>

        {loading && wakingUp && (
          <div className="rounded-xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-3 text-xs text-[var(--sb-text-muted)]" role="status">
            Loading dashboard data — waking up the free-tier backend can take 30–50 seconds on first visit...
          </div>
        )}

        {/* Onboarding prompt if profile incomplete */}
        {!loading && dash && !onboardingDone && (
          <div className="rounded-xl border border-[var(--sb-border)] border-l-4 border-l-[var(--sb-blue)] bg-[var(--sb-surface)] p-4 flex flex-wrap items-center justify-between gap-3">
            <div className="text-sm text-[var(--sb-text)]">
              <strong>Complete your career profile</strong> to unlock personalized job recommendations, skill gap checks, and tailored roadmaps.
            </div>
            <Link to="/seeker/onboarding">
              <Button size="sm">Finish Setup</Button>
            </Link>
          </div>
        )}

        {/* Key Real Metrics Strip */}
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Card>
            <p className="text-xs font-medium text-[var(--sb-text-muted)]">Latest ATS Score</p>
            <p className="mt-1 text-2xl font-extrabold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]">
              {dash?.latest_ats?.score != null ? `${dash.latest_ats.score}%` : "Not checked"}
            </p>
            <Link to="/seeker/ats" className="text-xs text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] hover:underline mt-1 inline-block">
              {dash?.latest_ats?.score != null ? `${(dash.latest_ats.mode || "general").replace("_", " ")} check` : "Run ATS check →"}
            </Link>
          </Card>

          <Card>
            <p className="text-xs font-medium text-[var(--sb-text-muted)]">Role Readiness</p>
            <p className="mt-1 text-2xl font-extrabold text-[var(--sb-green-accessible)] dark:text-[var(--sb-green)]">
              {readiness !== null && readiness !== undefined ? `${readiness}%` : "Not checked"}
            </p>
            <Link to="/seeker/gaps" className="text-xs text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] hover:underline mt-1 inline-block">
              {dash?.gap_summary?.target_label || "Check skill gaps →"}
            </Link>
          </Card>

          <Card>
            <p className="text-xs font-medium text-[var(--sb-text-muted)]">Learning &amp; Assessments</p>
            <p className="mt-1 text-2xl font-extrabold text-[var(--sb-text)]">
              {dash?.learning_counts?.completed ?? 0} done · {dash?.assessments?.completed_count ?? 0} quizzes
            </p>
            <Link to="/seeker/assessments" className="text-xs text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] hover:underline mt-1 inline-block">
              Verify skills →
            </Link>
          </Card>

          <Card>
            <p className="text-xs font-medium text-[var(--sb-text-muted)]">Profile &amp; Saved Jobs</p>
            <div className="mt-1.5 flex items-center gap-2">
              <StatusBadge tone={dash?.visibility ? "success" : "neutral"}>
                {dash?.visibility ? "Recruiter Opt-In" : "Private"}
              </StatusBadge>
              <span className="text-xs font-semibold text-[var(--sb-text-muted)] inline-flex items-center gap-1">
                <Bookmark className="w-3.5 h-3.5" /> {dash?.saved_jobs_count ?? 0} saved
              </span>
            </div>
            <p className="text-xs text-[var(--sb-text-muted)] mt-1.5">
              {dash?.skills_count ?? 0} confirmed skills · {dash?.resume_count ?? 0} resumes
            </p>
          </Card>
        </div>

        {/* Main 2-column grid */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
          {/* Top Recommended Jobs */}
          <div className="lg:col-span-2 rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-4 min-w-0">
            <div className="flex items-center justify-between gap-2">
              <h2 className="font-bold text-[var(--sb-text)] flex items-center gap-2">
                <Compass className="w-4 h-4 text-[var(--sb-blue)]" /> Recommended Jobs for You
              </h2>
              <Link to="/seeker/jobs" className="text-xs font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] hover:underline">
                Explore All →
              </Link>
            </div>
            {!dash?.recommended_jobs?.length ? (
              <p className="text-sm text-[var(--sb-text-muted)]">
                No job recommendations yet. Open Job Explorer to search live listings across industries.
              </p>
            ) : (
              <div className="space-y-2.5">
                {dash.recommended_jobs.map((j) => (
                  <Link
                    key={j.id}
                    to="/seeker/jobs"
                    className="flex items-center justify-between gap-3 rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] p-3.5 hover:border-[var(--sb-blue)] transition"
                  >
                    <div className="min-w-0">
                      <div className="font-semibold text-sm text-[var(--sb-text)] truncate">{j.title}</div>
                      <div className="text-xs text-[var(--sb-text-muted)] truncate">
                        {j.company_name || "Employer"} · {j.location || "Location not specified"}
                      </div>
                    </div>
                    <span className="text-xs font-bold px-2.5 py-1 rounded-full bg-[var(--sb-blue)]/10 text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] shrink-0">
                      {j.match_score !== undefined ? `${j.match_score}% match` : "View"}
                    </span>
                  </Link>
                ))}
              </div>
            )}

            {/* ATS Score Trend (Real history only) */}
            {dash?.ats_trend?.length > 0 && (
              <div className="border-t border-[var(--sb-border)] pt-4 space-y-2">
                <div className="text-xs font-semibold text-[var(--sb-text-muted)]">Recent ATS Score Trend</div>
                <div className="flex items-end gap-2 h-16">
                  {dash.ats_trend.map((pt) => (
                    <div key={pt.id} className="flex-1 flex flex-col items-center gap-1">
                      <div
                        className="w-full max-w-[36px] rounded-t-md bg-gradient-to-t from-[var(--sb-blue)] to-[var(--sb-cyan)]"
                        style={{ height: `${Math.max(12, Math.round(((pt.score || 0) / 100) * 44))}px` }}
                        title={`${pt.score}% (${pt.mode})`}
                      />
                      <span className="text-[10px] font-semibold text-[var(--sb-text-muted)]">{pt.score}%</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Right Column: Active Roadmap + Recent Activity */}
          <div className="space-y-4 min-w-0">
            <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="font-bold text-[var(--sb-text)] flex items-center gap-2 text-sm">
                  <MapIcon className="w-4 h-4 text-[var(--sb-blue)]" /> Active Career Roadmap
                </h2>
                <Link to="/seeker/roadmap" className="text-xs font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] hover:underline">
                  Open
                </Link>
              </div>
              {dash?.active_roadmap ? (
                <div className="space-y-2">
                  <div className="text-sm font-semibold text-[var(--sb-text)]">{dash.active_roadmap.target_role}</div>
                  <div className="h-2 w-full rounded-full bg-[var(--sb-bg)] overflow-hidden border border-[var(--sb-border)]">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-[var(--sb-blue)] to-[var(--sb-green)]"
                      style={{ width: `${rmPct}%` }}
                    />
                  </div>
                  <div className="text-xs text-[var(--sb-text-muted)]">
                    {dash.active_roadmap.completed_count} of {dash.active_roadmap.total_count} skills completed ({rmPct}%)
                  </div>
                </div>
              ) : (
                <div className="space-y-2">
                  <p className="text-xs text-[var(--sb-text-muted)]">No roadmap built yet. Create one for your target career role.</p>
                  <Link to="/seeker/roadmap">
                    <Button size="sm" variant="secondary" className="w-full"><Target className="w-3.5 h-3.5 mr-1.5" /> Build Roadmap</Button>
                  </Link>
                </div>
              )}
            </div>

            <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-3">
              <h2 className="font-bold text-[var(--sb-text)] text-sm flex items-center gap-2">
                <Award className="w-4 h-4 text-[var(--sb-green)]" /> Recent Activity
              </h2>
              {!dash?.recent_activity?.length ? (
                <p className="text-xs text-[var(--sb-text-muted)]">
                  Your ATS checks, skill gap analyses, roadmaps, and assessments will appear here as you use SkillBridge.
                </p>
              ) : (
                <div className="space-y-2">
                  {dash.recent_activity.map((act, idx) => (
                    <div key={idx} className="text-xs rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] px-3 py-2">
                      <div className="font-medium text-[var(--sb-text)]">{act.label}</div>
                      {act.at && (
                        <div className="text-[11px] text-[var(--sb-text-muted)] mt-0.5">
                          {new Date(act.at).toLocaleDateString("en-IN", { day: "numeric", month: "short" })}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
              <div className="pt-1 flex gap-2">
                <Link to="/seeker/learning" className="text-xs font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] hover:underline inline-flex items-center gap-1">
                  <BookOpen className="w-3.5 h-3.5" /> Learning Hub
                </Link>
              </div>
            </div>
          </div>
        </div>
      </div>
    </AppShell>
  );
}

export function RecruiterDashboard() {
  const [dash, setDash] = useState(null);

  useEffect(() => {
    apiRequest("/recruiter/dashboard").then(setDash).catch(() => {});
  }, []);

  const verStatus = dash?.verification_status || "pending";
  const isPending = verStatus !== "approved";
  const pipeline = dash?.pipeline || {};
  const maxPipe = Math.max(1, ...Object.values(pipeline));

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="sb-glass rounded-2xl border border-[var(--sb-border)] p-5 sm:p-6 flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-[var(--sb-text)]">Recruiter Workspace</h1>
            <p className="text-sm text-[var(--sb-text-muted)] mt-1">
              {dash?.company_name || "Your organization"} · Real-time hiring pipeline and consented candidate matches.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <StatusBadge tone={isPending ? "warning" : "success"}>{verStatus.replace("_", " ").toUpperCase()}</StatusBadge>
            {!isPending && (
              <Link to="/recruiter/jobs">
                <Button size="sm">+ Post New Job</Button>
              </Link>
            )}
          </div>
        </div>

        {isPending && (
          <div className="rounded-xl border border-[var(--sb-border)] border-l-4 border-l-amber-500 bg-[var(--sb-surface)] p-4 flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-start gap-3">
              <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-500" />
              <div>
                <h2 className="text-sm font-bold text-[var(--sb-text)]">Account awaiting admin verification</h2>
                <p className="mt-1 text-xs text-[var(--sb-text-muted)]">
                  {dash?.correction_reason
                    ? `Reviewer note: ${dash.correction_reason}`
                    : "Posting jobs and discovering opted-in candidates are enabled once an administrator approves your company details."}
                </p>
              </div>
            </div>
            <Link to="/recruiter/company">
              <Button size="sm" variant="secondary">Review Company Profile</Button>
            </Link>
          </div>
        )}

        <div className="grid gap-4 sm:grid-cols-3">
          <Card>
            <p className="text-xs font-medium text-[var(--sb-text-muted)]">Active Job Postings</p>
            <p className="mt-1 text-2xl font-extrabold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]">
              {dash?.active_jobs_count ?? 0}
            </p>
          </Card>
          <Card>
            <p className="text-xs font-medium text-[var(--sb-text-muted)]">Total Applications</p>
            <p className="mt-1 text-2xl font-extrabold text-[var(--sb-text)]">{dash?.total_applications ?? 0}</p>
          </Card>
          <Card>
            <p className="text-xs font-medium text-[var(--sb-text-muted)]">Interviews / Selected</p>
            <p className="mt-1 text-2xl font-extrabold text-[var(--sb-green-accessible)] dark:text-[var(--sb-green)]">
              {(pipeline.interview ?? 0) + (pipeline.selected ?? 0)}
            </p>
          </Card>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="font-bold text-sm text-[var(--sb-text)]">Recruitment Pipeline</h2>
              <Link to="/recruiter/jobs" className="text-xs font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] hover:underline">
                Manage Pipeline →
              </Link>
            </div>
            <div className="space-y-2.5">
              {Object.entries(pipeline).map(([stage, count]) => (
                <div key={stage} className="space-y-1">
                  <div className="flex justify-between text-xs">
                    <span className="capitalize font-medium text-[var(--sb-text)]">{stage.replace("_", " ")}</span>
                    <span className="text-[var(--sb-text-muted)]">{count}</span>
                  </div>
                  <div className="h-2 w-full rounded-full bg-[var(--sb-bg)] overflow-hidden">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-[var(--sb-blue)] to-[var(--sb-cyan)]"
                      style={{ width: `${count ? Math.max(8, Math.round((count / maxPipe) * 100)) : 0}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="font-bold text-sm text-[var(--sb-text)]">Top Opted-In Candidate Matches</h2>
              <Link to="/recruiter/talent" className="text-xs font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] hover:underline">
                Discover All →
              </Link>
            </div>
            {!dash?.top_candidates?.length ? (
              <p className="text-xs text-[var(--sb-text-muted)]">
                {isPending
                  ? "Candidate matching unlocks after company approval."
                  : "Post an active job to rank opted-in candidates automatically."}
              </p>
            ) : (
              <div className="space-y-2">
                {dash.top_candidates.map((c) => (
                  <div key={c.user_id} className="flex items-center justify-between rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] px-3 py-2 text-xs">
                    <div>
                      <div className="font-semibold text-[var(--sb-text)]">{c.display_name}</div>
                      <div className="text-[var(--sb-text-muted)]">{c.matched_skills?.slice(0, 3).join(", ") || "Profile match"}</div>
                    </div>
                    <span className="font-bold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]">{c.match_score}%</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </AppShell>
  );
}

export function AdminDashboard() {
  const [ov, setOv] = useState(null);
  const [days, setDays] = useState("30");

  useEffect(() => {
    apiRequest(`/admin/overview?days=${days}`).then(setOv).catch(() => {});
  }, [days]);

  const totalUsers = ov?.total_users || 0;
  const seekers = ov?.users_by_role?.job_seeker || 0;
  const recruiters = ov?.users_by_role?.recruiter || 0;
  const seekPct = totalUsers ? Math.round((seekers / totalUsers) * 100) : 0;
  const recPct = totalUsers ? Math.round((recruiters / totalUsers) * 100) : 0;

  const regTrend = ov?.registration_trend || [];
  const maxReg = Math.max(1, ...regTrend.map((r) => r.count));
  const recStatuses = ov?.recruiters_by_status || {};
  const maxRecSt = Math.max(1, ...Object.values(recStatuses));
  const appStatuses = ov?.applications_by_status || {};
  const maxAppSt = Math.max(1, ...Object.values(appStatuses));
  const industries = ov?.jobs_by_industry || [];
  const maxInd = Math.max(1, ...industries.map((i) => i.count));

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="sb-glass rounded-2xl border border-[var(--sb-border)] p-5 sm:p-6 flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-[var(--sb-text)]">Admin Console</h1>
            <p className="text-sm text-[var(--sb-text-muted)] mt-1">
              Real-time platform analytics, recruiter verification queue, moderation, and expandable catalog management.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="Analytics date range"
              value={days}
              onChange={(e) => setDays(e.target.value)}
              className="h-9 rounded-xl border border-[var(--sb-border)] bg-[var(--sb-surface)] px-3 text-xs font-semibold text-[var(--sb-text)]"
            >
              <option value="7">Last 7 days</option>
              <option value="30">Last 30 days</option>
              <option value="90">Last 90 days</option>
              <option value="all">All time</option>
            </select>
            <StatusBadge tone="info">
              <ShieldCheck className="h-3.5 w-3.5" /> Admin
            </StatusBadge>
          </div>
        </div>

        {/* KPI Cards */}
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Card>
            <p className="text-xs font-medium text-[var(--sb-text-muted)]">Total Users</p>
            <p className="mt-1 text-2xl font-extrabold text-[var(--sb-text)]">{totalUsers}</p>
            <p className="text-[11px] text-[var(--sb-text-muted)] mt-1">
              {seekers} seekers · {recruiters} recruiters · {ov?.users_by_role?.admin ?? 0} admins
            </p>
          </Card>
          <Card>
            <p className="text-xs font-medium text-[var(--sb-text-muted)]">Pending Recruiters</p>
            <p className="mt-1 text-2xl font-extrabold text-amber-600 dark:text-amber-400">
              {recStatuses.pending ?? 0}
            </p>
            <Link to="/admin/recruiters" className="text-xs text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] hover:underline">
              Review Queue →
            </Link>
          </Card>
          <Card>
            <p className="text-xs font-medium text-[var(--sb-text-muted)]">Active Jobs</p>
            <p className="mt-1 text-2xl font-extrabold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]">
              {ov?.jobs?.active ?? 0}
            </p>
            <p className="text-[11px] text-[var(--sb-text-muted)] mt-1">
              {ov?.jobs?.internal ?? 0} internal · {ov?.jobs?.external ?? 0} external
            </p>
          </Card>
          <Card>
            <p className="text-xs font-medium text-[var(--sb-text-muted)]">MongoDB Catalog</p>
            <p className="mt-1 text-sm font-bold text-[var(--sb-text)]">
              {ov?.catalog?.roles ?? 0} roles · {ov?.catalog?.questions ?? 0} Qs · {ov?.catalog?.resources ?? 0} resources
            </p>
            <Link to="/admin/taxonomy" className="text-xs text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] hover:underline">
              Manage Catalog →
            </Link>
          </Card>
        </div>

        {/* Graphical Analytics Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
          {/* Registration Trend */}
          <div className="lg:col-span-2 rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-3 min-w-0">
            <h2 className="font-bold text-sm text-[var(--sb-text)]">User Registration Trend</h2>
            {regTrend.length === 0 ? (
              <p className="text-xs text-[var(--sb-text-muted)] py-6 text-center">No user registrations recorded in this date range.</p>
            ) : (
              <div className="flex items-end gap-2 h-32 pt-2 overflow-x-auto">
                {regTrend.map((pt) => (
                  <div key={pt.date} className="flex-1 min-w-[32px] flex flex-col items-center gap-1">
                    <span className="text-[10px] font-bold text-[var(--sb-text)]">{pt.count}</span>
                    <div
                      className="w-full max-w-[34px] rounded-t-md bg-gradient-to-t from-[var(--sb-blue)] to-[var(--sb-cyan)] transition-all duration-300"
                      style={{ height: `${Math.max(10, Math.round((pt.count / maxReg) * 80))}px` }}
                    />
                    <span className="text-[10px] text-[var(--sb-text-muted)]">{pt.date.slice(5)}</span>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* User Role Distribution Donut */}
          <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-4 min-w-0">
            <h2 className="font-bold text-sm text-[var(--sb-text)]">User Role Distribution</h2>
            <div className="flex items-center gap-4">
              <div
                className="w-24 h-24 rounded-full flex items-center justify-center shrink-0"
                style={{
                  background: totalUsers
                    ? `conic-gradient(var(--sb-blue) 0% ${seekPct}%, var(--sb-cyan) ${seekPct}% ${seekPct + recPct}%, var(--sb-green) ${seekPct + recPct}% 100%)`
                    : "var(--sb-border)",
                }}
              >
                <span className="w-16 h-16 rounded-full bg-[var(--sb-surface)] flex flex-col items-center justify-center text-xs font-extrabold text-[var(--sb-text)]">
                  {totalUsers}
                  <span className="text-[9px] font-normal text-[var(--sb-text-muted)]">users</span>
                </span>
              </div>
              <div className="space-y-1.5 text-xs">
                <div className="flex items-center gap-2"><span className="w-2.5 h-2.5 rounded-full bg-[var(--sb-blue)]" /> Seekers: <strong>{seekers}</strong></div>
                <div className="flex items-center gap-2"><span className="w-2.5 h-2.5 rounded-full bg-[var(--sb-cyan)]" /> Recruiters: <strong>{recruiters}</strong></div>
                <div className="flex items-center gap-2"><span className="w-2.5 h-2.5 rounded-full bg-[var(--sb-green)]" /> Admins: <strong>{ov?.users_by_role?.admin ?? 0}</strong></div>
              </div>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
          {/* Recruiter Verification Status */}
          <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-3">
            <h2 className="font-bold text-sm text-[var(--sb-text)]">Recruiter Verification Status</h2>
            <div className="space-y-2">
              {Object.entries(recStatuses).map(([st, cnt]) => (
                <div key={st} className="space-y-1">
                  <div className="flex justify-between text-xs">
                    <span className="capitalize text-[var(--sb-text)]">{st.replace("_", " ")}</span>
                    <span className="text-[var(--sb-text-muted)]">{cnt}</span>
                  </div>
                  <div className="h-2 rounded-full bg-[var(--sb-bg)] overflow-hidden">
                    <div className="h-full rounded-full bg-[var(--sb-blue)]" style={{ width: `${cnt ? Math.max(8, Math.round((cnt / maxRecSt) * 100)) : 0}%` }} />
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Application Status Distribution */}
          <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-3">
            <h2 className="font-bold text-sm text-[var(--sb-text)]">Application Status ({ov?.total_applications ?? 0})</h2>
            <div className="space-y-2">
              {Object.entries(appStatuses).map(([st, cnt]) => (
                <div key={st} className="space-y-1">
                  <div className="flex justify-between text-xs">
                    <span className="capitalize text-[var(--sb-text)]">{st.replace("_", " ")}</span>
                    <span className="text-[var(--sb-text-muted)]">{cnt}</span>
                  </div>
                  <div className="h-2 rounded-full bg-[var(--sb-bg)] overflow-hidden">
                    <div className="h-full rounded-full bg-[var(--sb-cyan)]" style={{ width: `${cnt ? Math.max(8, Math.round((cnt / maxAppSt) * 100)) : 0}%` }} />
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Active Jobs by Industry */}
          <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-3">
            <h2 className="font-bold text-sm text-[var(--sb-text)]">Active Jobs by Industry</h2>
            {industries.length === 0 ? (
              <p className="text-xs text-[var(--sb-text-muted)]">No active job listings yet.</p>
            ) : (
              <div className="space-y-2">
                {industries.map((ind) => (
                  <div key={ind.industry} className="space-y-1">
                    <div className="flex justify-between text-xs">
                      <span className="text-[var(--sb-text)] truncate">{ind.industry}</span>
                      <span className="text-[var(--sb-text-muted)]">{ind.count}</span>
                    </div>
                    <div className="h-2 rounded-full bg-[var(--sb-bg)] overflow-hidden">
                      <div className="h-full rounded-full bg-[var(--sb-green)]" style={{ width: `${Math.max(8, Math.round((ind.count / maxInd) * 100))}%` }} />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Recent Activity */}
        <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-3">
          <h2 className="font-bold text-sm text-[var(--sb-text)] flex items-center gap-2">
            <UserCheck className="w-4 h-4 text-[var(--sb-blue)]" /> Recent Admin &amp; Recruiter Activity
          </h2>
          {!ov?.recent_audit?.length ? (
            <p className="text-xs text-[var(--sb-text-muted)]">No audit events recorded yet.</p>
          ) : (
            <div className="space-y-1.5">
              {ov.recent_audit.slice(0, 8).map((a) => (
                <div key={a.id} className="text-xs rounded-lg border border-[var(--sb-border)] bg-[var(--sb-bg)] px-3 py-2 flex justify-between gap-2">
                  <span><strong>{a.operation}</strong> ({a.role})</span>
                  <span className="text-[var(--sb-text-muted)]">{a.outcome}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}

export function PendingFeaturePage({ title }) {
  return (
    <AppShell>
      <EmptyState
        icon={Lock}
        title={`${title} — Coming Soon`}
        description="This module is not yet enabled in the current release."
      />
    </AppShell>
  );
}

export function LegalPage({ title }) {
  return (
    <PublicLayout>
      <div className="sb-container py-14">
        <Card className="max-w-3xl">
          <h1 className="text-2xl font-bold text-[var(--sb-text)]">{title}</h1>
          <p className="mt-3 text-sm leading-relaxed text-[var(--sb-text-muted)]">
            SkillBridge is a privacy-first career intelligence platform. Private user resumes,
            profiles, and conversations are never shared without explicit user consent, and profiles
            remain private by default.
          </p>
        </Card>
      </div>
    </PublicLayout>
  );
}
