import { Link } from "react-router-dom";
import { motion } from "motion/react";
import {
  ArrowRight,
  Building2,
  CheckCircle2,
  Compass,
  FileText,
  Lock,
  ShieldCheck,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import Button from "../components/Button";
import Card from "../components/Card";
import { StatusBadge } from "../components/Status";
import PublicLayout from "../layouts/PublicLayout";

function HeroJourneyGraphic() {
  return (
    <div className="relative mx-auto w-full max-w-lg lg:max-w-none">
      {/* Ambient gradient glow */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -inset-3 rounded-3xl bg-gradient-to-tr from-[#087DB4]/20 via-[#00A9C5]/15 to-[#10B981]/20 blur-2xl"
      />

      <div className="sb-glass relative overflow-hidden rounded-3xl p-4 sm:p-6">
        {/* Top bar */}
        <div className="mb-4 flex items-center justify-between gap-2">
          <span className="text-xs font-semibold tracking-wide text-[var(--sb-text-muted)]">
            CAREER INTELLIGENCE PIPELINE
          </span>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-[var(--sb-green)]/15 px-2.5 py-0.5 text-[11px] font-semibold text-[var(--sb-green-accessible)] dark:text-[var(--sb-green)]">
            <span className="h-1.5 w-1.5 rounded-full bg-[var(--sb-green)]" />
            Explainable Flow
          </span>
        </div>

        {/* 4-Stage Connected Node Composition: Resume -> Skills -> Matching -> Growth */}
        <div className="relative grid grid-cols-1 gap-3 sm:grid-cols-2">
          {/* Node 1: Resume Document Graphic */}
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.35 }}
            className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)]/95 p-3.5 shadow-xs"
          >
            <div className="flex items-center gap-2.5">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[#087DB4]/15 text-[#087DB4]">
                <FileText className="h-4 w-4" />
              </div>
              <div className="min-w-0">
                <p className="truncate text-xs font-bold text-[var(--sb-text)]">1. Resume Analysis</p>
                <p className="truncate text-[11px] text-[var(--sb-text-muted)]">Structured extraction</p>
              </div>
            </div>
            {/* Abstract document lines */}
            <div className="mt-3 space-y-1.5">
              <div className="h-1.5 w-4/5 rounded-full bg-[#087DB4]/35" />
              <div className="h-1.5 w-3/5 rounded-full bg-[var(--sb-border)]" />
              <div className="h-1.5 w-2/3 rounded-full bg-[#00A9C5]/35" />
            </div>
          </motion.div>

          {/* Node 2: Skill Matching Graph */}
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.35, delay: 0.08 }}
            className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)]/95 p-3.5 shadow-xs"
          >
            <div className="flex items-center gap-2.5">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[#00A9C5]/15 text-[#00A9C5]">
                <Compass className="h-4 w-4" />
              </div>
              <div className="min-w-0">
                <p className="truncate text-xs font-bold text-[var(--sb-text)]">2. Skill Matching</p>
                <p className="truncate text-[11px] text-[var(--sb-text-muted)]">Confirmed skill graph</p>
              </div>
            </div>
            {/* Abstract connected nodes */}
            <svg viewBox="0 0 180 38" className="mt-2.5 h-8 w-full" aria-hidden="true">
              <line x1="20" y1="19" x2="90" y2="10" stroke="#087DB4" strokeWidth="2" strokeOpacity="0.5" />
              <line x1="90" y1="10" x2="160" y2="22" stroke="#10B981" strokeWidth="2" strokeOpacity="0.6" />
              <line x1="20" y1="19" x2="90" y2="30" stroke="#00A9C5" strokeWidth="1.5" strokeDasharray="3 3" />
              <circle cx="20" cy="19" r="5" fill="#087DB4" />
              <circle cx="90" cy="10" r="5" fill="#00A9C5" />
              <circle cx="90" cy="30" r="4" fill="#94A3B8" />
              <circle cx="160" cy="22" r="5.5" fill="#10B981" />
            </svg>
          </motion.div>

          {/* Node 3: Job Recommendations */}
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.35, delay: 0.16 }}
            className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)]/95 p-3.5 shadow-xs"
          >
            <div className="flex items-center gap-2.5">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[#10B981]/15 text-[#10B981]">
                <ShieldCheck className="h-4 w-4" />
              </div>
              <div className="min-w-0">
                <p className="truncate text-xs font-bold text-[var(--sb-text)]">3. Role Alignment</p>
                <p className="truncate text-[11px] text-[var(--sb-text-muted)]">Matched & missing skills</p>
              </div>
            </div>
            <div className="mt-3 flex flex-wrap gap-1.5">
              <span className="rounded-md bg-[#10B981]/15 px-2 py-0.5 text-[10px] font-medium text-[#059669] dark:text-[#10B981]">
                Matched
              </span>
              <span className="rounded-md bg-[#087DB4]/12 px-2 py-0.5 text-[10px] font-medium text-[#06628E] dark:text-[#00A9C5]">
                Verified
              </span>
              <span className="rounded-md bg-[var(--sb-surface-subtle)] px-2 py-0.5 text-[10px] font-medium text-[var(--sb-text-muted)]">
                Gap
              </span>
            </div>
          </motion.div>

          {/* Node 4: Career Growth */}
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.35, delay: 0.24 }}
            className="sb-animate-float rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)]/95 p-3.5 shadow-xs"
          >
            <div className="flex items-center gap-2.5">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[#B6D934]/20 text-[#063B65] dark:text-[#B6D934]">
                <TrendingUp className="h-4 w-4" />
              </div>
              <div className="min-w-0">
                <p className="truncate text-xs font-bold text-[var(--sb-text)]">4. Career Growth</p>
                <p className="truncate text-[11px] text-[var(--sb-text-muted)]">Guided milestones</p>
              </div>
            </div>
            {/* Abstract ascending bars */}
            <div className="mt-3 flex items-end gap-1.5">
              <span className="h-2.5 w-1/4 rounded-sm bg-[#087DB4]/40" />
              <span className="h-4 w-1/4 rounded-sm bg-[#00A9C5]/60" />
              <span className="h-5.5 w-1/4 rounded-sm bg-[#10B981]/80" />
              <span className="h-7 w-1/4 rounded-sm bg-[#B6D934]" />
            </div>
          </motion.div>
        </div>

        {/* Bottom grounded note */}
        <div className="mt-4 flex items-center gap-2 rounded-xl bg-[var(--sb-surface-subtle)] px-3.5 py-2.5 text-xs text-[var(--sb-text-muted)]">
          <Lock className="h-3.5 w-3.5 shrink-0 text-[#087DB4]" />
          <span>Profiles stay private by default until you explicitly opt in.</span>
        </div>
      </div>
    </div>
  );
}

