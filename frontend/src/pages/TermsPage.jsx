import { Link } from "react-router-dom";
import PublicLayout from "../layouts/PublicLayout";
import Card from "../components/Card";

const TERMS_SECTIONS = [
  {
    title: "1. Acceptance & Pilot Scope",
    body: "By creating an account or using SkillBridge, you agree to these Terms of Service. SkillBridge is an academic career-readiness and job-matching pilot provided on an 'as is' basis without commercial uptime SLAs or employment guarantees.",
  },
  {
    title: "2. Accounts, Roles & Acceptable Use",
    body: "You are responsible for maintaining accurate account information and safeguarding your login credentials. Job Seekers may upload their own resumes and apply to internal or external roles. Recruiters must represent legitimate organizations, complete administrator verification, and use candidate discovery only for lawful hiring evaluation—never for scraping, spam, or discrimination.",
  },
  {
    title: "3. Resume Content & Honest Scoring",
    body: "You retain ownership of resumes and profile details you upload. SkillBridge's ATS checks, skill gap reports, and recommendations are algorithmic decision-support tools based on text extraction and documented rubrics; text extraction cannot inspect visual PDF layout, and external job snippets may be incomplete.",
  },
  {
    title: "4. External Links, Jobs & Learning Resources",
    body: "SkillBridge surfaces external job postings (via Jooble India) and third-party learning resources (such as official documentation, Coursera, edX, NPTEL, SWAYAM, and YouTube). Clicking external apply or learning links takes you to third-party websites governed by their own terms and privacy policies.",
  },
  {
    title: "5. AI Assistant & Automated Actions",
    body: "The SkillBridge AI Assistant answers questions using your authorized platform records and our local SkillBridge Intelligence Engine (external Gemini routing is temporarily disabled by default). Any state-changing action requested through the assistant requires your explicit confirmation before execution.",
  },
  {
    title: "6. Email Communications",
    body: "By enabling job alerts or using password recovery, you consent to receive transactional or alert emails via Brevo. You may disable optional alert emails at any time from Notifications or via the unsubscribe link in any alert email.",
  },
  {
    title: "7. Free-Tier Quotas & Account Suspension",
    body: "To keep the pilot free for all users, daily quotas apply to external job searches, AI requests, and email delivery. Administrators may suspend accounts that abuse rate limits, attempt unauthorized access, or submit fraudulent recruiter registrations.",
  },
  {
    title: "8. Support & Contact",
    body: "Questions about these Terms of Service or pilot operations can be directed to the SkillBridge project repository (github.com/srividya1004/skillbridge) or the verified support contact displayed on the Google Sign-In consent screen.",
  },
];

export default function TermsPage() {
  return (
    <PublicLayout>
      <div className="sb-container py-10 sm:py-14">
        <div className="mx-auto max-w-4xl space-y-6">
          <div className="space-y-2">
            <p className="text-xs font-semibold uppercase tracking-wider text-[var(--sb-blue)]">
              SkillBridge Legal &amp; Pilot Terms
            </p>
            <h1 className="text-2xl font-bold tracking-tight text-[var(--sb-text)] sm:text-3xl">
              Terms of Service
            </h1>
            <p className="text-sm text-[var(--sb-text-muted)]">
              Effective Date: 30 December 2026 · Governs use of the SkillBridge academic pilot platform.
            </p>
          </div>

          <Card className="space-y-6 p-6 sm:p-8">
            {TERMS_SECTIONS.map((sec) => (
              <section key={sec.title} className="space-y-1.5 border-b border-[var(--sb-border)] pb-5 last:border-b-0 last:pb-0">
                <h2 className="text-base font-semibold text-[var(--sb-text)]">{sec.title}</h2>
                <p className="text-sm leading-relaxed text-[var(--sb-text-muted)]">{sec.body}</p>
              </section>
            ))}

            <div className="flex flex-wrap items-center justify-between gap-3 pt-2 text-xs text-[var(--sb-text-muted)]">
              <span>Read our <Link to="/privacy" className="font-medium text-[var(--sb-blue)] hover:underline">Privacy Policy</Link>.</span>
              <Link to="/" className="font-medium text-[var(--sb-blue)] hover:underline">Back to Home</Link>
            </div>
          </Card>
        </div>
      </div>
    </PublicLayout>
  );
}
