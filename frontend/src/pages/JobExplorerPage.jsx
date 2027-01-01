import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import {
  AlertCircle,
  Bookmark,
  BookmarkCheck,
  Briefcase,
  Calendar,
  Compass,
  ExternalLink,
  FileSearch,
  IndianRupee,
  MapPin,
  Search,
} from "lucide-react";
import BackButton from "../components/BackButton";
import Button from "../components/Button";
import Card from "../components/Card";
import { inputClassName } from "../components/FormField";
import Modal from "../components/Modal";
import SearchableCombobox from "../components/SearchableCombobox";
import { EmptyState, Skeleton, StatusBadge } from "../components/Status";
import AppShell from "../layouts/AppShell";
import { apiRequest } from "../services/apiClient";

const REASON_LABELS = {
  HIGH_SKILL_MATCH: "Strong skill match",
  WORK_MODE_MATCH: "Matches work preference",
  LOCATION_MATCH: "Matches preferred location",
  TARGET_ROLE_MATCH: "Matches target role",
  TEXT_RELEVANCE: "Relevant role keywords",
  PARTIAL_SNIPPET: "Preliminary match (partial summary)",
};

const ROLE_SUGGESTIONS = [
  "Software Engineer",
  "Python Developer",
  "Backend Developer",
  "Frontend Developer",
  "Data Analyst",
  "Digital Marketing",
  "SEO Specialist",
  "Financial Analyst",
  "Accounting & GST",
  "Human Resources",
  "Talent Acquisition",
  "Clinical Research",
  "Mechanical Engineer",
];

const LOCATION_SUGGESTIONS = [
  "India",
  "Bengaluru",
  "Mumbai",
  "Delhi",
  "Hyderabad",
  "Pune",
  "Chennai",
  "Mysuru",
  "Remote",
];

const INDUSTRY_OPTIONS = [
  "",
  "Software & IT",
  "Marketing & Business",
  "Finance & Accounting",
  "Human Resources",
  "Healthcare & Life Sciences",
  "Core Engineering",
  "General",
];

