import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  Award,
  BookOpen,
  CheckCircle2,
  Circle,
  Clock,
  ExternalLink,
  GitBranch,
  Map as MapIcon,
  Plus,
  RefreshCw,
  Sparkles,
  Trash2,
} from "lucide-react";
import AppShell from "../layouts/AppShell";
import BackButton from "../components/BackButton";
import Button from "../components/Button";
import SearchableCombobox from "../components/SearchableCombobox";
import { apiRequest } from "../services/apiClient";

function computeTiers(milestones) {
  const bySkill = new globalThis.Map(milestones.map((m) => [m.skill, m]));
  const depthMemo = new globalThis.Map();

  function getDepth(skill, visiting = new Set()) {
    if (depthMemo.has(skill)) return depthMemo.get(skill);
    if (visiting.has(skill)) return 0;
    visiting.add(skill);
    const node = bySkill.get(skill);
    const pres = (node?.prerequisites || []).filter((p) => bySkill.has(p));
    const d = pres.length === 0 ? 0 : 1 + Math.max(...pres.map((p) => getDepth(p, new Set(visiting))));
    depthMemo.set(skill, d);
    return d;
  }

  const tierMap = new globalThis.Map();
  for (const m of milestones) {
    const d = getDepth(m.skill);
    if (!tierMap.has(d)) tierMap.set(d, []);
    tierMap.get(d).push(m);
  }
  return Array.from(tierMap.entries())
    .sort((a, b) => a[0] - b[0])
    .map(([depth, items]) => ({ depth, items }));
}

