import { useEffect, useState } from "react";
import { Briefcase, Calendar, Plus, Users, X } from "lucide-react";
import AppShell from "../layouts/AppShell";
import BackButton from "../components/BackButton";
import Button from "../components/Button";
import FormField, { inputClassName } from "../components/FormField";
import { StatusBadge } from "../components/Status";
import { apiRequest } from "../services/apiClient";

const STAGES = [
  { id: "applied", label: "Applied" },
  { id: "under_review", label: "Under Review" },
  { id: "shortlisted", label: "Shortlisted" },
  { id: "interview", label: "Interview" },
  { id: "selected", label: "Selected" },
  { id: "rejected", label: "Rejected" },
];

export default function RecruiterJobsPage() {
  const [jobs, setJobs] = useState([]);
  const [selectedJob, setSelectedJob] = useState(null);
  const [applications, setApplications] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [interviewNote, setInterviewNote] = useState({});

  const [form, setForm] = useState({
    title: "",
    industry: "Software & IT",
    location: "",
    work_mode: "remote",
    job_type: "full_time",
    salary_text: "",
    education_requirement: "",
    required_skills: "",
    description: "",
  });

  const loadJobs = async () => {
    setLoading(true);
    try {
      const d = await apiRequest("/recruiter/jobs");
      const list = d.items || [];
      setJobs(list);
      if (list.length > 0 && !selectedJob) {
        setSelectedJob(list[0]);
      }
    } catch (err) {
      setError(err.message || "Only approved recruiters can manage jobs.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadJobs();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!selectedJob) return;
    apiRequest(`/recruiter/jobs/${selectedJob.id}/applications`)
      .then((d) => setApplications(d.items || []))
      .catch(() => setApplications([]));
  }, [selectedJob?.id]); // eslint-disable-line react-hooks/exhaustive-deps

  const handleCreateJob = async (e) => {
    e.preventDefault();
    setError("");
    try {
      const payload = {
        ...form,
        required_skills: form.required_skills.split(",").map((s) => s.trim()).filter(Boolean),
      };
      const created = await apiRequest("/recruiter/jobs", { method: "POST", body: payload });
      setJobs((prev) => [created, ...prev]);
      setSelectedJob(created);
      setShowForm(false);
      setForm({
        title: "",
        industry: "Software & IT",
        location: "",
        work_mode: "remote",
        job_type: "full_time",
        salary_text: "",
        education_requirement: "",
        required_skills: "",
        description: "",
      });
    } catch (err) {
      setError(err.message || "Could not create job.");
    }
  };

  const toggleJobStatus = async (job, nextStatus) => {
    try {
      const upd = await apiRequest(`/recruiter/jobs/${job.id}`, {
        method: "PATCH",
        body: { status: nextStatus },
      });
      setJobs((prev) => prev.map((j) => (j.id === job.id ? { ...j, status: upd.status } : j)));
      if (selectedJob?.id === job.id) setSelectedJob((prev) => ({ ...prev, status: upd.status }));
    } catch (err) {
      setError(err.message || "Could not update job status.");
    }
  };

  const updateAppStatus = async (appId, newStatus) => {
    try {
      const res = await apiRequest(`/applications/${appId}/status`, {
        method: "PATCH",
        body: {
          status: newStatus,
          interview_details: newStatus === "interview" ? interviewNote[appId] || "" : "",
        },
      });
      setApplications((prev) =>
        prev.map((a) =>
          a.id === appId
            ? { ...a, status: res.status, interview_details: res.interview_details, status_history: res.status_history }
            : a
        )
      );
    } catch (err) {
      setError(err.message || "Could not update application status.");
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <BackButton fallbackTo="/recruiter" label="Back to Dashboard" />
          <div className="sb-glass rounded-2xl border border-[var(--sb-border)] p-5 sm:p-6 flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="inline-flex items-center gap-2 text-xs font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] mb-1">
                <Briefcase className="w-4 h-4" /> Manage Jobs &amp; Pipeline
              </div>
              <h1 className="text-2xl sm:text-3xl font-bold text-[var(--sb-text)]">Internal Jobs &amp; Applications</h1>
              <p className="text-sm text-[var(--sb-text-muted)] mt-1">
                Published jobs appear immediately in Job Explorer. Manage applicants stage-by-stage with full audit tracking.
              </p>
            </div>
            <Button size="sm" onClick={() => setShowForm((s) => !s)}>
              {showForm ? <X className="w-4 h-4 mr-1.5" /> : <Plus className="w-4 h-4 mr-1.5" />}
              {showForm ? "Cancel" : "Post New Job"}
            </Button>
          </div>
        </div>

        {error && <p className="text-sm text-red-600 dark:text-red-400">{error}</p>}

        {showForm && (
          <form onSubmit={handleCreateJob} className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-4">
            <h2 className="font-bold text-[var(--sb-text)]">Create Job Posting</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <FormField id="jTitle" label="Job Title" required>
                <input id="jTitle" required className={inputClassName} value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="e.g., Backend Python Developer" />
              </FormField>
              <FormField id="jInd" label="Industry">
                <input id="jInd" className={inputClassName} value={form.industry} onChange={(e) => setForm({ ...form, industry: e.target.value })} />
              </FormField>
              <FormField id="jLoc" label="Location">
                <input id="jLoc" className={inputClassName} value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} placeholder="Bengaluru / Remote" />
              </FormField>
              <div className="grid grid-cols-2 gap-2">
                <FormField id="jMode" label="Work Mode">
                  <select id="jMode" className={inputClassName} value={form.work_mode} onChange={(e) => setForm({ ...form, work_mode: e.target.value })}>
                    <option value="remote">Remote</option>
                    <option value="hybrid">Hybrid</option>
                    <option value="onsite">On-site</option>
                  </select>
                </FormField>
                <FormField id="jType" label="Job Type">
                  <select id="jType" className={inputClassName} value={form.job_type} onChange={(e) => setForm({ ...form, job_type: e.target.value })}>
                    <option value="full_time">Full-time</option>
                    <option value="part_time">Part-time</option>
                    <option value="internship">Internship</option>
                    <option value="contract">Contract</option>
                  </select>
                </FormField>
              </div>
              <FormField id="jSkills" label="Required Skills (comma-separated)">
                <input id="jSkills" className={inputClassName} value={form.required_skills} onChange={(e) => setForm({ ...form, required_skills: e.target.value })} placeholder="Python, Flask, SQL, Docker" />
              </FormField>
              <FormField id="jSal" label="Salary / Stipend (Optional)">
                <input id="jSal" className={inputClassName} value={form.salary_text} onChange={(e) => setForm({ ...form, salary_text: e.target.value })} placeholder="e.g., ₹8–12 LPA" />
              </FormField>
            </div>
            <FormField id="jDesc" label="Job Description" required>
              <textarea id="jDesc" required rows={4} className={inputClassName} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} placeholder="Responsibilities, required skills, and team context..." />
            </FormField>
            <Button type="submit">Publish Job</Button>
          </form>
        )}

        {loading ? (
          <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-8 text-center text-sm text-[var(--sb-text-muted)]">
            Loading jobs...
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-5 items-start">
            {/* Jobs List */}
            <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-4 space-y-3">
              <h2 className="font-bold text-sm text-[var(--sb-text)]">Your Jobs ({jobs.length})</h2>
              {jobs.length === 0 ? (
                <p className="text-xs text-[var(--sb-text-muted)]">No jobs posted yet. Click Post New Job above.</p>
              ) : (
                <div className="space-y-2">
                  {jobs.map((j) => (
                    <div
                      key={j.id}
                      className={`rounded-xl border p-3 transition ${
                        selectedJob?.id === j.id
                          ? "border-[var(--sb-blue)] bg-[var(--sb-blue)]/8"
                          : "border-[var(--sb-border)] bg-[var(--sb-bg)]"
                      }`}
                    >
                      <button type="button" onClick={() => setSelectedJob(j)} className="w-full text-left">
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-semibold text-sm text-[var(--sb-text)] truncate">{j.title}</span>
                          <StatusBadge tone={j.status === "active" ? "success" : "neutral"}>{j.status}</StatusBadge>
                        </div>
                        <div className="text-xs text-[var(--sb-text-muted)] mt-1">
                          {j.location || "Location N/A"} · {j.application_count ?? 0} applicants
                        </div>
                      </button>
                      <div className="flex gap-2 mt-2 pt-2 border-t border-[var(--sb-border)]">
                        {j.status === "active" ? (
                          <button type="button" onClick={() => toggleJobStatus(j, "closed")} className="text-[11px] font-semibold text-amber-600 hover:underline">
                            Close Job
                          </button>
                        ) : (
                          <button type="button" onClick={() => toggleJobStatus(j, "active")} className="text-[11px] font-semibold text-[var(--sb-green)] hover:underline">
                            Reopen / Publish
                          </button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Application Pipeline */}
            <div className="lg:col-span-2 rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-4 min-w-0">
              <div className="flex items-center justify-between gap-2">
                <h2 className="font-bold text-sm text-[var(--sb-text)] flex items-center gap-2">
                  <Users className="w-4 h-4 text-[var(--sb-blue)]" />
                  {selectedJob ? `Applications for ${selectedJob.title}` : "Select a job to view applications"}
                </h2>
                <span className="text-xs text-[var(--sb-text-muted)]">{applications.length} total</span>
              </div>

              {applications.length === 0 ? (
                <p className="text-sm text-[var(--sb-text-muted)]">No applications submitted for this job yet.</p>
              ) : (
                <div className="space-y-3">
                  {applications.map((a) => (
                    <div key={a.id} className="rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] p-4 space-y-2.5">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div>
                          <div className="font-bold text-sm text-[var(--sb-text)]">{a.applicant_name}</div>
                          <div className="text-xs text-[var(--sb-text-muted)]">
                            {a.resume_name ? `Resume: ${a.resume_name}` : "Profile skills shared"}
                          </div>
                        </div>
                        <select
                          aria-label={`Status for ${a.applicant_name}`}
                          value={a.status}
                          onChange={(e) => updateAppStatus(a.id, e.target.value)}
                          className="h-9 rounded-lg border border-[var(--sb-border)] bg-[var(--sb-surface)] px-2.5 text-xs font-semibold text-[var(--sb-text)]"
                        >
                          {STAGES.map((st) => (
                            <option key={st.id} value={st.id}>{st.label}</option>
                          ))}
                        </select>
                      </div>

                      {a.shared_skills?.length > 0 && (
                        <div className="flex flex-wrap gap-1.5">
                          {a.shared_skills.slice(0, 8).map((s) => (
                            <span key={s} className="text-[11px] px-2 py-0.5 rounded-full border border-[var(--sb-border)] bg-[var(--sb-surface)] text-[var(--sb-text)]">
                              {s}
                            </span>
                          ))}
                        </div>
                      )}

                      {a.cover_note && <p className="text-xs text-[var(--sb-text-muted)]">Note: {a.cover_note}</p>}

                      <div className="flex flex-wrap items-center gap-2 pt-1">
                        <Calendar className="w-3.5 h-3.5 text-[var(--sb-text-muted)]" />
                        <input
                          type="text"
                          value={interviewNote[a.id] ?? (a.interview_details || "")}
                          onChange={(e) => setInterviewNote({ ...interviewNote, [a.id]: e.target.value })}
                          placeholder="Optional interview date/link (saved when setting Interview stage)"
                          className="flex-1 min-w-[200px] h-8 rounded-lg border border-[var(--sb-border)] bg-[var(--sb-surface)] px-2.5 text-xs text-[var(--sb-text)]"
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