function formatJobType(val) {
  if (!val) return "Not specified";
  return val.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

function formatWorkMode(val) {
  if (!val) return "Not specified";
  return val.charAt(0).toUpperCase() + val.slice(1);
}

function formatDateLabel(job) {
  if (job.posted_at) {
    return `Posted ${new Date(job.posted_at).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" })}`;
  }
  if (job.updated_at) {
    return `Updated ${new Date(job.updated_at).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" })}`;
  }
  return "Date not specified";
}

export default function JobExplorerPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const deepJobId = searchParams.get("job_id") || "";
  const [tab, setTab] = useState("recommended");
  const [resumes, setResumes] = useState([]);
  const [selectedResumeId, setSelectedResumeId] = useState("");

  const [q, setQ] = useState("");
  const [locationFilter, setLocationFilter] = useState("");
  const [workMode, setWorkMode] = useState("");
  const [jobType, setJobType] = useState("");
  const [industry, setIndustry] = useState("");

  const [jobs, setJobs] = useState([]);
  const [alternatives, setAlternatives] = useState([]);
  const [providerStatus, setProviderStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedJob, setSelectedJob] = useState(null);
  const [error, setError] = useState("");

  const requestSeqRef = useRef(0);

  useEffect(() => {
    apiRequest("/resumes")
      .then((d) => {
        const items = d.items || [];
        setResumes(items);
        const active = items.find((r) => r.is_active) || items[0];
        if (active) setSelectedResumeId(active.id);
      })
      .catch(() => {});
  }, []);

  const fetchJobs = useCallback(
    async (syncLive = false) => {
      const seq = ++requestSeqRef.current;
      setLoading(true);
      setError("");
      try {
        const params = new URLSearchParams();
        if (q.trim()) params.set("q", q.trim());
        if (locationFilter.trim()) params.set("location", locationFilter.trim());
        if (workMode) params.set("work_mode", workMode);
        if (jobType) params.set("job_type", jobType);
        if (industry) params.set("industry", industry);

        let data;
        if (tab === "recommended") {
          if (selectedResumeId) params.set("resume_id", selectedResumeId);
          data = await apiRequest(`/jobs/recommendations?${params.toString()}`);
        } else if (tab === "saved") {
          data = await apiRequest("/jobs/saved");
        } else {
          if (syncLive) params.set("sync", "1");
          data = await apiRequest(`/jobs?${params.toString()}`);
        }

        // Discard stale responses if a newer search was triggered
        if (seq !== requestSeqRef.current) return;

        setJobs(data.items || []);
        setAlternatives(data.alternatives || []);
        if (data.provider_status) setProviderStatus(data.provider_status);
      } catch (err) {
        if (seq !== requestSeqRef.current) return;
        setError(err.message || "Could not load jobs right now. Please try again.");
      } finally {
        if (seq === requestSeqRef.current) setLoading(false);
      }
    },
    [tab, q, locationFilter, workMode, jobType, industry, selectedResumeId]
  );

  useEffect(() => {
    fetchJobs(false);
  }, [tab, selectedResumeId]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!deepJobId) return;
    const match = jobs.find((j) => j.id === deepJobId);
    if (match) {
      setSelectedJob(match);
      return;
    }
    apiRequest(`/jobs/${encodeURIComponent(deepJobId)}`)
      .then((d) => {
        if (d?.job) setSelectedJob(d.job);
      })
      .catch(() => {});
  }, [deepJobId, jobs]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    fetchJobs(tab === "browse");
  };

  const clearFilters = () => {
    setQ("");
    setLocationFilter("");
    setWorkMode("");
    setJobType("");
    setIndustry("");
  };

  const toggleSave = async (job) => {
    try {
      await apiRequest(`/jobs/${job.id}/save`, {
        method: job.is_saved ? "DELETE" : "POST",
      });
      const updateList = (list) =>
        list.map((j) => (j.id === job.id ? { ...j, is_saved: !j.is_saved } : j));
      setJobs(updateList);
      setAlternatives(updateList);
      if (selectedJob?.id === job.id) {
        setSelectedJob({ ...selectedJob, is_saved: !selectedJob.is_saved });
      }
    } catch (err) {
      setError(err.message || "Could not update saved job.");
    }
  };

  const openInAts = (job) => {
    const jdText = `${job.title} at ${job.company_name}\nRequired Skills: ${(job.required_skills || []).join(", ")}\n\n${job.description || ""}`;
    navigate("/seeker/ats", {
      state: {
        mode: "job_specific",
        targetRole: job.title,
        jobDescription: jdText,
      },
    });
  };

  const renderJobCard = (job, isAlternative = false) => (
    <Card
      key={job.id}
      className="sb-transition min-w-0 flex flex-col justify-between gap-4 hover:border-[var(--sb-blue)]"
    >
      <div className="space-y-2.5">
        <div className="flex items-start justify-between gap-2">
          <div className="min-w-0">
            <h2 className="truncate text-base font-bold text-[var(--sb-text)]">{job.title}</h2>
            <p className="truncate text-xs text-[var(--sb-text-muted)]">
              {job.company_name} • {job.location || "Location not specified"} •{" "}
              {formatWorkMode(job.work_mode)}
            </p>
          </div>
          <button
            type="button"
            onClick={() => toggleSave(job)}
            aria-label={job.is_saved ? "Unsave job" : "Save job"}
            className="rounded-lg p-1.5 text-[var(--sb-text-muted)] hover:bg-[var(--sb-surface-subtle)] hover:text-[var(--sb-blue)]"
          >
            {job.is_saved ? (
              <BookmarkCheck className="h-5 w-5 text-[var(--sb-blue)]" />
            ) : (
              <Bookmark className="h-5 w-5" />
            )}
          </button>
        </div>

        {/* Metadata row */}
        <div className="flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-[var(--sb-text-muted)]">
          <span>Type: {formatJobType(job.job_type)}</span>
          <span>Salary: {job.salary_text || "Not specified"}</span>
          <span>{formatDateLabel(job)}</span>
        </div>

        {/* Mismatch badges for separate Alternatives section */}
        {isAlternative && job.mismatch_reasons?.length > 0 && (
          <div className="flex flex-wrap gap-1.5">
            {job.mismatch_reasons.map((mr) => (
              <StatusBadge key={mr} tone="warning">
                {mr}
              </StatusBadge>
            ))}
          </div>
        )}

        {/* Match score bar ONLY in Recommended tab */}
        {tab === "recommended" && typeof job.match_score === "number" && (
          <div className="space-y-1">
            <div className="flex justify-between text-xs font-semibold">
              <span className="text-[var(--sb-text-muted)]">
                {job.is_partial_snippet ? "Preliminary Match" : "Relevance Match"}
              </span>
              <span className="text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]">
                {job.match_score}%
              </span>
            </div>
            <div className="h-2 overflow-hidden rounded-full bg-[var(--sb-surface-subtle)]">
              <div
                className="h-full rounded-full bg-gradient-to-r from-[#087DB4] to-[#10B981]"
                style={{ width: `${Math.min(100, Math.round(job.match_score))}%` }}
              />
            </div>
          </div>
        )}

        <div className="flex flex-wrap gap-1.5">
          <StatusBadge tone={job.source === "internal" ? "success" : "info"}>
            {job.source === "internal" ? "SkillBridge Verified" : "External Listing"}
          </StatusBadge>
          {job.is_partial_snippet && <StatusBadge tone="neutral">Partial summary</StatusBadge>}
          {(job.matched_skills || []).slice(0, 3).map((s) => (
            <StatusBadge key={s} tone="success">
              {s}
            </StatusBadge>
          ))}
          {(job.missing_skills || []).slice(0, 2).map((s) => (
            <StatusBadge key={s} tone="warning">
              Missing: {s}
            </StatusBadge>
          ))}
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[var(--sb-border)] pt-3">
        <Button size="sm" variant="secondary" onClick={() => setSelectedJob(job)}>
          View Details
        </Button>
        <Button size="sm" variant="ghost" onClick={() => openInAts(job)}>
          <FileSearch className="h-3.5 w-3.5" /> Check ATS Fit
        </Button>
      </div>
    </Card>
  );

  return (
    <AppShell>
      <div className="space-y-6">
        <BackButton fallbackTo="/seeker" label="Back to Dashboard" />
        {/* Header with 3D illustration */}
        <Card glass className="flex flex-col items-start justify-between gap-4 sm:flex-row sm:items-center">
          <div className="space-y-1">
            <h1 className="text-2xl font-bold text-[var(--sb-text)]">Job Explorer</h1>
            <p className="max-w-2xl text-sm text-[var(--sb-text-muted)]">
              Explore opportunities across all industries, or switch to Recommended for You to see personalized matches based on your confirmed skills and selected resume.
            </p>
          </div>
          <img
            src="/illustrations/feature-jobs.webp"
            alt="Job recommendations illustration"
            className="hidden h-20 w-20 shrink-0 rounded-2xl border border-[var(--sb-border)] bg-[#F5F8FC] object-contain p-1 sm:block"
          />
        </Card>

        {/* Honest Provider / Cache Status */}
        {providerStatus && !providerStatus.configured && (
          <div className="flex items-start gap-2.5 rounded-xl border border-[var(--sb-border)] bg-[var(--sb-surface-subtle)]/70 p-3 text-xs text-[var(--sb-text-muted)]">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-[var(--sb-blue)]" />
            <span>External job search is not enabled in this environment. Showing SkillBridge and saved listings.</span>
          </div>
        )}
        {providerStatus?.last_sync?.status === "cached" && tab === "browse" && (
          <div className="flex items-center justify-between gap-2 rounded-xl border border-[var(--sb-border)] bg-[var(--sb-surface-subtle)]/60 px-3.5 py-2 text-xs text-[var(--sb-text-muted)]">
            <span>Showing recently cached listings for this search to preserve daily search capacity.</span>
          </div>
        )}
        {providerStatus?.last_sync?.status === "rate_limited" && (
          <div className="sb-alert-warning flex items-start gap-2.5 rounded-xl p-3 text-xs font-medium">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-500" />
            <span>{providerStatus.last_sync.message}</span>
          </div>
        )}

        {/* Tabs */}
        <div className="flex flex-wrap gap-2 border-b border-[var(--sb-border)] pb-3">
          {[
            { id: "recommended", label: "Recommended for You" },
            { id: "browse", label: "Browse All Jobs" },
            { id: "saved", label: "Saved Jobs" },
          ].map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => setTab(t.id)}
              className={`sb-transition rounded-xl px-4 py-2 text-sm font-semibold ${
                tab === t.id
                  ? "bg-[var(--sb-blue-accessible)] text-white"
                  : "text-[var(--sb-text-muted)] hover:bg-[var(--sb-surface-subtle)]"
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>

        {/* Search & Filters Form */}
        {tab !== "saved" && (
          <Card>
            <form onSubmit={handleSearchSubmit} className="space-y-3">
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                <SearchableCombobox
                  value={q}
                  onChange={setQ}
                  options={ROLE_SUGGESTIONS}
                  placeholder="Role, skill, or company..."
                  ariaLabel="Search role, skill, or company"
                  leadingIcon={Search}
                />

                <SearchableCombobox
                  value={locationFilter}
                  onChange={setLocationFilter}
                  options={LOCATION_SUGGESTIONS}
                  placeholder="Location (e.g., Bengaluru, India)"
                  ariaLabel="Filter by location"
                  leadingIcon={MapPin}
                />

                <select
                  value={industry}
                  onChange={(e) => setIndustry(e.target.value)}
                  aria-label="Filter by industry"
                  className={inputClassName}
                >
                  <option value="">All Industries</option>
                  {INDUSTRY_OPTIONS.filter(Boolean).map((ind) => (
                    <option key={ind} value={ind}>
                      {ind}
                    </option>
                  ))}
                </select>
              </div>

              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                <select
                  value={workMode}
                  onChange={(e) => setWorkMode(e.target.value)}
                  aria-label="Filter by work mode"
                  className={inputClassName}
                >
                  <option value="">All Work Modes</option>
                  <option value="remote">Remote</option>
                  <option value="hybrid">Hybrid</option>
                  <option value="onsite">Onsite</option>
                </select>

                <select
                  value={jobType}
                  onChange={(e) => setJobType(e.target.value)}
                  aria-label="Filter by job type"
                  className={inputClassName}
                >
                  <option value="">All Job Types</option>
                  <option value="full_time">Full Time</option>
                  <option value="part_time">Part Time</option>
                  <option value="internship">Internship</option>
                  <option value="contract">Contract</option>
                </select>

                {tab === "recommended" ? (
                  <select
                    value={selectedResumeId}
                    onChange={(e) => setSelectedResumeId(e.target.value)}
                    aria-label="Select resume for recommendations"
                    className={inputClassName}
                  >
                    <option value="">Profile Skills Only</option>
                    {resumes.map((r) => (
                      <option key={r.id} value={r.id}>
                        {r.original_name} (v{r.version})
                      </option>
                    ))}
                  </select>
                ) : (
                  <div className="hidden lg:block" />
                )}

                <Button type="submit" className="w-full" disabled={loading}>
                  <Search className="h-4 w-4" />
                  {loading ? "Searching..." : "Search Jobs"}
                </Button>
              </div>
            </form>
          </Card>
        )}

        {error && (
          <div role="alert" className="sb-alert-error rounded-xl p-3.5 text-sm font-medium">
            {error}
          </div>
        )}

        {loading ? (
          <div className="grid gap-4 sm:grid-cols-2">
            <Card><Skeleton className="h-28 w-full" /></Card>
            <Card><Skeleton className="h-28 w-full" /></Card>
          </div>
        ) : (
          <div className="space-y-8">
            {/* Exact Matches */}
            {jobs.length === 0 ? (
              <EmptyState
                icon={Compass}
                title="No exact job matches found"
                description="No jobs matched all of your selected filters. Try broadening your location, work mode, or job type filters."
                action={
                  (q || locationFilter || workMode || jobType || industry) && (
                    <Button variant="secondary" size="sm" onClick={clearFilters}>
                      Broaden / Clear Filters
                    </Button>
                  )
                }
              />
            ) : (
              <div className="grid gap-4 md:grid-cols-2">{jobs.map((j) => renderJobCard(j, false))}</div>
            )}

            {/* Separate Relevant Alternatives Section */}
            {alternatives.length > 0 && tab !== "saved" && (
              <div className="space-y-4 border-t border-[var(--sb-border)] pt-6">
                <div>
                  <h2 className="text-lg font-bold text-[var(--sb-text)]">
                    Relevant Alternatives (Close Matches)
                  </h2>
                  <p className="text-xs text-[var(--sb-text-muted)]">
                    These listings match your role but differ on one or more selected filters, clearly labeled below.
                  </p>
                </div>
                <div className="grid gap-4 md:grid-cols-2">
                  {alternatives.map((alt) => renderJobCard(alt, true))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Job Detail Modal */}
        <Modal
          open={Boolean(selectedJob)}
          onClose={() => setSelectedJob(null)}
          title={selectedJob?.title || "Job Details"}
        >
          {selectedJob && (
            <div className="space-y-4 text-sm">
              <div className="grid gap-2 text-xs text-[var(--sb-text-muted)] sm:grid-cols-2">
                <span className="inline-flex items-center gap-1.5">
                  <Briefcase className="h-3.5 w-3.5" /> {selectedJob.company_name}
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <MapPin className="h-3.5 w-3.5" /> {selectedJob.location || "Not specified"} ({formatWorkMode(selectedJob.work_mode)})
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <IndianRupee className="h-3.5 w-3.5" /> Salary: {selectedJob.salary_text || "Not specified"}
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <Calendar className="h-3.5 w-3.5" /> {formatJobType(selectedJob.job_type)} • {formatDateLabel(selectedJob)}
                </span>
              </div>

              {selectedJob.is_partial_snippet && (
                <div className="sb-alert-warning rounded-xl p-3 text-xs font-medium">
                  Preliminary match based on a partial job summary. Open the external link to read full job requirements before applying.
                </div>
              )}

              <p className="max-h-48 overflow-y-auto whitespace-pre-line text-xs leading-relaxed text-[var(--sb-text-muted)]">
                {selectedJob.description || "No description provided."}
              </p>

              {selectedJob.reason_codes?.length > 0 && (
                <div className="flex flex-wrap gap-1.5">
                  {selectedJob.reason_codes.map((rc) => (
                    <StatusBadge key={rc} tone="info">
                      {REASON_LABELS[rc] || rc}
                    </StatusBadge>
                  ))}
                </div>
              )}

              {selectedJob.unknown_criteria?.length > 0 && (
                <p className="text-xs text-[var(--sb-text-muted)]">
                  Not yet recorded on your profile:{" "}
                  <strong>{selectedJob.unknown_criteria.join(", ")}</strong>
                </p>
              )}

              <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[var(--sb-border)] pt-3">
                <div className="flex flex-wrap items-center gap-2">
                  <Button size="sm" variant="secondary" onClick={() => openInAts(selectedJob)}>
                    <FileSearch className="h-4 w-4" /> Check ATS Fit
                  </Button>
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() => navigate(`/seeker/gaps?job_id=${encodeURIComponent(selectedJob.id)}`)}
                  >
                    Check Skill Gap
                  </Button>
                </div>

                {selectedJob.source !== "internal" && selectedJob.source_url ? (
                  <a href={selectedJob.source_url} target="_blank" rel="noopener noreferrer">
                    <Button size="sm">
                      Apply on External Site <ExternalLink className="h-3.5 w-3.5" />
                    </Button>
                  </a>
                ) : (
                  <Button
                    size="sm"
                    onClick={async () => {
                      try {
                        await apiRequest("/applications", {
                          method: "POST",
                          body: { job_id: selectedJob.id, resume_id: selectedResumeId || "" },
                        });
                        setSelectedJob((prev) => ({ ...prev, _applied: true }));
                      } catch (err) {
                        setError(err.message || "Could not submit application.");
                      }
                    }}
                    disabled={Boolean(selectedJob._applied)}
                  >
                    {selectedJob._applied ? "Application Submitted" : "Apply Now"}
                  </Button>
                )}
              </div>
            </div>
          )}
        </Modal>
      </div>
    </AppShell>
  );
}
