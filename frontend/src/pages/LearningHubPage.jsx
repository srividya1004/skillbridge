import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { BookOpen, CheckCircle2, Clock, ExternalLink, Flag, Globe, ShieldCheck, Sparkles } from "lucide-react";
import AppShell from "../layouts/AppShell";
import BackButton from "../components/BackButton";
import SearchableCombobox from "../components/SearchableCombobox";
import { apiRequest } from "../services/apiClient";

const ACCESS_LABELS = {
  free: "Completely Free",
  free_audit_paid_cert: "Free Learning · Paid Certificate",
  free_preview: "Free Preview",
  paid: "Paid Course",
};

export default function LearningHubPage() {
  const [searchParams] = useSearchParams();
  const initialSkill = searchParams.get("skill") || "";

  const [skillsCatalog, setSkillsCatalog] = useState([]);
  const [filterMeta, setFilterMeta] = useState({ languages: [], resource_types: [], difficulties: [], providers: [] });

  const [skillFilter, setSkillFilter] = useState(initialSkill);
  const [language, setLanguage] = useState("");
  const [resourceType, setResourceType] = useState("");
  const [difficulty, setDifficulty] = useState("");
  const [accessType, setAccessType] = useState("all");
  const [recommendedOnly, setRecommendedOnly] = useState(false);

  const [resources, setResources] = useState([]);
  const [reportedIds, setReportedIds] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    apiRequest("/skills/catalog")
      .then((d) => setSkillsCatalog(d.skills || []))
      .catch(() => {});
  }, []);

  const loadResources = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const params = new URLSearchParams();
      if (skillFilter.trim()) params.set("skill", skillFilter.trim());
      if (language) params.set("language", language);
      if (resourceType) params.set("resource_type", resourceType);
      if (difficulty) params.set("difficulty", difficulty);
      if (accessType && accessType !== "all") params.set("access_type", accessType);
      if (recommendedOnly) params.set("recommended", "1");

      const data = await apiRequest(`/learning/resources?${params.toString()}`);
      setResources(data.items || []);
      if (data.filters) setFilterMeta(data.filters);
    } catch (err) {
      setError(err.message || "Could not load learning resources.");
    } finally {
      setLoading(false);
    }
  }, [skillFilter, language, resourceType, difficulty, accessType, recommendedOnly]);

  useEffect(() => {
    loadResources();
  }, [loadResources]);

  const updateProgress = async (resource, status) => {
    try {
      await apiRequest(`/learning/progress/${encodeURIComponent(resource.item_key)}`, {
        method: "PATCH",
        body: { status },
      });
      setResources((prev) =>
        prev.map((r) => (r.item_key === resource.item_key ? { ...r, user_status: status } : r))
      );
    } catch (err) {
      setError(err.message || "Could not save progress.");
    }
  };

  const reportLink = async (resource) => {
    try {
      await apiRequest(`/learning/resources/${encodeURIComponent(resource.id)}/report`, {
        method: "POST",
        body: { reason: "User reported broken or outdated link" },
      });
      setReportedIds((prev) => ({ ...prev, [resource.id]: true }));
    } catch (err) {
      setError(err.message || "Could not submit link report.");
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <BackButton
            fallbackTo={initialSkill ? "/seeker/roadmap" : "/seeker"}
            label={initialSkill ? "Back to Roadmap" : "Back to Dashboard"}
          />
          <div className="sb-glass rounded-2xl border border-[var(--sb-border)] p-5 sm:p-6">
            <div className="inline-flex items-center gap-2 text-xs font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] mb-1">
              <BookOpen className="w-4 h-4" /> Coursera-Inspired Learning Hub
            </div>
            <h1 className="text-2xl sm:text-3xl font-bold text-[var(--sb-text)]">Verified Courses, Videos &amp; Guides</h1>
            <p className="text-sm text-[var(--sb-text-muted)] mt-1">
              Every link is verified directly to its official course, playlist, or tutorial across English, Hindi, and Kannada. Opening a link never marks mastery automatically.
            </p>
          </div>
        </div>

        {/* Multi-filter bar */}
        <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
            <div className="sm:col-span-2 min-w-0">
              <label className="block text-xs font-semibold text-[var(--sb-text-muted)] mb-1.5">Skill, Topic, or Industry</label>
              <SearchableCombobox
                value={skillFilter}
                onChange={setSkillFilter}
                options={skillsCatalog}
                placeholder="All skills (e.g. Python, SQL, SEO...)"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[var(--sb-text-muted)] mb-1.5">Language</label>
              <select
                aria-label="Language filter"
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="w-full h-11 rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] px-3 text-sm text-[var(--sb-text)]"
              >
                <option value="">All languages</option>
                {(filterMeta.languages || []).map((l) => (
                  <option key={l} value={l}>{l}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-[var(--sb-text-muted)] mb-1.5">Format</label>
              <select
                aria-label="Format filter"
                value={resourceType}
                onChange={(e) => setResourceType(e.target.value)}
                className="w-full h-11 rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] px-3 text-sm text-[var(--sb-text)]"
              >
                <option value="">All formats</option>
                {(filterMeta.resource_types || []).map((t) => (
                  <option key={t} value={t}>{t}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-[var(--sb-text-muted)] mb-1.5">Access Cost</label>
              <select
                aria-label="Access cost filter"
                value={accessType}
                onChange={(e) => setAccessType(e.target.value)}
                className="w-full h-11 rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] px-3 text-sm text-[var(--sb-text)]"
              >
                <option value="all">All resources</option>
                <option value="free">Completely Free</option>
                <option value="free_audit_paid_cert">Free Learning · Paid Cert</option>
                <option value="free_preview">Free Preview</option>
                <option value="paid">Paid</option>
              </select>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
            <div className="flex flex-wrap items-center gap-4">
              <select
                aria-label="Difficulty filter"
                value={difficulty}
                onChange={(e) => setDifficulty(e.target.value)}
                className="h-9 rounded-lg border border-[var(--sb-border)] bg-[var(--sb-bg)] px-3 text-xs text-[var(--sb-text)]"
              >
                <option value="">All difficulty levels</option>
                {(filterMeta.difficulties || []).map((d) => (
                  <option key={d} value={d}>{d}</option>
                ))}
              </select>

              <label className="inline-flex items-center gap-2 text-xs sm:text-sm text-[var(--sb-text)] cursor-pointer select-none">
                <input
                  type="checkbox"
                  checked={recommendedOnly}
                  onChange={(e) => setRecommendedOnly(e.target.checked)}
                  className="rounded border-[var(--sb-border)]"
                />
                <Sparkles className="w-3.5 h-3.5 text-[var(--sb-blue)]" /> Prioritize my roadmap &amp; skill gaps
              </label>
            </div>

            <span className="text-xs text-[var(--sb-text-muted)]">{resources.length} verified resources</span>
          </div>
        </div>

        {error && <p className="text-sm text-red-600 dark:text-red-400">{error}</p>}

        {loading ? (
          <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-8 text-center text-sm text-[var(--sb-text-muted)]">
            Loading verified learning resources...
          </div>
        ) : resources.length === 0 ? (
          <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-8 text-center text-sm text-[var(--sb-text-muted)]">
            No resources matched those filters. Try clearing the language, format, or skill filter.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
            {resources.map((r) => (
              <div
                key={r.id}
                className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] overflow-hidden flex flex-col justify-between min-w-0 hover:border-[var(--sb-blue)] transition"
              >
                <div>
                  {r.thumbnail_url ? (
                    <img
                      src={r.thumbnail_url}
                      alt={r.title}
                      loading="lazy"
                      className="w-full h-36 object-cover border-b border-[var(--sb-border)]"
                    />
                  ) : (
                    <div className="h-24 w-full bg-gradient-to-br from-[var(--sb-navy)] via-[var(--sb-blue)] to-[var(--sb-cyan)] p-4 flex items-end justify-between text-white border-b border-[var(--sb-border)]">
                      <span className="text-xs font-bold uppercase tracking-wider opacity-90 truncate">{r.industry || r.skill}</span>
                      <span className="text-[11px] px-2 py-0.5 rounded-full bg-white/15 backdrop-blur-sm shrink-0">{r.resource_type}</span>
                    </div>
                  )}
                  <div className="p-5 space-y-2.5 min-w-0">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-[var(--sb-blue)]/10 text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]">
                        {r.skill}
                      </span>
                      <span className="text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-[var(--sb-green)]/10 text-[var(--sb-green-accessible)] dark:text-[var(--sb-green)]">
                        {ACCESS_LABELS[r.access_type] || "Free"}
                      </span>
                      {r.is_recommended && (
                        <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full border border-[var(--sb-blue)]/40 text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]">
                          For your goal
                        </span>
                      )}
                    </div>

                    <h2 className="font-bold text-[var(--sb-text)] text-base leading-snug">{r.title}</h2>
                    <p className="text-xs text-[var(--sb-text-muted)]">
                      {r.provider} · {r.resource_type} · {r.difficulty}
                    </p>

                    <div className="flex flex-wrap items-center gap-3 text-xs text-[var(--sb-text-muted)]">
                      <span className="inline-flex items-center gap-1">
                        <Globe className="w-3.5 h-3.5" /> {r.language || "English"}
                      </span>
                      <span className="inline-flex items-center gap-1">
                        <Clock className="w-3.5 h-3.5" /> {r.duration_text}
                      </span>
                    </div>

                    {r.verified_at && (
                      <div className="inline-flex items-center gap-1 text-[11px] text-[var(--sb-text-muted)]">
                        <ShieldCheck className="w-3.5 h-3.5 text-[var(--sb-green)]" /> Verified {r.verified_at}
                      </div>
                    )}

                    {r.paid_note && (
                      <p className="text-xs text-[var(--sb-text-muted)] bg-[var(--sb-bg)] rounded-lg px-2.5 py-1.5 border border-[var(--sb-border)]">
                        {r.paid_note}
                      </p>
                    )}
                  </div>
                </div>

                <div className="px-5 py-3.5 border-t border-[var(--sb-border)] bg-[var(--sb-bg)]/40 space-y-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <a
                      href={r.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] hover:underline"
                    >
                      Open Resource <ExternalLink className="w-3.5 h-3.5" />
                    </a>
                    <div className="flex items-center gap-1.5">
                      {r.user_status === "completed" && <CheckCircle2 className="w-4 h-4 text-[var(--sb-green)]" />}
                      <select
                        aria-label={`Progress for ${r.title}`}
                        value={r.user_status}
                        onChange={(e) => updateProgress(r, e.target.value)}
                        className="h-8 rounded-lg border border-[var(--sb-border)] bg-[var(--sb-surface)] px-2 text-xs text-[var(--sb-text)]"
                      >
                        <option value="not_started">Not started</option>
                        <option value="in_progress">In progress</option>
                        <option value="completed">Completed</option>
                      </select>
                    </div>
                  </div>
                  <div className="flex justify-end">
                    {reportedIds[r.id] ? (
                      <span className="text-[11px] text-[var(--sb-green)]">Link flagged for recheck</span>
                    ) : (
                      <button
                        type="button"
                        onClick={() => reportLink(r)}
                        className="inline-flex items-center gap-1 text-[11px] text-[var(--sb-text-muted)] hover:text-[var(--sb-text)]"
                      >
                        <Flag className="w-3 h-3" /> Report broken link
                      </button>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
