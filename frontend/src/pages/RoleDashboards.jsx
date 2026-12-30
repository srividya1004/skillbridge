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
  const [profile, setProfile] = useState(null);
  const [dash, setDash] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      apiRequest("/users/me/profile").catch(() => null),
      apiRequest("/users/me/dashboard").catch(() => null),
    ])
      .then(([prof, d]) => {
        setProfile(prof);
        setDash(d);
      })
      .finally(() => setLoading(false));
  }, []);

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

        {/* Onboarding prompt if profile incomplete */}
        {!loading && profile && !profile.onboarding_completed && (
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
              {dash?.latest_ats ? `${dash.latest_ats.score}%` : "Not checked"}
            </p>
            <Link to="/seeker/ats" className="text-xs text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] hover:underline mt-1 inline-block">
              {dash?.latest_ats ? `${dash.latest_ats.mode.replace("_", " ")} check` : "Run ATS check →"}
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
              <StatusBadge tone={profile?.visibility ? "success" : "neutral"}>
                {profile?.visibility ? "Recruiter Opt-In" : "Private"}
              </StatusBadge>
              <span className="text-xs font-semibold text-[var(--sb-text-muted)] inline-flex items-center gap-1">
                <Bookmark className="w-3.5 h-3.5" /> {dash?.saved_jobs_count ?? 0} saved
              </span>
            </div>
            <p className="text-xs text-[var(--sb-text-muted)] mt-1.5">
              {dash?.skills_count ?? profile?.skills?.length ?? 0} confirmed skills · {dash?.resume_count ?? 0} resumes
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
  const [company, setCompany] = useState(null);

  useEffect(() => {
    apiRequest("/recruiter/company").then(setCompany).catch(() => {});
  }, []);

  const isPending = (company?.verification_status || "pending") !== "approved";

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-[var(--sb-text)]">Recruiter Workspace</h1>
            <p className="text-sm text-[var(--sb-text-muted)]">
              Manage your company verification and upcoming hiring tools.
            </p>
          </div>
          <StatusBadge tone={isPending ? "warning" : "success"}>
            {company?.verification_status || "pending"}
          </StatusBadge>
        </div>

        {isPending && (
          <Card className="border-amber-500/40 bg-amber-500/8">
            <div className="flex items-start gap-3">
              <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-500" />
              <div>
                <h2 className="text-sm font-bold text-[var(--sb-text)]">
                  Account awaiting admin verification
                </h2>
                <p className="mt-1 text-xs text-[var(--sb-text-muted)]">
                  Protected recruiter actions (posting jobs and discovering opted-in candidates) are
                  restricted until an administrator approves your company details.
                </p>
              </div>
            </div>
          </Card>
        )}

        <Card className="space-y-2">
          <div className="flex items-center gap-2">
            <Building2 className="h-4 w-4 text-[var(--sb-blue)]" />
            <h2 className="text-base font-bold text-[var(--sb-text)]">
              {company?.company_name || "Company details"}
            </h2>
          </div>
          <p className="text-sm text-[var(--sb-text-muted)]">
            Website: {company?.company_website || "Not provided"}
          </p>
        </Card>
      </div>
    </AppShell>
  );
}

export function AdminDashboard() {
  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-[var(--sb-text)]">Admin Console</h1>
            <p className="text-sm text-[var(--sb-text-muted)]">
              Platform administration overview.
            </p>
          </div>
          <StatusBadge tone="info">
            <ShieldCheck className="h-3.5 w-3.5" /> Admin
          </StatusBadge>
        </div>

        <EmptyState
          icon={UserCheck}
          title="Admin Management Modules Coming Soon"
          description="Recruiter approvals, job moderation, taxonomy, resources, and audit dashboards are not yet enabled."
        />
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
