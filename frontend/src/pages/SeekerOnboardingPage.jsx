import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { CheckCircle2, FileText, FileUp, Lock, Shield } from "lucide-react";
import BackButton from "../components/BackButton";
import Button from "../components/Button";
import Card from "../components/Card";
import DatePicker from "../components/DatePicker";
import FormField, { inputClassName } from "../components/FormField";
import { StatusBadge } from "../components/Status";
import { useAuth } from "../context/AuthContext";
import AppShell from "../layouts/AppShell";
import { apiRequest } from "../services/apiClient";

const ROLE_OPTIONS = [
  "Software Engineer",
  "Backend Developer",
  "Frontend Developer",
  "Data Analyst",
  "ML Engineer",
  "Product Analyst",
  "Other",
];

const WORK_MODES = ["remote", "hybrid", "onsite"];

export default function SeekerOnboardingPage() {
  const { refreshUser } = useAuth();
  const navigate = useNavigate();

  const [careerStage, setCareerStage] = useState("fresher");
  const [targetRoles, setTargetRoles] = useState([]);
  const [otherRole, setOtherRole] = useState("");
  const [location, setLocation] = useState("");
  const [workModes, setWorkModes] = useState(["remote"]);
  const [skillsText, setSkillsText] = useState("");
  const [availabilityDate, setAvailabilityDate] = useState("");
  const [visibility, setVisibility] = useState(false);
  const [resumes, setResumes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      apiRequest("/users/me/profile").catch(() => null),
      apiRequest("/resumes").catch(() => ({ items: [] })),
    ])
      .then(([prof, resData]) => {
        if (prof) {
          if (prof.career_stage) setCareerStage(prof.career_stage);
          setTargetRoles(prof.target_roles || []);
          setOtherRole(prof.other_role || "");
          setLocation(prof.location || "");
          setWorkModes(prof.work_modes?.length ? prof.work_modes : ["remote"]);
          setSkillsText((prof.skills || []).join(", "));
          setAvailabilityDate(prof.availability_date || "");
          setVisibility(Boolean(prof.visibility));
        }
        setResumes(resData?.items || []);
      })
      .finally(() => setLoading(false));
  }, []);

  const toggleItem = (list, setter, item) => {
    setter(list.includes(item) ? list.filter((x) => x !== item) : [...list, item]);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    setMessage("");
    try {
      const skills = skillsText
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);

      await apiRequest("/users/me/profile", {
        method: "PATCH",
        body: {
          career_stage: careerStage,
          target_roles: targetRoles,
          other_role: targetRoles.includes("Other") ? otherRole : "",
          location,
          work_modes: workModes,
          skills,
          availability_date: availabilityDate || null,
          visibility,
          onboarding_completed: true,
        },
      });
      await refreshUser();
      setMessage("Profile saved successfully.");
      navigate("/seeker");
    } catch (err) {
      setError(err.message || "Could not save profile.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <AppShell>
      <div className="mx-auto max-w-3xl space-y-6">
        <div>
          <BackButton fallbackTo="/seeker" label="Back to Dashboard" />
          <h1 className="text-2xl font-bold text-[var(--sb-text)]">Career Profile & Onboarding</h1>
          <p className="mt-1 text-sm text-[var(--sb-text-muted)]">
            Set your career stage, target roles, preferences, and privacy settings.
          </p>
        </div>

        {loading ? (
          <Card>
            <p className="text-sm text-[var(--sb-text-muted)]">Loading profile...</p>
          </Card>
        ) : (
          <form onSubmit={handleSave} className="space-y-6">
            {error && (
              <div role="alert" className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-sm text-rose-500">
                {error}
              </div>
            )}
            {message && (
              <div className="flex items-center gap-2 rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-3 text-sm text-emerald-600 dark:text-emerald-400">
                <CheckCircle2 className="h-4 w-4" /> {message}
              </div>
            )}

            <Card className="space-y-5">
              <FormField label="Career stage" required>
                <div className="grid grid-cols-3 gap-2.5">
                  {[
                    { id: "student", label: "Student" },
                    { id: "fresher", label: "Fresher" },
                    { id: "experienced", label: "Experienced" },
                  ].map((s) => (
                    <button
                      key={s.id}
                      type="button"
                      onClick={() => setCareerStage(s.id)}
                      className={`sb-transition rounded-xl border px-3 py-2.5 text-sm font-medium ${
                        careerStage === s.id
                          ? "border-[var(--sb-blue)] bg-[var(--sb-blue)]/12 text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]"
                          : "border-[var(--sb-border)] bg-[var(--sb-surface)] text-[var(--sb-text-muted)]"
                      }`}
                    >
                      {s.label}
                    </button>
                  ))}
                </div>
              </FormField>

              <FormField label="Target roles (select one or more)">
                <div className="flex flex-wrap gap-2">
                  {ROLE_OPTIONS.map((r) => {
                    const active = targetRoles.includes(r);
                    return (
                      <button
                        key={r}
                        type="button"
                        onClick={() => toggleItem(targetRoles, setTargetRoles, r)}
                        className={`sb-transition rounded-full border px-3.5 py-1.5 text-xs font-medium ${
                          active
                            ? "border-[var(--sb-blue)] bg-[var(--sb-blue)]/15 text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]"
                            : "border-[var(--sb-border)] bg-[var(--sb-surface)] text-[var(--sb-text-muted)]"
                        }`}
                      >
                        {r}
                      </button>
                    );
                  })}
                </div>
              </FormField>

              {targetRoles.includes("Other") && (
                <FormField id="otherRole" label="Specify other target role">
                  <input
                    id="otherRole"
                    type="text"
                    value={otherRole}
                    onChange={(e) => setOtherRole(e.target.value)}
                    placeholder="e.g., Embedded Systems Engineer"
                    className={inputClassName}
                  />
                </FormField>
              )}

              <div className="grid gap-4 sm:grid-cols-2">
                <FormField id="location" label="Preferred location">
                  <input
                    id="location"
                    type="text"
                    value={location}
                    onChange={(e) => setLocation(e.target.value)}
                    placeholder="Bengaluru / Mysuru / Remote"
                    className={inputClassName}
                  />
                </FormField>

                <FormField id="availabilityDate" label="Earliest availability date">
                  <DatePicker
                    id="availabilityDate"
                    value={availabilityDate}
                    onChange={setAvailabilityDate}
                    minDate={new Date()}
                    placeholder="Choose availability date"
                  />
                </FormField>
              </div>

              <FormField label="Work mode preferences">
                <div className="flex flex-wrap gap-2">
                  {WORK_MODES.map((m) => (
                    <button
                      key={m}
                      type="button"
                      onClick={() => toggleItem(workModes, setWorkModes, m)}
                      className={`sb-transition rounded-xl border px-3.5 py-1.5 text-xs font-medium capitalize ${
                        workModes.includes(m)
                          ? "border-[var(--sb-green)] bg-[var(--sb-green)]/12 text-[var(--sb-green-accessible)]"
                          : "border-[var(--sb-border)] bg-[var(--sb-surface)] text-[var(--sb-text-muted)]"
                      }`}
                    >
                      {m}
                    </button>
                  ))}
                </div>
              </FormField>

              <FormField
                id="skills"
                label="Confirmed skills (comma-separated)"
                hint="Add skills manually or confirm extracted skills in Resume Analyzer."
              >
                <input
                  id="skills"
                  type="text"
                  value={skillsText}
                  onChange={(e) => setSkillsText(e.target.value)}
                  placeholder="Python, React, SQL, Data Structures"
                  className={inputClassName}
                />
              </FormField>
            </Card>

            {/* Actual Resume Status & Link to Resume Analyzer */}
            <Card className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div className="space-y-1 min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  {resumes.length > 0 ? (
                    <FileText className="h-4 w-4 text-[var(--sb-green)]" />
                  ) : (
                    <FileUp className="h-4 w-4 text-[var(--sb-blue)]" />
                  )}
                  <h2 className="text-sm font-bold text-[var(--sb-text)]">Resume Upload (Optional)</h2>
                  <StatusBadge tone={resumes.length > 0 ? "success" : "neutral"}>
                    {resumes.length > 0 ? `${resumes.length} Uploaded` : "Not uploaded"}
                  </StatusBadge>
                </div>
                {(() => {
                  const active = resumes.find((r) => r.is_active) || resumes[0];
                  return active ? (
                    <p className="text-xs text-[var(--sb-text-muted)] truncate">
                      Active resume: <strong className="text-[var(--sb-text)]">{active.original_name}</strong> (v{active.version} · {active.parse_status})
                    </p>
                  ) : (
                    <p className="text-xs text-[var(--sb-text-muted)]">
                      Upload an English PDF or DOCX in Resume Analyzer to extract skills automatically, or continue with manual skills above.
                    </p>
                  );
                })()}
              </div>
              <Link to="/seeker/resume" className="shrink-0">
                <Button type="button" size="sm" variant="secondary">
                  {resumes.length > 0 ? "Manage Resumes" : "Upload Resume"}
                </Button>
              </Link>
            </Card>

            {/* Privacy Opt-in */}
            <Card className="flex items-start justify-between gap-4">
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  {visibility ? (
                    <Shield className="h-4 w-4 text-[var(--sb-green)]" />
                  ) : (
                    <Lock className="h-4 w-4 text-[var(--sb-text-muted)]" />
                  )}
                  <h2 className="text-sm font-bold text-[var(--sb-text)]">Recruiter Discovery Visibility</h2>
                  <StatusBadge tone={visibility ? "success" : "neutral"}>
                    {visibility ? "Opted In" : "Private (Default)"}
                  </StatusBadge>
                </div>
                <p className="text-xs text-[var(--sb-text-muted)]">
                  Your profile is private by default. Enable this only if you want verified recruiters to discover your confirmed skills.
                </p>
              </div>
              <input
                type="checkbox"
                aria-label="Opt in to recruiter discovery"
                checked={visibility}
                onChange={(e) => setVisibility(e.target.checked)}
                className="mt-1 h-5 w-5 accent-[var(--sb-blue)]"
              />
            </Card>

            <div className="flex justify-end gap-3">
              <Button type="submit" disabled={saving}>
                {saving ? "Saving..." : "Save & Continue"}
              </Button>
            </div>
          </form>
        )}
      </div>
    </AppShell>
  );
}
