import { Link } from "react-router-dom";
import { motion } from "motion/react";
import { ArrowRight, Building2, CheckCircle2 } from "lucide-react";
import Button from "../components/Button";
import Card from "../components/Card";
import { StatusBadge } from "../components/Status";
import PublicLayout from "../layouts/PublicLayout";

const FEATURE_SECTIONS = [
  {
    id: "ats",
    title: "Explainable ATS & Resume Analysis",
    badge: "Available now",
    tone: "success",
    image: "/illustrations/feature-ats.webp",
    alt: "3D isometric illustration of a resume document being scanned by a luminous beam with magnifying lens and checkmark badges",
    description:
      "Upload your resume for structured extraction where you review and confirm every skill before it enters your profile. General and job-specific ATS checks use transparent, weighted rubrics rather than opaque scores.",
    bullets: [
      "Review and edit extracted skills before saving",
      "Clear section-by-section feedback and score breakdown",
    ],
  },
  {
    id: "skillgap",
    title: "Skill Gap Analysis",
    badge: "Available now",
    tone: "success",
    image: "/illustrations/feature-skillgap.webp",
    alt: "3D isometric illustration of interlocking hexagonal skill blocks with a glowing lime-cyan block snapping into place",
    description:
      "Compare your confirmed profile directly against target role requirements. SkillBridge separates declared skills from verified assessments so you always know what to strengthen next.",
    bullets: [
      "Clear distinction between matched, missing, and unassessed skills",
      "Role and industry insights grounded in real job listings",
    ],
  },
  {
    id: "roadmap",
    title: "Structured Career Roadmaps",
    badge: "Available now",
    tone: "success",
    image: "/illustrations/feature-roadmap.webp",
    alt: "3D isometric ascending stepped pathway with glowing milestone beacons and summit flag",
    description:
      "Follow ordered learning milestones built around real skill prerequisites. Track your progress across free and curated learning resources as you prepare for target roles.",
    bullets: [
      "Prerequisite-aware milestones tailored to your target role",
      "Adaptive skill assessments to validate your progress",
    ],
  },
  {
    id: "jobs",
    title: "Job Recommendations & Verified Recruiters",
    badge: "Privacy-first profiles available now",
    tone: "success",
    image: "/illustrations/feature-jobs.webp",
    alt: "3D isometric glass corporate building orbited by opportunity cards and a compass target pin",
    description:
      "Your profile stays private by default. When you opt in, verified recruiters can discover your confirmed skills through explainable, job-relevant matching—never personal attributes.",
    bullets: [
      "Private-by-default seeker profiles with explicit opt-in control",
      "Company verification required before recruiters can post or search",
    ],
  },
  {
    id: "ai",
    title: "Role-Aware SkillBridge AI Assistant",
    badge: "Coming soon",
    tone: "neutral",
    image: "/illustrations/feature-ai.webp",
    alt: "3D isometric luminous faceted AI orb hovering above floating chat bubbles and a verification shield",
    description:
      "Get contextual guidance grounded in your authorized profile and career goals. Any assistant action—such as saving a job or updating progress—requires your explicit confirmation first.",
    bullets: [
      "Grounded answers with deterministic fallback reliability",
      "Explicit confirmation before any profile or application update",
    ],
  },
];

const STEPS = [
  {
    num: "01",
    title: "Create your profile",
    desc: "Set your career stage, target roles, and work preferences with private-by-default visibility.",
  },
  {
    num: "02",
    title: "Confirm your skills",
    desc: "Add skills manually today, with automated resume extraction and ATS checks arriving soon.",
  },
  {
    num: "03",
    title: "Close skill gaps",
    desc: "Compare confirmed skills against industry roles and follow prerequisite-aware roadmaps.",
  },
  {
    num: "04",
    title: "Connect on your terms",
    desc: "Opt in to recruiter discovery only when ready, with transparent, job-relevant matching.",
  },
];

