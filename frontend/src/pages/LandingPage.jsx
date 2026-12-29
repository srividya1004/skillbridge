import { Link } from "react-router-dom";
import { motion } from "motion/react";
import { ArrowRight, CheckCircle2, Compass, FileSearch, ShieldCheck, Sparkles } from "lucide-react";
import Button from "../components/Button";
import Card from "../components/Card";
import PublicLayout from "../layouts/PublicLayout";

const FEATURES = [
  {
    icon: FileSearch,
    title: "Transparent ATS & Resume Review",
    desc: "Structured extraction with user confirmation and explainable, weighted ATS rubrics—no black-box scores.",
  },
  {
    icon: Compass,
    title: "Skill Gap & Learning Roadmaps",
    desc: "Compare confirmed skills against target roles, surface prerequisites, and track verified vs. self-reported progress.",
  },
  {
    icon: ShieldCheck,
    title: "Privacy-First Talent Discovery",
    desc: "Job seeker profiles are private by default. Recruiters only see opted-in candidates with job-relevant matching.",
  },
  {
    icon: Sparkles,
    title: "SkillBridge Intelligence Engine",
    desc: "Role-aware assistant with explicit action confirmation and honest fallback—no hidden database mutations.",
  },
];

export default function LandingPage() {
  return (
    <PublicLayout>
      {/* Hero */}
      <section className="relative overflow-hidden py-16 sm:py-24">
        <div className="mx-auto grid max-w-6xl items-center gap-12 px-4 sm:px-6 lg:grid-cols-12">
          <motion.div
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.35 }}
            className="lg:col-span-7"
          >
            <span className="inline-flex items-center gap-2 rounded-full border border-[var(--sb-border)] bg-[var(--sb-surface)] px-3 py-1 text-xs font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]">
              Academic Public Pilot • Stage 1 Foundation
            </span>
            <h1 className="mt-5 text-4xl font-extrabold tracking-tight text-[var(--sb-text)] sm:text-5xl">
              Bridge your skills to{" "}
              <span className="bg-gradient-to-r from-[#087DB4] via-[#00A9C5] to-[#10B981] bg-clip-text text-transparent">
                industry expectations
              </span>
            </h1>
            <p className="mt-5 max-w-2xl text-base leading-relaxed text-[var(--sb-text-muted)] sm:text-lg">
              SkillBridge connects students, freshers, experienced professionals, and verified recruiters
              through explainable skill matching, structured career roadmaps, and privacy-first discovery.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to="/auth?mode=register&role=job_seeker">
                <Button size="lg">
                  Start as Job Seeker <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link to="/auth?mode=register&role=recruiter">
                <Button variant="secondary" size="lg">
                  Recruiter Sign Up
                </Button>
              </Link>
            </div>
          </motion.div>

          {/* Subtle Bridge Motion Card */}
          <motion.div
            initial={{ opacity: 0, scale: 0.97 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.4, delay: 0.08 }}
            className="lg:col-span-5"
          >
            <Card glass className="relative overflow-hidden">
              <div className="mb-4 flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-[var(--sb-text-muted)]">
                  How SkillBridge works
                </span>
                <span className="h-2.5 w-2.5 rounded-full bg-[var(--sb-green)]" />
              </div>
              <ol className="space-y-4 text-sm">
                {[
                  "Create your career-stage profile (private by default)",
                  "Confirm extracted or manual skills & target roles",
                  "Unlock ATS checks, skill gaps & roadmaps (Stage 2+)",
                  "Opt in to verified recruiter discovery when ready",
                ].map((step, idx) => (
                  <li key={step} className="flex items-start gap-3">
                    <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-[var(--sb-blue)]/15 text-xs font-bold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]">
                      {idx + 1}
                    </span>
                    <span className="pt-0.5 text-[var(--sb-text)]">{step}</span>
                  </li>
                ))}
              </ol>
              <div className="mt-6 flex items-center gap-2 rounded-xl bg-[var(--sb-surface-subtle)] px-3.5 py-2.5 text-xs text-[var(--sb-text-muted)]">
                <CheckCircle2 className="h-4 w-4 shrink-0 text-[var(--sb-green)]" />
                <span>No fabricated metrics, no hidden data sharing.</span>
              </div>
            </Card>
          </motion.div>
        </div>
      </section>

      {/* Features */}
      <section className="border-t border-[var(--sb-border)] bg-[var(--sb-surface)]/40 py-16">
        <div className="mx-auto max-w-6xl px-4 sm:px-6">
          <h2 className="text-2xl font-bold text-[var(--sb-text)] sm:text-3xl">
            Built for clarity and trust
          </h2>
          <p className="mt-2 max-w-2xl text-sm text-[var(--sb-text-muted)]">
            Every score and recommendation is grounded in your confirmed profile and transparent rules.
          </p>
          <div className="mt-8 grid gap-5 sm:grid-cols-2">
            {FEATURES.map((f) => {
              const Icon = f.icon;
              return (
                <Card key={f.title} className="sb-transition hover:-translate-y-0.5 hover:border-[var(--sb-blue)]">
                  <div className="mb-3 inline-flex rounded-xl bg-[var(--sb-blue)]/12 p-2.5 text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="text-base font-bold text-[var(--sb-text)]">{f.title}</h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-[var(--sb-text-muted)]">{f.desc}</p>
                </Card>
              );
            })}
          </div>
        </div>
      </section>
    </PublicLayout>
  );
}
