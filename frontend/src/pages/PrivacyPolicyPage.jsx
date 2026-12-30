import { Link } from "react-router-dom";
import PublicLayout from "../layouts/PublicLayout";
import Card from "../components/Card";

const SECTIONS = [
  {
    title: "1. Accounts & Role Permissions",
    body: "SkillBridge supports three separated account roles: Job Seeker, Recruiter, and Administrator. Job Seekers manage their own career profiles, resumes, assessments, and applications. Recruiters must complete company verification by an Administrator before posting jobs or viewing opted-in candidates. Administrator accounts cannot be created through public registration. Sessions use HttpOnly, SameSite=Lax cookies (Secure over HTTPS) paired with CSRF protection.",
  },
  {
    title: "2. Resume & Profile Data Handling",
    body: "Uploaded resumes (PDF and DOCX, up to 2 MB) are stored privately in MongoDB GridFS scoped to your account ID (up to 5 saved versions, with one active resume). Text extraction and skill matching run on our backend using spaCy and curated taxonomies. Extracted details, ATS evaluations, and career roadmaps are editable and confirmable by you; SkillBridge never fabricates skills, qualifications, or scores.",
  },
  {
    title: "3. Google Sign-In",
    body: "If you choose Continue with Google, SkillBridge uses OIDC with PKCE (S256) and verifies the Google ID token signature to read only your verified email address, display name, and Google account identifier (sub). Google Sign-In is available for Job Seekers and Recruiters only. To protect account security, Google Sign-In does not automatically merge with an existing email-and-password account solely by matching email.",
  },
  {
    title: "4. Gemini AI Integration & Voice Privacy",
    body: "SkillBridge uses an optional free-tier Google Gemini model (gemini-3.5-flash-lite) solely for non-sensitive intent routing and general career guidance, with an automatic local deterministic fallback. Private resumes, email addresses, phone numbers, and internal record IDs are redacted before any external AI request. Because Google's free-tier API terms may allow Google to use submitted prompts to improve its products, never paste confidential personal documents into AI chat prompts. Voice input and speech output run through your browser's Web Speech API; raw audio is not stored on SkillBridge servers.",
  },
  {
    title: "5. Email Notifications & Preferences",
    body: "Transactional emails (password recovery links, application status updates, recruiter verification notices, and optional job alerts) are delivered through Brevo within free-tier daily limits. Job alert emails are configurable (daily, weekly, or off) from your Notifications page, and every job alert email includes a one-click unsubscribe link that also cancels queued alert emails.",
  },
  {
    title: "6. Recruiter Discovery Consent",
    body: "Job Seeker profiles are private by default. Verified recruiters can only discover your profile if you explicitly opt in to recruiter discovery in your profile privacy settings. Candidate ranking evaluates job-relevant skills, experience, and assessment evidence—never protected or personal characteristics.",
  },
  {
    title: "7. Data Retention & Deletion",
    body: "You can delete individual resume versions, career roadmaps, and AI conversations directly inside your SkillBridge workspace. Password reset and OAuth state tokens are single-use and automatically expire. To request full account deletion or raise a privacy question, contact the SkillBridge pilot team via our Support section below.",
  },
  {
    title: "8. Free-Tier & Academic Pilot Limitations",
    body: "SkillBridge is an academic public pilot operating on zero-cost free-tier hosting (Vercel Hobby, Render Free, MongoDB Atlas M0, Jooble India API, Brevo, and Gemini Free Tier). Service availability, response times (including Render cold starts), and daily external API quotas are bounded by these free-tier limits.",
  },
  {
    title: "9. Support Contact",
    body: "For privacy inquiries, data deletion requests, or pilot support, please reach out through the SkillBridge project repository (github.com/srividya1004/skillbridge) or the verified pilot support contact listed on the Google Sign-In consent screen.",
  },
];

export default function PrivacyPolicyPage() {
  return (
    <PublicLayout>
      <div className="sb-container py-10 sm:py-14">
        <div className="mx-auto max-w-4xl space-y-6">
          <div className="space-y-2">
            <p className="text-xs font-semibold uppercase tracking-wider text-[var(--sb-blue)]">
              SkillBridge Legal &amp; Privacy
            </p>
            <h1 className="text-2xl font-bold tracking-tight text-[var(--sb-text)] sm:text-3xl">
              Privacy Policy
            </h1>
            <p className="text-sm text-[var(--sb-text-muted)]">
              Effective Date: 30 December 2026 · Applies to the SkillBridge web application and API.
            </p>
          </div>

          <Card className="space-y-6 p-6 sm:p-8">
            {SECTIONS.map((sec) => (
              <section key={sec.title} className="space-y-1.5 border-b border-[var(--sb-border)] pb-5 last:border-b-0 last:pb-0">
                <h2 className="text-base font-semibold text-[var(--sb-text)]">{sec.title}</h2>
                <p className="text-sm leading-relaxed text-[var(--sb-text-muted)]">{sec.body}</p>
              </section>
            ))}

            <div className="flex flex-wrap items-center justify-between gap-3 pt-2 text-xs text-[var(--sb-text-muted)]">
              <span>Also review our <Link to="/terms" className="font-medium text-[var(--sb-blue)] hover:underline">Terms of Service</Link>.</span>
              <Link to="/" className="font-medium text-[var(--sb-blue)] hover:underline">Back to Home</Link>
            </div>
          </Card>
        </div>
      </div>
    </PublicLayout>
  );
}