function IllustrationFrame({ src, alt, eager = false, className = "" }) {
  return (
    <div className={`relative mx-auto w-full ${className}`}>
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -inset-2 rounded-3xl bg-gradient-to-tr from-[#087DB4]/15 via-[#00A9C5]/10 to-[#10B981]/15 blur-xl"
      />
      <div className="relative overflow-hidden rounded-2xl border border-[var(--sb-border)] bg-[#F5F8FC] p-2 shadow-sm sm:rounded-3xl sm:p-3 dark:border-[#2A4060] dark:bg-[#EEF4FB]/95 dark:shadow-[0_12px_36px_-12px_rgba(8,125,180,0.3)]">
        <img
          src={src}
          alt={alt}
          loading={eager ? "eager" : "lazy"}
          decoding={eager ? "sync" : "async"}
          className="h-auto w-full rounded-xl object-contain sm:rounded-2xl"
        />
      </div>
    </div>
  );
}

export default function LandingPage() {
  return (
    <PublicLayout>
      {/* Hero */}
      <section className="relative overflow-hidden py-8 sm:py-12 lg:py-16">
        <div className="sb-container grid items-center gap-8 lg:grid-cols-12 lg:gap-10">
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

            <h1 className="mt-4 text-3xl font-extrabold tracking-tight text-[var(--sb-text)] sm:text-4xl lg:text-5xl xl:text-[3.25rem] xl:leading-[1.1]">
              Bridge your skills to{" "}
              <span className="bg-gradient-to-r from-[#087DB4] via-[#00A9C5] to-[#10B981] bg-clip-text text-transparent">
                real career opportunities
              </span>
            </h1>

            <p className="mt-4 max-w-xl text-sm leading-relaxed text-[var(--sb-text-muted)] sm:text-base lg:text-lg">
              SkillBridge connects students, job seekers, and verified recruiters through
              transparent skill matching, structured career roadmaps, and privacy-first discovery.
            </p>

            <div className="mt-6 flex flex-col gap-3 sm:mt-7 sm:flex-row sm:items-center">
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
            <div className="sb-animate-float">
              <IllustrationFrame
                src="/illustrations/hero-ecosystem.webp"
                alt="3D isometric illustration connecting a graduation cap, floating resume with checkmarks, and a glass corporate building with job-match cards"
                eager
                className="max-w-sm sm:max-w-md lg:max-w-lg"
              />
            </div>
          </motion.div>
        </div>
      </section>

      {/* Alternating Feature Sections */}
      <section
        id="features"
        className="scroll-mt-20 border-t border-[var(--sb-border)] bg-[var(--sb-surface)]/40 py-10 sm:py-14 lg:py-16"
      >
        <div className="sb-container">
          <div className="max-w-2xl">
            <h2 className="text-2xl font-bold text-[var(--sb-text)] sm:text-3xl">
              Designed for clarity and trust
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-[var(--sb-text-muted)] sm:text-base">
              Every insight is grounded in your confirmed profile—no fabricated scores or hidden data sharing.
            </p>
          </div>

          <div className="mt-8 space-y-10 sm:mt-10 sm:space-y-14">
            {FEATURE_SECTIONS.map((feat, idx) => {
              const imageFirst = idx % 2 === 0;
              return (
                <div
                  key={feat.id}
                  className="grid items-center gap-6 lg:grid-cols-12 lg:gap-12"
                >
                  <div
                    className={`lg:col-span-5 ${
                      imageFirst ? "lg:order-1" : "lg:order-2"
                    }`}
                  >
                    <IllustrationFrame
                      src={feat.image}
                      alt={feat.alt}
                      className="max-w-[260px] sm:max-w-[320px] lg:max-w-[360px]"
                    />
                  </div>

                  <div
                    className={`space-y-3 lg:col-span-7 ${
                      imageFirst ? "lg:order-2" : "lg:order-1"
                    }`}
                  >
                    <StatusBadge tone={feat.tone}>{feat.badge}</StatusBadge>
                    <h3 className="text-xl font-bold text-[var(--sb-text)] sm:text-2xl">
                      {feat.title}
                    </h3>
                    <p className="max-w-xl text-sm leading-relaxed text-[var(--sb-text-muted)] sm:text-base">
                      {feat.description}
                    </p>
                    <ul className="space-y-2 pt-1">
                      {feat.bullets.map((b) => (
                        <li
                          key={b}
                          className="flex items-start gap-2.5 text-sm text-[var(--sb-text)]"
                        >
                          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[var(--sb-green)]" />
                          <span>{b}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* How it works */}
      <section id="how-it-works" className="scroll-mt-20 py-10 sm:py-14 lg:py-16">
        <div className="sb-container">
          <div className="max-w-2xl">
            <h2 className="text-2xl font-bold text-[var(--sb-text)] sm:text-3xl">How it works</h2>
            <p className="mt-2 text-sm leading-relaxed text-[var(--sb-text-muted)] sm:text-base">
              A structured path from your current experience to verified industry readiness.
            </p>
          </div>

          <div className="mt-7 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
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
        className="scroll-mt-20 border-t border-[var(--sb-border)] bg-[var(--sb-surface)]/45 py-10 sm:py-14 lg:py-16"
      >
        <div className="sb-container">
          <Card glass className="grid items-center gap-6 p-6 sm:p-8 lg:grid-cols-12">
            <div className="space-y-2.5 lg:col-span-8">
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