const STEPS = [
  {
    num: "01",
    title: "Build your career profile",
    desc: "Choose your career stage, target roles, and work preferences with private-by-default visibility.",
  },
  {
    num: "02",
    title: "Confirm your skills",
    desc: "Add your skills manually today, with automated resume extraction and ATS checks arriving soon.",
  },
  {
    num: "03",
    title: "Close skill gaps",
    desc: "Compare your confirmed skills against industry roles and follow prerequisite-aware roadmaps.",
  },
  {
    num: "04",
    title: "Connect on your terms",
    desc: "Opt in to recruiter discovery only when ready, with transparent, job-relevant matching.",
  },
];

export default function LandingPage() {
  return (
    <PublicLayout>
      {/* Hero */}
      <section className="relative overflow-hidden py-10 sm:py-16 lg:py-22">
        <div className="sb-container grid items-center gap-10 lg:grid-cols-12 lg:gap-12">
          <motion.div
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.35 }}
            className="lg:col-span-6"
          >
            <span className="inline-flex items-center gap-2 rounded-full border border-[var(--sb-border)] bg-[var(--sb-surface)] px-3 py-1 text-xs font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]">
              <CheckCircle2 className="h-3.5 w-3.5 text-[var(--sb-green)]" />
              Connecting Talent to Tomorrow
            </span>

            <h1 className="mt-4 text-3xl font-extrabold tracking-tight text-[var(--sb-text)] sm:text-4xl lg:text-5xl xl:text-[3.35rem] xl:leading-[1.1]">
              AI-powered career clarity,{" "}
              <span className="bg-gradient-to-r from-[#087DB4] via-[#00A9C5] to-[#10B981] bg-clip-text text-transparent">
                built on real skills
              </span>
            </h1>

            <p className="mt-4 max-w-xl text-sm leading-relaxed text-[var(--sb-text-muted)] sm:text-base lg:text-lg">
              SkillBridge helps students, fresh graduates, and experienced professionals map their
              skills to industry expectations, close gaps with structured roadmaps, and connect
              with verified recruiters privately.
            </p>

            <div className="mt-6 flex flex-col gap-3 sm:mt-8 sm:flex-row sm:items-center">
              <Link to="/auth?mode=register&role=job_seeker" className="w-full sm:w-auto">
                <Button size="lg" className="w-full sm:w-auto">
                  Start as Job Seeker <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link to="/auth?mode=register&role=recruiter" className="w-full sm:w-auto">
                <Button variant="secondary" size="lg" className="w-full sm:w-auto">
                  Recruiter Sign Up
                </Button>
              </Link>
            </div>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, scale: 0.98 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.4, delay: 0.08 }}
            className="lg:col-span-6"
          >
            <HeroJourneyGraphic />
          </motion.div>
        </div>
      </section>

      {/* Unique Feature Compositions */}
      <section
        id="features"
        className="scroll-mt-20 border-t border-[var(--sb-border)] bg-[var(--sb-surface)]/45 py-12 sm:py-16 lg:py-20"
      >
        <div className="sb-container">
          <div className="max-w-2xl">
            <h2 className="text-2xl font-bold text-[var(--sb-text)] sm:text-3xl">
              Designed for clarity and trust
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-[var(--sb-text-muted)] sm:text-base">
              Every insight is grounded in your confirmed profile—no fabricated scores or hidden sharing.
            </p>
          </div>

          <div className="mt-8 grid gap-5 lg:grid-cols-12">
            {/* Feature 1: Explainable ATS & Resume Review (Abstract Document Composition) */}
            <Card className="sb-transition flex flex-col justify-between gap-5 hover:border-[var(--sb-blue)] lg:col-span-7">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <StatusBadge tone="neutral">Coming soon</StatusBadge>
                  <h3 className="mt-2.5 text-lg font-bold text-[var(--sb-text)]">
                    Explainable ATS & Resume Review
                  </h3>
                  <p className="mt-1.5 max-w-lg text-sm leading-relaxed text-[var(--sb-text-muted)]">
                    Structured resume parsing that lets you review and confirm every extracted skill
                    before it enters your profile, paired with transparent rubric breakdowns.
                  </p>
                </div>
              </div>
              <div className="grid gap-3 rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface-subtle)]/70 p-4 sm:grid-cols-3">
                <div className="space-y-2 rounded-xl bg-[var(--sb-surface)] p-3">
                  <span className="text-[11px] font-semibold text-[#087DB4]">Document Parse</span>
                  <div className="h-1.5 w-full rounded-full bg-[#087DB4]/25" />
                  <div className="h-1.5 w-3/4 rounded-full bg-[var(--sb-border)]" />
                </div>
                <div className="space-y-2 rounded-xl bg-[var(--sb-surface)] p-3">
                  <span className="text-[11px] font-semibold text-[#00A9C5]">User Review</span>
                  <div className="flex gap-1.5">
                    <span className="h-3 w-10 rounded-md bg-[#00A9C5]/20" />
                    <span className="h-3 w-12 rounded-md bg-[#10B981]/20" />
                  </div>
                </div>
                <div className="space-y-2 rounded-xl bg-[var(--sb-surface)] p-3">
                  <span className="text-[11px] font-semibold text-[#10B981]">Rubric Breakdown</span>
                  <div className="h-1.5 w-full rounded-full bg-[#10B981]/30" />
                  <div className="h-1.5 w-1/2 rounded-full bg-[#B6D934]/60" />
                </div>
              </div>
            </Card>

            {/* Feature 2: Privacy-First Discovery (Interactive Control Composition) */}
            <Card className="sb-transition flex flex-col justify-between gap-5 hover:border-[var(--sb-green)] lg:col-span-5">
              <div>
                <StatusBadge tone="success">Available now</StatusBadge>
                <h3 className="mt-2.5 text-lg font-bold text-[var(--sb-text)]">
                  Privacy-First Talent Discovery
                </h3>
                <p className="mt-1.5 text-sm leading-relaxed text-[var(--sb-text-muted)]">
                  Your profile is private by default. Verified recruiters only view candidates who
                  explicitly opt in.
                </p>
              </div>
              <div className="flex items-center justify-between rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface-subtle)]/70 p-4">
                <div className="flex items-center gap-3">
                  <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#10B981]/15 text-[#10B981]">
                    <Lock className="h-4 w-4" />
                  </div>
                  <div>
                    <p className="text-xs font-bold text-[var(--sb-text)]">Recruiter Visibility</p>
                    <p className="text-[11px] text-[var(--sb-text-muted)]">Opt-in controlled by you</p>
                  </div>
                </div>
                <div className="flex h-6 w-11 items-center rounded-full bg-[var(--sb-border)] p-1">
                  <div className="h-4 w-4 rounded-full bg-[var(--sb-surface)] shadow-xs" />
                </div>
              </div>
            </Card>

            {/* Feature 3: Skill Gap & Roadmaps (Prerequisite Node Graph) */}
            <Card className="sb-transition flex flex-col justify-between gap-5 hover:border-[var(--sb-cyan)] lg:col-span-5">
              <div>
                <StatusBadge tone="neutral">Coming soon</StatusBadge>
                <h3 className="mt-2.5 text-lg font-bold text-[var(--sb-text)]">
                  Skill Gap & Learning Roadmaps
                </h3>
                <p className="mt-1.5 text-sm leading-relaxed text-[var(--sb-text-muted)]">
                  Identify missing skills for your target role and follow ordered milestones built
                  around real prerequisites.
                </p>
              </div>
              <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface-subtle)]/70 p-4">
                <svg viewBox="0 0 280 56" className="h-12 w-full" aria-hidden="true">
                  <line x1="28" y1="28" x2="108" y2="16" stroke="#087DB4" strokeWidth="2" />
                  <line x1="28" y1="28" x2="108" y2="42" stroke="#00A9C5" strokeWidth="2" />
                  <line x1="108" y1="16" x2="188" y2="28" stroke="#10B981" strokeWidth="2" />
                  <line x1="188" y1="28" x2="252" y2="28" stroke="#B6D934" strokeWidth="2.5" />
                  <circle cx="28" cy="28" r="7" fill="#087DB4" />
                  <circle cx="108" cy="16" r="6" fill="#00A9C5" />
                  <circle cx="108" cy="42" r="5" fill="#94A3B8" />
                  <circle cx="188" cy="28" r="6.5" fill="#10B981" />
                  <circle cx="252" cy="28" r="7" fill="#B6D934" />
                </svg>
              </div>
            </Card>

            {/* Feature 4: SkillBridge Assistant (Action Confirmation Composition) */}
            <Card className="sb-transition flex flex-col justify-between gap-5 hover:border-[var(--sb-blue)] lg:col-span-7">
              <div>
                <StatusBadge tone="neutral">Coming soon</StatusBadge>
                <h3 className="mt-2.5 text-lg font-bold text-[var(--sb-text)]">
                  Role-Aware SkillBridge Assistant
                </h3>
                <p className="mt-1.5 max-w-lg text-sm leading-relaxed text-[var(--sb-text-muted)]">
                  Conversational career support grounded in your authorized data, with explicit
                  confirmation before any profile or application action runs.
                </p>
              </div>
              <div className="flex flex-col gap-2.5 rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface-subtle)]/70 p-4 sm:flex-row sm:items-center sm:justify-between">
                <div className="flex items-center gap-2.5">
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[#087DB4]/15 text-[#087DB4]">
                    <Sparkles className="h-4 w-4" />
                  </div>
                  <div className="space-y-1">
                    <div className="h-2 w-40 rounded-full bg-[var(--sb-text)]/20" />
                    <div className="h-1.5 w-28 rounded-full bg-[var(--sb-border)]" />
                  </div>
                </div>
                <span className="inline-flex w-fit items-center rounded-lg border border-[var(--sb-border)] bg-[var(--sb-surface)] px-3 py-1.5 text-[11px] font-semibold text-[var(--sb-text)]">
                  Confirm before action
                </span>
              </div>
            </Card>
          </div>
        </div>
      </section>

      {/* How it works */}
      <section id="how-it-works" className="scroll-mt-20 py-12 sm:py-16 lg:py-20">
        <div className="sb-container">
          <div className="max-w-2xl">
            <h2 className="text-2xl font-bold text-[var(--sb-text)] sm:text-3xl">How it works</h2>
            <p className="mt-2 text-sm leading-relaxed text-[var(--sb-text-muted)] sm:text-base">
              A structured path from your current experience to verified industry readiness.
            </p>
          </div>

          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {STEPS.map((step) => (
              <Card key={step.num} className="sb-transition hover:border-[var(--sb-cyan)]">
                <span className="text-xs font-extrabold tracking-widest text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]">
                  STEP {step.num}
                </span>
                <h3 className="mt-2 text-base font-bold text-[var(--sb-text)]">{step.title}</h3>
                <p className="mt-1.5 text-sm leading-relaxed text-[var(--sb-text-muted)]">
                  {step.desc}
                </p>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* For recruiters */}
      <section
        id="for-recruiters"
        className="scroll-mt-20 border-t border-[var(--sb-border)] bg-[var(--sb-surface)]/45 py-12 sm:py-16 lg:py-20"
      >
        <div className="sb-container">
          <Card glass className="grid items-center gap-6 p-6 sm:p-10 lg:grid-cols-12">
            <div className="space-y-3 lg:col-span-8">
              <div className="inline-flex items-center gap-2 rounded-full bg-[var(--sb-blue)]/12 px-3 py-1 text-xs font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]">
                <Building2 className="h-3.5 w-3.5" />
                For Recruiters
              </div>
              <h2 className="text-2xl font-bold text-[var(--sb-text)] sm:text-3xl">
                Discover verified, consent-first talent
              </h2>
              <p className="max-w-2xl text-sm leading-relaxed text-[var(--sb-text-muted)] sm:text-base">
                Register your company for verification to unlock job posting and explainable
                skill-based candidate matching. Candidates are ranked strictly on job-relevant
                qualifications—never on personal attributes.
              </p>
            </div>

            <div className="flex flex-wrap gap-3 lg:col-span-4 lg:justify-end">
              <Link to="/auth?mode=register&role=recruiter" className="w-full sm:w-auto">
                <Button size="lg" className="w-full sm:w-auto">
                  Create Recruiter Account <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
            </div>
          </Card>
        </div>
      </section>
    </PublicLayout>
  );
}
