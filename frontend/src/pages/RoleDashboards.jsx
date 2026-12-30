import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AlertTriangle, Building2, Construction, Lock, ShieldCheck, UserCheck } from "lucide-react";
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

  useEffect(() => {
    apiRequest("/users/me/profile").then(setProfile).catch(() => {});
  }, []);

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-bold text-[var(--sb-text)]">Welcome, {user?.name}</h1>
            <p className="text-sm text-[var(--sb-text-muted)]">
              Manage your career profile, target roles, and discovery privacy preferences.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link to="/seeker/resume">
              <Button size="sm" variant="secondary">Resume Analyzer</Button>
            </Link>
            <Link to="/seeker/ats">
              <Button size="sm" variant="secondary">ATS Checker</Button>
            </Link>
            <Link to="/seeker/onboarding">
              <Button size="sm">Edit Profile & Goals</Button>
            </Link>
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-3">
          <Card>
            <p className="text-xs font-medium text-[var(--sb-text-muted)]">Career Stage</p>
            <p className="mt-1 text-lg font-bold capitalize text-[var(--sb-text)]">
              {profile?.career_stage || "Not set"}
            </p>
          </Card>
          <Card>
            <p className="text-xs font-medium text-[var(--sb-text-muted)]">Discovery Privacy</p>
            <div className="mt-2">
              <StatusBadge tone={profile?.visibility ? "success" : "neutral"}>
                {profile?.visibility ? "Opted in" : "Private (Default)"}
              </StatusBadge>
            </div>
          </Card>
          <Card>
            <p className="text-xs font-medium text-[var(--sb-text-muted)]">Confirmed Skills</p>
            <p className="mt-1 text-lg font-bold text-[var(--sb-text)]">
              {profile?.skills?.length ?? 0}
            </p>
          </Card>
        </div>

        <EmptyState
          icon={Construction}
          title="Additional Career Tools Coming Soon"
          description="Resume Analyzer, ATS Checker, Job Explorer, Skill Gaps, Roadmap, and SkillBridge AI are not yet enabled. No placeholder scores are shown."
        />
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
