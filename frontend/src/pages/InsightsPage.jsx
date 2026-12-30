import { useCallback, useEffect, useState } from "react";
import { BarChart3, Building2, Info, RefreshCw } from "lucide-react";
import AppShell from "../layouts/AppShell";
import BackButton from "../components/BackButton";
import Button from "../components/Button";
import SearchableCombobox from "../components/SearchableCombobox";
import { apiRequest } from "../services/apiClient";

export default function InsightsPage() {
  const [industries, setIndustries] = useState([]);
  const [industry, setIndustry] = useState("");
  const [company, setCompany] = useState("");
  const [insights, setInsights] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    apiRequest("/skills/catalog")
      .then((d) => setIndustries(d.industries || []))
      .catch(() => {});
  }, []);

  const fetchInsights = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const params = new URLSearchParams();
      if (industry.trim()) params.set("industry", industry.trim());
      if (company.trim()) params.set("company", company.trim());
      const data = await apiRequest(`/skills/insights?${params.toString()}`);
      setInsights(data);
    } catch (err) {
      setError(err.message || "Could not load job market insights.");
    } finally {
      setLoading(false);
    }
  }, [industry, company]);

  useEffect(() => {
    fetchInsights();
  }, [fetchInsights]);

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <BackButton fallbackTo="/seeker" label="Back to Dashboard" />
          <div className="sb-glass rounded-2xl border border-[var(--sb-border)] p-5 sm:p-6">
          <div className="inline-flex items-center gap-2 text-xs font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] mb-1">
            <BarChart3 className="w-4 h-4" /> Company &amp; Industry Insights
          </div>
          <h1 className="text-2xl sm:text-3xl font-bold text-[var(--sb-text)]">Observed Skill Demand</h1>
          <p className="text-sm text-[var(--sb-text-muted)] mt-1">
            Calculated directly from active job listings currently stored in SkillBridge—no invented trends or predictions.
          </p>
          </div>
        </div>

        <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 grid grid-cols-1 md:grid-cols-3 gap-4 items-end">
          <div className="min-w-0">
            <label className="block text-xs font-semibold text-[var(--sb-text-muted)] mb-1.5">Industry</label>
            <SearchableCombobox
              value={industry}
              onChange={setIndustry}
              options={industries}
              placeholder="All industries"
            />
          </div>
          <div className="min-w-0">
            <label className="block text-xs font-semibold text-[var(--sb-text-muted)] mb-1.5">Company Name (Optional)</label>
            <div className="relative">
              <Building2 className="w-4 h-4 text-[var(--sb-text-muted)] absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={company}
                onChange={(e) => setCompany(e.target.value)}
                placeholder="e.g. TCS, Infosys, Accenture"
                className="w-full h-11 rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] pl-9 pr-3 text-sm text-[var(--sb-text)]"
              />
            </div>
          </div>
          <div>
            <Button onClick={fetchInsights} disabled={loading} className="w-full sm:w-auto">
              <RefreshCw className={`w-4 h-4 mr-1.5 ${loading ? "animate-spin motion-reduce:animate-none" : ""}`} />
              Refresh Insights
            </Button>
          </div>
        </div>

        {error && <p className="text-sm text-red-600 dark:text-red-400">{error}</p>}

        {insights && (
          <div className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-4">
                <div className="text-xs text-[var(--sb-text-muted)]">Jobs Analyzed</div>
                <div className="text-2xl font-bold text-[var(--sb-text)] mt-1">{insights.sample_size} jobs</div>
              </div>
              <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-4">
                <div className="text-xs text-[var(--sb-text-muted)]">Where These Jobs Come From</div>
                <div className="text-sm font-semibold text-[var(--sb-text)] mt-1.5 capitalize">
                  {Object.keys(insights.sources || {}).length
                    ? Object.entries(insights.sources)
                        .map(([s, c]) => `${s} (${c})`)
                        .join(", ")
                    : "No listings"}
                </div>
              </div>
              <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-4">
                <div className="text-xs text-[var(--sb-text-muted)]">Most Recent Job Update</div>
                <div className="text-sm font-semibold text-[var(--sb-text)] mt-1.5">
                  {insights.latest_listing_at
                    ? new Date(insights.latest_listing_at).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" })
                    : "Not specified"}
                </div>
              </div>
            </div>

            {insights.limitations?.length > 0 && (
              <div className="rounded-xl border border-[var(--sb-border)] border-l-4 border-l-[var(--sb-blue)] bg-[var(--sb-surface)] p-4 text-xs sm:text-sm text-[var(--sb-text)] space-y-1.5">
                <div className="font-bold flex items-center gap-2 text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]">
                  <Info className="w-4 h-4 shrink-0" /> About This Data
                </div>
                {insights.limitations.map((lim, idx) => (
                  <p key={idx} className="text-[var(--sb-text-muted)]">• {lim}</p>
                ))}
              </div>
            )}

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-3 min-w-0">
                <h2 className="font-bold text-[var(--sb-text)]">Most Requested Skills</h2>
                {insights.top_skills?.length === 0 ? (
                  <p className="text-sm text-[var(--sb-text-muted)]">No specific skills were listed in this group of jobs yet.</p>
                ) : (
                  <div className="space-y-3">
                    {insights.top_skills.map((item) => (
                      <div key={item.skill} className="space-y-1">
                        <div className="flex justify-between text-xs">
                          <span className="font-semibold text-[var(--sb-text)]">{item.skill}</span>
                          <span className="text-[var(--sb-text-muted)]">
                            {item.count} jobs ({item.share_pct}%)
                          </span>
                        </div>
                        <div className="h-2.5 w-full rounded-full bg-[var(--sb-bg)] overflow-hidden border border-[var(--sb-border)]">
                          <div
                            className="h-full rounded-full bg-gradient-to-r from-[var(--sb-blue)] via-[var(--sb-cyan)] to-[var(--sb-green)] transition-all duration-300"
                            style={{ width: `${Math.min(100, Math.max(4, item.share_pct))}%` }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-4 min-w-0">
                <div>
                  <h2 className="font-bold text-[var(--sb-text)] mb-2">Work Modes Mentioned</h2>
                  {insights.work_modes?.length === 0 ? (
                    <p className="text-sm text-[var(--sb-text-muted)]">No listings in this group.</p>
                  ) : (
                    <div className="space-y-2">
                      {insights.work_modes.map((w) => {
                        const pct = insights.sample_size ? Math.round((w.count / insights.sample_size) * 100) : 0;
                        return (
                          <div key={w.mode} className="space-y-1">
                            <div className="flex justify-between text-xs">
                              <span className="capitalize font-medium text-[var(--sb-text)]">{w.mode}</span>
                              <span className="text-[var(--sb-text-muted)]">{w.count} ({pct}%)</span>
                            </div>
                            <div className="h-2 w-full rounded-full bg-[var(--sb-bg)] overflow-hidden">
                              <div className="h-full rounded-full bg-[var(--sb-blue)]" style={{ width: `${Math.max(4, pct)}%` }} />
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>

                <div className="border-t border-[var(--sb-border)] pt-3">
                  <h2 className="font-bold text-[var(--sb-text)] mb-2">Qualifications Mentioned</h2>
                  {insights.top_qualifications?.length === 0 ? (
                    <p className="text-sm text-[var(--sb-text-muted)]">No specific degree requirements were listed in this group.</p>
                  ) : (
                    <div className="space-y-1.5">
                      {insights.top_qualifications.map((q) => (
                        <div key={q.label} className="flex justify-between text-xs rounded-lg border border-[var(--sb-border)] bg-[var(--sb-bg)] px-3 py-2">
                          <span className="text-[var(--sb-text)]">{q.label}</span>
                          <span className="font-semibold text-[var(--sb-text-muted)]">{q.count}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