export default function RoadmapPage() {
  const [searchParams] = useSearchParams();
  const initialRole = searchParams.get("role") || "";

  const [roles, setRoles] = useState([]);
  const [supportedAssessments, setSupportedAssessments] = useState([]);
  const [suggestedRoles, setSuggestedRoles] = useState([]);
  const [targetRole, setTargetRole] = useState(initialRole);
  const [roadmap, setRoadmap] = useState(null);
  const [allRoadmaps, setAllRoadmaps] = useState([]);
  const [selectedNode, setSelectedNode] = useState(null);
  const [nodeResources, setNodeResources] = useState([]);
  const [loadingResources, setLoadingResources] = useState(false);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState("");

  const loadRoadmaps = async () => {
    try {
      const [cat, rm] = await Promise.all([
        apiRequest("/skills/catalog").catch(() => ({ roles: [], assessment_supported_skills: [] })),
        apiRequest("/roadmaps").catch(() => ({ latest: null, history: [], suggested_roles: [] })),
      ]);
      setRoles(cat.roles || []);
      setSupportedAssessments(cat.assessment_supported_skills || []);
      setSuggestedRoles(rm.suggested_roles || []);
      const list = rm.history || [];
      setAllRoadmaps(list);

      const matchedInitial = initialRole
        ? list.find((r) => r.target_role.toLowerCase() === initialRole.toLowerCase())
        : null;
      const activeRm = matchedInitial || rm.latest || null;
      setRoadmap(activeRm);
      if (activeRm?.milestones?.length) {
        setSelectedNode(activeRm.milestones[0]);
      }
      if (!initialRole && activeRm?.target_role) {
        setTargetRole(activeRm.target_role);
      } else if (!initialRole && cat.roles?.length && !targetRole) {
        setTargetRole(cat.roles[0]);
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRoadmaps();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!selectedNode) return;
    setLoadingResources(true);
    apiRequest(`/learning/resources?skill=${encodeURIComponent(selectedNode.skill)}`)
      .then((d) => setNodeResources(d.items || []))
      .catch(() => setNodeResources([]))
      .finally(() => setLoadingResources(false));
  }, [selectedNode?.skill]); // eslint-disable-line react-hooks/exhaustive-deps

  const handleGenerate = async (roleOverride = "") => {
    const roleToUse = (roleOverride || targetRole).trim();
    if (!roleToUse) return;
    setTargetRole(roleToUse);
    setGenerating(true);
    setError("");
    try {
      const created = await apiRequest("/roadmaps", {
        method: "POST",
        body: { target_role: roleToUse },
      });
      setRoadmap(created);
      setSelectedNode(created.milestones?.[0] || null);
      const rm = await apiRequest("/roadmaps").catch(() => ({ history: [], suggested_roles: [] }));
      setAllRoadmaps(rm.history || []);
      if (rm.suggested_roles) setSuggestedRoles(rm.suggested_roles);
    } catch (err) {
      setError(err.message || "Could not generate roadmap.");
    } finally {
      setGenerating(false);
    }
  };

  const handleDeleteRoadmap = async (id) => {
    try {
      await apiRequest(`/roadmaps/${id}`, { method: "DELETE" });
      const rm = await apiRequest("/roadmaps").catch(() => ({ latest: null, history: [] }));
      setAllRoadmaps(rm.history || []);
      if (roadmap?.id === id) {
        setRoadmap(rm.latest || null);
        setSelectedNode(rm.latest?.milestones?.[0] || null);
      }
    } catch (err) {
      setError(err.message || "Could not remove roadmap.");
    }
  };

  const updateMilestoneStatus = async (milestone, nextStatus) => {
    try {
      await apiRequest(`/learning/progress/${encodeURIComponent(milestone.milestone_key)}`, {
        method: "PATCH",
        body: { status: nextStatus },
      });
      const patchList = (list) =>
        list.map((m) => (m.milestone_key === milestone.milestone_key ? { ...m, status: nextStatus } : m));
      setRoadmap((prev) => (prev ? { ...prev, milestones: patchList(prev.milestones) } : prev));
      setAllRoadmaps((prev) => prev.map((r) => ({ ...r, milestones: patchList(r.milestones) })));
      setSelectedNode((prev) =>
        prev && prev.milestone_key === milestone.milestone_key ? { ...prev, status: nextStatus } : prev
      );
    } catch (err) {
      setError(err.message || "Failed to update milestone progress.");
    }
  };

  const milestones = useMemo(() => roadmap?.milestones || [], [roadmap]);
  const tiers = useMemo(() => computeTiers(milestones), [milestones]);
  const doneCount = milestones.filter((m) => m.status === "completed").length;
  const pct = milestones.length > 0 ? Math.round((doneCount / milestones.length) * 100) : 0;

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <BackButton
            fallbackTo={initialRole ? "/seeker/gaps" : "/seeker"}
            label={initialRole ? "Back to Skill Gaps" : "Back to Dashboard"}
          />
          <div className="sb-glass rounded-2xl border border-[var(--sb-border)] p-5 sm:p-6 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
            <div className="min-w-0">
              <div className="inline-flex items-center gap-2 text-xs font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] mb-1">
                <MapIcon className="w-4 h-4" /> Multi-Role Interactive Skill Tree
              </div>
              <h1 className="text-2xl sm:text-3xl font-bold text-[var(--sb-text)]">Your Personalized Learning Paths</h1>
              <p className="text-sm text-[var(--sb-text-muted)] mt-1">
                Build and switch between separate roadmaps for different career roles. Completed skills stay saved across all paths.
              </p>
            </div>
            <img
              src="/illustrations/feature-roadmap.webp"
              alt="Career roadmap illustration"
              loading="lazy"
              className="w-24 h-24 sm:w-28 sm:h-28 object-cover rounded-2xl border border-[var(--sb-border)] shrink-0 self-start lg:self-center"
            />
          </div>
        </div>

        {/* Multi-role switcher & suggested paths */}
        <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-4">
          <div className="flex flex-col sm:flex-row gap-3 sm:items-end">
            <div className="flex-1 min-w-0">
              <label className="block text-xs font-semibold text-[var(--sb-text-muted)] mb-1.5">
                Add or Update Career Role Roadmap
              </label>
              <SearchableCombobox
                value={targetRole}
                onChange={setTargetRole}
                options={roles}
                placeholder="Choose or type any career role (e.g. Digital Marketing Specialist)"
              />
            </div>
            <Button onClick={() => handleGenerate()} disabled={generating || !targetRole.trim()}>
              {roadmap?.target_role?.toLowerCase() === targetRole.trim().toLowerCase() ? (
                <RefreshCw className={`w-4 h-4 mr-1.5 ${generating ? "animate-spin motion-reduce:animate-none" : ""}`} />
              ) : (
                <Plus className="w-4 h-4 mr-1.5" />
              )}
              {generating ? "Building..." : "Build / Refresh Path"}
            </Button>
          </div>

          {allRoadmaps.length > 0 && (
            <div className="space-y-1.5">
              <div className="text-xs font-semibold text-[var(--sb-text-muted)]">Your Saved Roadmaps ({allRoadmaps.length})</div>
              <div className="flex flex-wrap gap-2">
                {allRoadmaps.map((rm) => {
                  const active = roadmap?.id === rm.id;
                  const rmDone = rm.milestones?.filter((m) => m.status === "completed").length || 0;
                  const rmTot = rm.milestones?.length || 0;
                  return (
                    <div
                      key={rm.id}
                      className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs transition ${
                        active
                          ? "border-[var(--sb-blue)] bg-[var(--sb-blue)]/10 text-[var(--sb-text)] font-semibold"
                          : "border-[var(--sb-border)] bg-[var(--sb-bg)] text-[var(--sb-text-muted)] hover:border-[var(--sb-blue)]/60"
                      }`}
                    >
                      <button
                        type="button"
                        onClick={() => {
                          setRoadmap(rm);
                          setTargetRole(rm.target_role);
                          setSelectedNode(rm.milestones?.[0] || null);
                        }}
                        className="text-left"
                      >
                        {rm.target_role} ({rmDone}/{rmTot})
                      </button>
                      <button
                        type="button"
                        aria-label={`Delete ${rm.target_role} roadmap`}
                        onClick={() => handleDeleteRoadmap(rm.id)}
                        className="text-[var(--sb-text-muted)] hover:text-red-500 ml-1"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {suggestedRoles.length > 0 && (
            <div className="space-y-1.5 border-t border-[var(--sb-border)] pt-3">
              <div className="text-xs font-semibold text-[var(--sb-text-muted)] flex items-center gap-1.5">
                <Sparkles className="w-3.5 h-3.5 text-[var(--sb-blue)]" /> Suggested Career Paths for Your Profile
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
                {suggestedRoles.slice(0, 4).map((s) => (
                  <button
                    key={s.role}
                    type="button"
                    onClick={() => handleGenerate(s.role)}
                    className="text-left rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] p-2.5 hover:border-[var(--sb-blue)] transition"
                  >
                    <div className="font-semibold text-xs text-[var(--sb-text)] truncate">{s.role}</div>
                    <div className="text-[11px] text-[var(--sb-text-muted)] mt-0.5 line-clamp-2">{s.reason}</div>
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>

        {error && <p className="text-sm text-red-600 dark:text-red-400">{error}</p>}

        {loading ? (
          <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-8 text-center text-sm text-[var(--sb-text-muted)]">
            Loading your skill tree...
          </div>
        ) : !roadmap ? (
          <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-8 text-center text-sm text-[var(--sb-text-muted)]">
            Pick a suggested career path above or enter any target role to generate your interactive skill tree.
          </div>
        ) : (
          <div className="space-y-5">
            <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                <div>
                  <h2 className="font-bold text-[var(--sb-text)]">{roadmap.target_role}</h2>
                  <p className="text-xs text-[var(--sb-text-muted)]">{roadmap.industry}</p>
                </div>
                <span className="text-sm font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]">
                  {doneCount} of {milestones.length} skills completed ({pct}%)
                </span>
              </div>
              <div className="h-2.5 w-full rounded-full bg-[var(--sb-bg)] overflow-hidden border border-[var(--sb-border)]">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-[var(--sb-blue)] via-[var(--sb-cyan)] to-[var(--sb-green)] transition-all duration-500 motion-reduce:transition-none"
                  style={{ width: `${pct}%` }}
                />
              </div>
            </div>

            {milestones.length === 0 ? (
              <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-6 text-sm text-[var(--sb-text-muted)]">
                You already match all listed skills for {roadmap.target_role}! Verify them in Assessments or try another career goal above.
              </div>
            ) : (
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-5 items-start">
                {/* Connected Skill Tree Graph (Exploration Graph style) */}
                <div className="lg:col-span-2 rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-6 min-w-0">
                  <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-[var(--sb-text-muted)]">
                    <span className="font-semibold text-[var(--sb-text)] inline-flex items-center gap-1.5">
                      <GitBranch className="w-4 h-4 text-[var(--sb-blue)]" /> Skill Exploration Graph
                    </span>
                    <div className="flex flex-wrap items-center gap-3">
                      <span className="inline-flex items-center gap-1"><span className="w-2.5 h-2.5 rounded-full bg-[var(--sb-green)]" /> Completed</span>
                      <span className="inline-flex items-center gap-1"><span className="w-2.5 h-2.5 rounded-full bg-[var(--sb-blue)]" /> In progress</span>
                      <span className="inline-flex items-center gap-1"><span className="w-2.5 h-2.5 rounded-full bg-[var(--sb-border)]" /> Upcoming</span>
                    </div>
                  </div>

                  {/* Central Goal Node */}
                  <div className="flex justify-center">
                    <div className="rounded-2xl border-2 border-[var(--sb-cyan)] bg-gradient-to-r from-[var(--sb-navy)] to-[var(--sb-blue)] px-5 py-3 text-white shadow-[0_0_24px_-4px_rgba(0,169,197,0.5)] text-center max-w-sm">
                      <div className="text-[11px] uppercase tracking-wider opacity-85">Active Career Path</div>
                      <div className="font-bold text-sm sm:text-base">{roadmap.target_role}</div>
                    </div>
                  </div>

                  <div className="space-y-4">
                    {tiers.map((tier, tIdx) => (
                      <div key={tier.depth} className="space-y-3">
                        <div className="text-[11px] font-bold uppercase tracking-wider text-[var(--sb-text-muted)] text-center">
                          {tier.depth === 0 ? "Stage 1 · Foundations" : `Stage ${tier.depth + 1} · Unlocks Next`}
                        </div>

                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                          {tier.items.map((m) => {
                            const isDone = m.status === "completed";
                            const isProg = m.status === "in_progress";
                            const isSelected = selectedNode?.milestone_key === m.milestone_key;

                            return (
                              <button
                                key={m.milestone_key}
                                type="button"
                                onClick={() => setSelectedNode(m)}
                                className={`text-left rounded-2xl border p-4 transition duration-200 relative ${
                                  isSelected ? "ring-2 ring-[var(--sb-cyan)] " : ""
                                }${
                                  isDone
                                    ? "border-[var(--sb-green)] bg-[var(--sb-green)]/12 shadow-[0_0_22px_-6px_rgba(16,185,129,0.55)]"
                                    : isProg
                                    ? "border-[var(--sb-blue)] bg-[var(--sb-blue)]/12 shadow-[0_0_22px_-6px_rgba(8,125,180,0.55)]"
                                    : "border-[var(--sb-border)] bg-[var(--sb-bg)] hover:border-[var(--sb-cyan)]/70"
                                }`}
                              >
                                <div className="flex items-start justify-between gap-2">
                                  <div className="flex items-center gap-2 min-w-0">
                                    {isDone ? (
                                      <CheckCircle2 className="w-5 h-5 text-[var(--sb-green)] shrink-0" />
                                    ) : isProg ? (
                                      <Clock className="w-5 h-5 text-[var(--sb-blue)] shrink-0 animate-pulse motion-reduce:animate-none" />
                                    ) : (
                                      <Circle className="w-5 h-5 text-[var(--sb-text-muted)] shrink-0" />
                                    )}
                                    <span className="font-bold text-sm text-[var(--sb-text)] truncate">{m.skill}</span>
                                  </div>
                                  <span className="text-[11px] px-2 py-0.5 rounded-full border border-[var(--sb-border)] bg-[var(--sb-surface)] capitalize text-[var(--sb-text-muted)] shrink-0">
                                    {m.priority}
                                  </span>
                                </div>
                                {m.prerequisites?.length > 0 && (
                                  <div className="mt-2 text-xs text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]">
                                    Requires: {m.prerequisites.join(" + ")}
                                  </div>
                                )}
                              </button>
                            );
                          })}
                        </div>

                        {tIdx < tiers.length - 1 && (
                          <div className="flex justify-center py-1" aria-hidden="true">
                            <svg width="200" height="32" viewBox="0 0 200 32" className="text-[var(--sb-cyan)] opacity-80">
                              <path
                                d="M100 2 L100 28 M40 2 C40 16, 100 16, 100 28 M160 2 C160 16, 100 16, 100 28"
                                fill="none"
                                stroke="currentColor"
                                strokeWidth="2"
                                strokeDasharray="5 4"
                              />
                              <circle cx="100" cy="28" r="3.5" fill="currentColor" />
                            </svg>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>

                  {/* Mini Progress Ring + Tier Summary Strip (inspired by Reference 1 & 3) */}
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 border-t border-[var(--sb-border)] pt-4">
                    <div className="rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] p-3 flex items-center gap-3">
                      <div
                        className="w-12 h-12 rounded-full flex items-center justify-center text-xs font-extrabold text-[var(--sb-text)] shrink-0"
                        style={{
                          background: `conic-gradient(var(--sb-green) ${pct}%, var(--sb-border) ${pct}% 100%)`,
                        }}
                      >
                        <span className="w-9 h-9 rounded-full bg-[var(--sb-surface)] flex items-center justify-center">{pct}%</span>
                      </div>
                      <div className="text-xs">
                        <div className="font-bold text-[var(--sb-text)]">Path Completion</div>
                        <div className="text-[var(--sb-text-muted)]">{doneCount} of {milestones.length} skills completed</div>
                      </div>
                    </div>
                    <div className="rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] p-3 text-xs flex flex-col justify-center">
                      <div className="font-bold text-[var(--sb-text)]">Saved Career Paths</div>
                      <div className="text-[var(--sb-text-muted)]">{allRoadmaps.length} independent role roadmap(s)</div>
                    </div>
                  </div>
                </div>

                {/* Selected Milestone Inspector */}
                <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-4 min-w-0">
                  {selectedNode ? (
                    <>
                      <div>
                        <span className="text-xs font-semibold uppercase tracking-wide text-[var(--sb-text-muted)]">
                          Step {selectedNode.order} · {selectedNode.priority}
                        </span>
                        <h3 className="text-lg font-bold text-[var(--sb-text)] mt-0.5">{selectedNode.skill}</h3>
                        <p className="text-xs text-[var(--sb-text-muted)] mt-1">{selectedNode.reason}</p>
                      </div>

                      <div>
                        <label className="block text-xs font-semibold text-[var(--sb-text-muted)] mb-1.5">Progress Status</label>
                        <select
                          aria-label={`Mark ${selectedNode.skill} status`}
                          value={selectedNode.status}
                          onChange={(e) => updateMilestoneStatus(selectedNode, e.target.value)}
                          className="w-full h-10 rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] px-3 text-sm text-[var(--sb-text)]"
                        >
                          <option value="not_started">Not started</option>
                          <option value="in_progress">In progress</option>
                          <option value="completed">Completed</option>
                        </select>
                      </div>

                      <div className="space-y-2 border-t border-[var(--sb-border)] pt-3">
                        <div className="text-xs font-semibold text-[var(--sb-text)] flex items-center gap-1.5">
                          <BookOpen className="w-3.5 h-3.5 text-[var(--sb-blue)]" /> Recommended Resources
                        </div>
                        {loadingResources ? (
                          <p className="text-xs text-[var(--sb-text-muted)]">Loading resources...</p>
                        ) : nodeResources.length === 0 ? (
                          <Link
                            to={`/seeker/learning?skill=${encodeURIComponent(selectedNode.skill)}`}
                            className="text-xs text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] hover:underline"
                          >
                            Browse Learning Hub
                          </Link>
                        ) : (
                          nodeResources.slice(0, 3).map((r) => (
                            <a
                              key={r.id}
                              href={r.url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="block rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] p-2.5 text-xs hover:border-[var(--sb-blue)] transition"
                            >
                              <div className="font-semibold text-[var(--sb-text)] flex items-center justify-between gap-2">
                                <span className="truncate">{r.title}</span>
                                <ExternalLink className="w-3.5 h-3.5 shrink-0 text-[var(--sb-blue)]" />
                              </div>
                              <div className="text-[var(--sb-text-muted)] mt-0.5">
                                {r.provider} · {r.language || "English"} · {r.access_type === "free" ? "Free" : "Free to audit"}
                              </div>
                            </a>
                          ))
                        )}
                      </div>

                      <div className="border-t border-[var(--sb-border)] pt-3">
                        {supportedAssessments.some((s) => s.toLowerCase() === selectedNode.skill.toLowerCase()) ? (
                          <Link to={`/seeker/assessments?skill=${encodeURIComponent(selectedNode.skill)}`}>
                            <Button variant="secondary" className="w-full">
                              <Award className="w-4 h-4 mr-1.5" /> Take {selectedNode.skill} Assessment
                            </Button>
                          </Link>
                        ) : (
                          <p className="text-xs text-[var(--sb-text-muted)]">
                            No adaptive assessment bank for {selectedNode.skill} yet.
                          </p>
                        )}
                      </div>
                    </>
                  ) : (
                    <p className="text-sm text-[var(--sb-text-muted)]">Select a skill node from the tree to inspect details.</p>
                  )}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </AppShell>
  );
}
