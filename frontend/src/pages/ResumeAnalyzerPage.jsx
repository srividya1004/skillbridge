import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  CheckCircle2,
  FileText,
  RefreshCw,
  Trash2,
  Upload,
} from "lucide-react";
import BackButton from "../components/BackButton";
import Button from "../components/Button";
import Card from "../components/Card";
import FormField, { inputClassName } from "../components/FormField";
import { EmptyState, Skeleton, StatusBadge } from "../components/Status";
import AppShell from "../layouts/AppShell";
import { apiRequest } from "../services/apiClient";

export default function ResumeAnalyzerPage() {
  const [resumes, setResumes] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  // Editable draft state
  const [form, setForm] = useState({
    name: "",
    email: "",
    phone: "",
    links: "",
    skills: "",
    education: "",
    experience: "",
    projects: "",
    certifications: "",
  });

  const populateForm = (an) => {
    const src = an?.confirmed_snapshot || an?.draft || {};
    setForm({
      name: src.name || "",
      email: src.email || "",
      phone: src.phone || "",
      links: (src.links || []).join("\n"),
      skills: (src.skills || []).join(", "),
      education: (src.education || []).join("\n"),
      experience: (src.experience || []).join("\n"),
      projects: (src.projects || []).join("\n"),
      certifications: (src.certifications || []).join("\n"),
    });
  };

  const loadDetail = useCallback(async (id) => {
    if (!id) {
      setAnalysis(null);
      return;
    }
    try {
      const data = await apiRequest(`/resumes/${id}`);
      setAnalysis(data.latest_analysis);
      populateForm(data.latest_analysis);
    } catch (err) {
      setError(err.message);
    }
  }, []);

  const loadResumes = useCallback(async () => {
    setLoading(true);
    try {
      const data = await apiRequest("/resumes");
      const items = data.items || [];
      setResumes(items);
      const active = items.find((r) => r.is_active) || items[0];
      if (active) {
        setSelectedId(active.id);
        await loadDetail(active.id);
      } else {
        setSelectedId(null);
        setAnalysis(null);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [loadDetail]);

  useEffect(() => {
    loadResumes();
  }, [loadResumes]);

  const handleUpload = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    setError("");
    setNotice("");
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("file", file);
      const res = await apiRequest("/resumes", { method: "POST", body: fd });
      setNotice(`Uploaded "${res.resume.original_name}" (v${res.resume.version}) and set as active.`);
      await loadResumes();
    } catch (err) {
      setError(err.message || "Failed to upload resume.");
    } finally {
      setUploading(false);
    }
  };

  const handleActivate = async (id) => {
    setError("");
    setNotice("");
    try {
      await apiRequest(`/resumes/${id}/activate`, { method: "POST" });
      setNotice("Active resume updated.");
      await loadResumes();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDelete = async (id) => {
    setError("");
    setNotice("");
    try {
      await apiRequest(`/resumes/${id}`, { method: "DELETE" });
      setNotice("Resume version deleted.");
      await loadResumes();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleReanalyze = async () => {
    if (!selectedId) return;
    setError("");
    setNotice("");
    try {
      const res = await apiRequest(`/resumes/${selectedId}/analyze`, { method: "POST" });
      setAnalysis(res.analysis);
      populateForm(res.analysis);
      setNotice("Re-extracted structured fields from stored resume.");
    } catch (err) {
      setError(err.message);
    }
  };

  const handleConfirm = async (e) => {
    e.preventDefault();
    if (!selectedId) return;
    setSaving(true);
    setError("");
    setNotice("");
    try {
      const toLines = (s) => s.split("\n").map((x) => x.trim()).filter(Boolean);
      const toCsv = (s) => s.split(",").map((x) => x.trim()).filter(Boolean);
      const res = await apiRequest(`/resumes/${selectedId}/confirm`, {
        method: "POST",
        body: {
          name: form.name.trim(),
          email: form.email.trim(),
          phone: form.phone.trim(),
          links: toLines(form.links),
          skills: toCsv(form.skills),
          education: toLines(form.education),
          experience: toLines(form.experience),
          projects: toLines(form.projects),
          certifications: toLines(form.certifications),
        },
      });
      setAnalysis(res.analysis);
      setNotice("Confirmed details saved to your career profile.");
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <BackButton fallbackTo="/seeker" label="Back to Dashboard" />
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-[var(--sb-text)]">Resume Analyzer</h1>
            <p className="text-sm text-[var(--sb-text-muted)]">
              Upload English PDF or DOCX resumes (max 2 MB, up to 3 versions), review extracted skills, and confirm your profile.
            </p>
          </div>
          <label className="cursor-pointer">
            <input
              type="file"
              accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
              className="hidden"
              onChange={handleUpload}
              disabled={uploading}
            />
            <span className="sb-transition inline-flex items-center gap-2 rounded-xl bg-[var(--sb-blue-accessible)] px-4 py-2.5 text-sm font-medium text-white shadow-sm hover:bg-[var(--sb-navy)]">
              <Upload className="h-4 w-4" />
              {uploading ? "Uploading & Parsing..." : "Upload Resume"}
            </span>
          </label>
        </div>

        {error && (
          <div role="alert" className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-3.5 text-sm text-rose-500">
            {error}
          </div>
        )}
        {notice && (
          <div className="flex items-center gap-2 rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-3.5 text-sm text-emerald-600 dark:text-emerald-400">
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            <span>{notice}</span>
          </div>
        )}

        {loading ? (
          <Card className="space-y-3">
            <Skeleton className="h-6 w-1/3" />
            <Skeleton className="h-20 w-full" />
          </Card>
        ) : resumes.length === 0 ? (
          <EmptyState
            icon={FileText}
            title="No resumes uploaded yet"
            description="Upload a text-based PDF or DOCX resume to extract skills, or build your profile manually without a resume."
            action={
              <Link to="/seeker/onboarding">
                <Button variant="secondary">Edit Manual Profile</Button>
              </Link>
            }
          />
        ) : (
          <div className="grid gap-6 lg:grid-cols-12">
            {/* Resume Versions Sidebar */}
            <div className="space-y-3 lg:col-span-4">
              <h2 className="text-sm font-bold uppercase tracking-wider text-[var(--sb-text-muted)]">
                Saved Versions ({resumes.length}/3)
              </h2>
              {resumes.map((r) => (
                <Card
                  key={r.id}
                  className={`cursor-pointer p-4 sb-transition ${
                    selectedId === r.id ? "border-[var(--sb-blue)]" : ""
                  }`}
                >
                  <div
                    onClick={() => {
                      setSelectedId(r.id);
                      loadDetail(r.id);
                    }}
                    className="space-y-2"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <p className="truncate text-sm font-bold text-[var(--sb-text)]">
                        {r.original_name}
                      </p>
                      <StatusBadge tone={r.is_active ? "success" : "neutral"}>
                        {r.is_active ? "Active" : `v${r.version}`}
                      </StatusBadge>
                    </div>
                    <p className="text-xs text-[var(--sb-text-muted)]">
                      {r.file_type.toUpperCase()} • {(r.size_bytes / 1024).toFixed(1)} KB • {r.parse_status.replace("_", " ")}
                    </p>
                  </div>
                  <div className="mt-3 flex items-center gap-2 border-t border-[var(--sb-border)] pt-2.5">
                    {!r.is_active && (
                      <Button size="sm" variant="secondary" onClick={() => handleActivate(r.id)}>
                        Set Active
                      </Button>
                    )}
                    <button
                      type="button"
                      onClick={() => handleDelete(r.id)}
                      aria-label={`Delete ${r.original_name}`}
                      className="ml-auto rounded-lg p-1.5 text-[var(--sb-text-muted)] hover:bg-rose-500/10 hover:text-rose-500"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </Card>
              ))}
            </div>

            {/* Extraction Review & Confirmation Form */}
            <div className="space-y-4 lg:col-span-8">
              {analysis?.parse_status === "unreadable_scanned" && (
                <Card className="border-amber-500/40 bg-amber-500/10">
                  <div className="flex items-start gap-3">
                    <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-500" />
                    <div className="space-y-1">
                      <h3 className="text-sm font-bold text-[var(--sb-text)]">
                        Unreadable / Scanned Document Detected
                      </h3>
                      <p className="text-xs text-[var(--sb-text-muted)]">
                        {analysis.warnings?.[0]}
                      </p>
                      <Link to="/seeker/onboarding" className="inline-block pt-1">
                        <Button size="sm" variant="secondary">Enter Profile Manually</Button>
                      </Link>
                    </div>
                  </div>
                </Card>
              )}

              {analysis && analysis.parse_status === "parsed" && (
                <Card>
                  <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <h2 className="text-lg font-bold text-[var(--sb-text)]">
                        Review & Confirm Extracted Information
                      </h2>
                      <p className="text-xs text-[var(--sb-text-muted)]">
                        {analysis.confirmed_at
                          ? "Confirmed on your profile."
                          : "Draft extraction—edit any field and confirm before using."}
                      </p>
                    </div>
                    <Button size="sm" variant="ghost" onClick={handleReanalyze}>
                      <RefreshCw className="h-3.5 w-3.5" /> Re-analyze
                    </Button>
                  </div>

                  <form onSubmit={handleConfirm} className="space-y-4">
                    <div className="grid gap-4 sm:grid-cols-3">
                      <FormField id="extName" label="Name">
                        <input
                          id="extName"
                          value={form.name}
                          onChange={(e) => setForm({ ...form, name: e.target.value })}
                          className={inputClassName}
                        />
                      </FormField>
                      <FormField id="extEmail" label="Email">
                        <input
                          id="extEmail"
                          value={form.email}
                          onChange={(e) => setForm({ ...form, email: e.target.value })}
                          className={inputClassName}
                        />
                      </FormField>
                      <FormField id="extPhone" label="Phone">
                        <input
                          id="extPhone"
                          value={form.phone}
                          onChange={(e) => setForm({ ...form, phone: e.target.value })}
                          className={inputClassName}
                        />
                      </FormField>
                    </div>

                    <FormField
                      id="extSkills"
                      label="Extracted Skills (comma-separated)"
                      hint="Matched against SkillBridge's multi-industry skill taxonomy."
                    >
                      <input
                        id="extSkills"
                        value={form.skills}
                        onChange={(e) => setForm({ ...form, skills: e.target.value })}
                        className={inputClassName}
                      />
                    </FormField>

                    <div className="grid gap-4 sm:grid-cols-2">
                      <FormField id="extEdu" label="Education (one per line)">
                        <textarea
                          id="extEdu"
                          rows={3}
                          value={form.education}
                          onChange={(e) => setForm({ ...form, education: e.target.value })}
                          className={inputClassName}
                        />
                      </FormField>
                      <FormField id="extCerts" label="Certifications (one per line)">
                        <textarea
                          id="extCerts"
                          rows={3}
                          value={form.certifications}
                          onChange={(e) => setForm({ ...form, certifications: e.target.value })}
                          className={inputClassName}
                        />
                      </FormField>
                    </div>

                    <FormField id="extExp" label="Experience (one bullet/line per row)">
                      <textarea
                        id="extExp"
                        rows={4}
                        value={form.experience}
                        onChange={(e) => setForm({ ...form, experience: e.target.value })}
                        className={inputClassName}
                      />
                    </FormField>

                    <FormField id="extProj" label="Projects (one bullet/line per row)">
                      <textarea
                        id="extProj"
                        rows={3}
                        value={form.projects}
                        onChange={(e) => setForm({ ...form, projects: e.target.value })}
                        className={inputClassName}
                      />
                    </FormField>

                    <div className="flex flex-wrap justify-between gap-3 pt-2">
                      <Link to="/seeker/ats">
                        <Button variant="secondary">Go to ATS Checker</Button>
                      </Link>
                      <Button type="submit" disabled={saving}>
                        {saving ? "Confirming..." : "Confirm & Save to Profile"}
                      </Button>
                    </div>
                  </form>
                </Card>
              )}
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
