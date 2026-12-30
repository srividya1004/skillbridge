import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ArrowRight, Award, CheckCircle2, Flame, History, PlayCircle, RotateCcw, Sparkles, XCircle } from "lucide-react";
import AppShell from "../layouts/AppShell";
import BackButton from "../components/BackButton";
import Button from "../components/Button";
import SearchableCombobox from "../components/SearchableCombobox";
import { StatusBadge } from "../components/Status";
import { apiRequest } from "../services/apiClient";

const OPTION_LETTERS = ["A", "B", "C", "D"];

export default function AssessmentsPage() {
  const [searchParams] = useSearchParams();
  const skillParam = searchParams.get("skill") || "";

  const [supportedSkills, setSupportedSkills] = useState([]);
  const [selectedSkill, setSelectedSkill] = useState(skillParam);

  const [session, setSession] = useState(null);
  const [selectedOption, setSelectedOption] = useState(null);
  const [stepFeedback, setStepFeedback] = useState(null); // holds feedback + pending next payload for self-paced pacing
  const [streak, setStreak] = useState(0);
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [skillEvidence, setSkillEvidence] = useState({});
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const loadHistoryAndCatalog = async () => {
    try {
      const [cat, hist] = await Promise.all([
        apiRequest("/skills/catalog").catch(() => ({ skills: [], assessment_supported_skills: [] })),
        apiRequest("/assessments/history").catch(() => ({ items: [], skill_evidence: {}, supported_skills: [] })),
      ]);
      const sup = hist.supported_skills?.length ? hist.supported_skills : cat.assessment_supported_skills || [];
      setSupportedSkills(sup);
      setHistory(hist.items || []);
      setSkillEvidence(hist.skill_evidence || {});
      if (!skillParam && !selectedSkill && sup.length > 0) setSelectedSkill(sup[0]);
    } catch {
      // ignore initial error
    }
  };

  useEffect(() => {
    loadHistoryAndCatalog();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const startAssessment = async () => {
    if (!selectedSkill.trim()) return;
    setLoading(true);
    setError("");
    setResult(null);
    setStepFeedback(null);
    setSelectedOption(null);
    setStreak(0);
    try {
      const data = await apiRequest("/assessments/start", {
        method: "POST",
        body: { skill: selectedSkill.trim() },
      });
      setSession(data);
    } catch (err) {
      setError(err.message || "Assessment is unavailable for this skill.");
      setSession(null);
    } finally {
      setLoading(false);
    }
  };

  const checkAnswer = async () => {
    if (selectedOption === null || !session || stepFeedback) return;
    setLoading(true);
    setError("");
    try {
      const data = await apiRequest(`/assessments/${session.attempt_id}/answer`, {
        method: "POST",
        body: { selected_index: selectedOption },
      });
      const correct = Boolean(data.last_feedback?.is_correct);
      setStreak((prev) => (correct ? prev + 1 : 0));
      setStepFeedback({
        selected: selectedOption,
        feedback: data.last_feedback,
        nextPayload: data,
      });
    } catch (err) {
      setError(err.message || "Could not submit answer.");
    } finally {
      setLoading(false);
    }
  };

  const advanceQuestion = async () => {
    if (!stepFeedback || !session) return;
    const data = stepFeedback.nextPayload;
    setStepFeedback(null);
    setSelectedOption(null);

    if (data.completed) {
      const fullRes = await apiRequest(`/assessments/${session.attempt_id}/result`);
      setResult(fullRes);
      setSession(null);
      await loadHistoryAndCatalog();
    } else {
      setSession({
        attempt_id: data.attempt_id,
        skill: session.skill,
        question_number: data.question_number,
        total_questions: data.total_questions,
        current_difficulty: data.current_difficulty,
        question: data.question,
      });
    }
  };

  const isSupported = supportedSkills.some((s) => s.toLowerCase() === selectedSkill.trim().toLowerCase());
  const progressPct = session ? Math.round((session.question_number / session.total_questions) * 100) : 0;

  // Compute difficulty breakdown for graphical summary
  const diffBreakdown = result
    ? ["easy", "medium", "hard"].map((diff) => {
        const rows = (result.responses || []).filter((r) => r.difficulty === diff);
        const right = rows.filter((r) => r.is_correct).length;
        return { diff, total: rows.length, right, pct: rows.length ? Math.round((right / rows.length) * 100) : 0 };
      })
    : [];

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <BackButton
            fallbackTo={skillParam ? "/seeker/roadmap" : "/seeker"}
            label={skillParam ? "Back to Roadmap" : "Back to Dashboard"}
            confirmMessage={session ? "You have an assessment in progress. Are you sure you want to leave?" : ""}
          />
          <div className="sb-glass rounded-2xl border border-[var(--sb-border)] p-5 sm:p-6">
            <div className="inline-flex items-center gap-2 text-xs font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] mb-1">
              <Award className="w-4 h-4" /> Adaptive Skill Assessments
            </div>
            <h1 className="text-2xl sm:text-3xl font-bold text-[var(--sb-text)]">Verify Your Skill Level</h1>
            <p className="text-sm text-[var(--sb-text-muted)] mt-1">
              Self-paced adaptive quizzes start at medium difficulty, prioritize unseen questions across attempts, and store scores separately from self-reported skills.
            </p>
          </div>
        </div>

        {/* Start card */}
        {!session && (
          <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-4">
            <div className="flex flex-col sm:flex-row gap-3 sm:items-end">
              <div className="flex-1 min-w-0">
                <label className="block text-xs font-semibold text-[var(--sb-text-muted)] mb-1.5">Choose Skill to Assess</label>
                <SearchableCombobox
                  value={selectedSkill}
                  onChange={setSelectedSkill}
                  options={supportedSkills}
                  placeholder="Search supported assessment skills (e.g. Python, Java, SQL...)"
                />
              </div>
              <Button onClick={startAssessment} disabled={loading || !selectedSkill.trim()}>
                <PlayCircle className="w-4 h-4 mr-1.5" />
                {loading ? "Starting..." : "Start Assessment"}
              </Button>
            </div>
            {selectedSkill.trim() && !isSupported && (
              <div className="text-xs font-medium text-[var(--sb-text)] rounded-xl border border-[var(--sb-border)] border-l-4 border-l-[var(--sb-blue)] bg-[var(--sb-bg)] p-3 space-y-1.5">
                <p>
                  Validated assessment questions for "{selectedSkill}" are not yet available. You can study this topic in the Learning Hub meanwhile.
                </p>
                <Link
                  to={`/seeker/learning?skill=${encodeURIComponent(selectedSkill.trim())}`}
                  className="inline-block font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] hover:underline"
                >
                  Open {selectedSkill} resources in Learning Hub →
                </Link>
              </div>
            )}
            {error && <p className="text-sm text-red-600 dark:text-red-400">{error}</p>}
          </div>
        )}

        {/* Wayground-inspired engaging self-paced quiz card */}
        {session && (
          <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 sm:p-7 space-y-5 shadow-sm transition-all duration-200">
            {/* Top HUD */}
            <div className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <span className="text-sm font-bold text-[var(--sb-text)]">{session.skill}</span>
                  <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-[var(--sb-bg)] border border-[var(--sb-border)] text-[var(--sb-text-muted)]">
                    Question {session.question_number} of {session.total_questions}
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  {streak >= 2 && (
                    <span className="inline-flex items-center gap-1 text-xs font-bold px-2.5 py-0.5 rounded-full bg-[var(--sb-green)]/15 text-[var(--sb-green-accessible)] dark:text-[var(--sb-green)]">
                      <Flame className="w-3.5 h-3.5" /> {streak} streak
                    </span>
                  )}
                  <StatusBadge status="active">Level: {session.current_difficulty}</StatusBadge>
                </div>
              </div>

              {session.revision_mode && (
                <div className="rounded-xl border border-[var(--sb-border)] border-l-4 border-l-[var(--sb-blue)] bg-[var(--sb-bg)] px-3 py-2 text-xs text-[var(--sb-text)]">
                  You have already practiced all unseen questions for {session.skill}. This session includes revision practice.
                </div>
              )}

              {/* Segmented progress bar */}
              <div className="h-2 w-full rounded-full bg-[var(--sb-bg)] overflow-hidden border border-[var(--sb-border)]">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-[var(--sb-blue)] via-[var(--sb-cyan)] to-[var(--sb-green)] transition-all duration-300 motion-reduce:transition-none"
                  style={{ width: `${progressPct}%` }}
                />
              </div>
            </div>

            <h2 className="text-lg sm:text-2xl font-bold text-[var(--sb-text)] leading-snug text-center py-2">
              {session.question.question}
            </h2>

            {/* Reference-inspired 4 pastel-tinted answer cards with check circle */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
              {session.question.options.map((opt, idx) => {
                const isSelected = selectedOption === idx;
                const isLocked = Boolean(stepFeedback);
                const isCorrectOpt = isLocked && stepFeedback.feedback?.correct_index === idx;
                const isWrongPick = isLocked && isSelected && !stepFeedback.feedback?.is_correct;

                const pastelBases = [
                  "bg-sky-50/80 dark:bg-sky-950/25 border-sky-200/80 dark:border-sky-800/50",
                  "bg-amber-50/70 dark:bg-amber-950/20 border-amber-200/80 dark:border-amber-800/50",
                  "bg-violet-50/70 dark:bg-violet-950/25 border-violet-200/80 dark:border-violet-800/50",
                  "bg-emerald-50/70 dark:bg-emerald-950/20 border-emerald-200/80 dark:border-emerald-800/50",
                ];

                let tileStyle = `${pastelBases[idx % 4]} text-[var(--sb-text)] hover:border-[var(--sb-blue)]`;
                if (isCorrectOpt) {
                  tileStyle = "border-[var(--sb-green)] bg-[var(--sb-green)]/15 text-[var(--sb-text)] font-semibold ring-2 ring-[var(--sb-green)]/30";
                } else if (isWrongPick) {
                  tileStyle = "border-red-500 bg-red-500/10 text-[var(--sb-text)]";
                } else if (isSelected) {
                  tileStyle = "border-[var(--sb-blue)] bg-[var(--sb-blue)]/15 text-[var(--sb-text)] font-semibold ring-2 ring-[var(--sb-blue)]/30";
                }

                return (
                  <button
                    key={idx}
                    type="button"
                    disabled={isLocked}
                    onClick={() => setSelectedOption(idx)}
                    className={`w-full text-left rounded-2xl border p-4 text-sm transition duration-150 flex flex-col justify-between gap-4 min-h-[108px] ${tileStyle}`}
                  >
                    <div className="flex items-start gap-2.5">
                      <span className="w-6 h-6 rounded-lg border border-[var(--sb-border)] bg-[var(--sb-surface)] flex items-center justify-center text-xs font-bold shrink-0">
                        {OPTION_LETTERS[idx]}
                      </span>
                      <span className="leading-snug">{opt}</span>
                    </div>
                    <div className="flex justify-end">
                      <span
                        className={`w-5 h-5 rounded-full border flex items-center justify-center text-[11px] ${
                          isCorrectOpt
                            ? "border-[var(--sb-green)] bg-[var(--sb-green)] text-white"
                            : isSelected
                            ? "border-[var(--sb-blue)] bg-[var(--sb-blue)] text-white"
                            : "border-[var(--sb-border)] bg-[var(--sb-surface)]"
                        }`}
                      >
                        {(isSelected || isCorrectOpt) && "✓"}
                      </span>
                    </div>
                  </button>
                );
              })}
            </div>

            {/* Self-paced inline explanation */}
            {stepFeedback && (
              <div
                className={`rounded-xl border p-4 text-sm flex items-start gap-3 ${
                  stepFeedback.feedback?.is_correct
                    ? "border-[var(--sb-green)]/60 bg-[var(--sb-green)]/10 text-[var(--sb-text)]"
                    : "border-[var(--sb-blue)]/50 bg-[var(--sb-bg)] text-[var(--sb-text)]"
                }`}
              >
                {stepFeedback.feedback?.is_correct ? (
                  <CheckCircle2 className="w-5 h-5 text-[var(--sb-green)] shrink-0 mt-0.5" />
                ) : (
                  <XCircle className="w-5 h-5 text-red-500 shrink-0 mt-0.5" />
                )}
                <div className="space-y-1">
                  <div className="font-bold">
                    {stepFeedback.feedback?.is_correct ? "Nice work!" : "Good try — here is why:"}
                  </div>
                  <p className="text-xs sm:text-sm text-[var(--sb-text-muted)]">{stepFeedback.feedback?.explanation}</p>
                </div>
              </div>
            )}

            {error && <p className="text-sm text-red-600 dark:text-red-400">{error}</p>}

            <div className="flex justify-end pt-1">
              {!stepFeedback ? (
                <Button onClick={checkAnswer} disabled={loading || selectedOption === null}>
                  {loading ? "Checking..." : "Check Answer"}
                </Button>
              ) : (
                <Button onClick={advanceQuestion}>
                  {stepFeedback.nextPayload?.completed ? "View Results" : "Next Question"}
                  <ArrowRight className="w-4 h-4 ml-1.5" />
                </Button>
              )}
            </div>
          </div>
        )}

        {/* Graphical Results Summary */}
        {result && (
          <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 sm:p-6 space-y-5">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[var(--sb-border)] pb-4">
              <div>
                <div className="inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]">
                  <Sparkles className="w-3.5 h-3.5" /> Assessment Summary
                </div>
                <h2 className="text-xl font-bold text-[var(--sb-text)] mt-0.5">{result.skill}</h2>
                <p className="text-xs text-[var(--sb-text-muted)] mt-1">{result.note}</p>
              </div>
              <div className="flex items-center gap-4 shrink-0">
                <div className="w-20 h-20 rounded-full border-4 border-[var(--sb-blue)] flex flex-col items-center justify-center bg-[var(--sb-bg)]">
                  <span className="text-lg font-extrabold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]">
                    {result.score_pct}%
                  </span>
                </div>
                <div className="text-xs text-[var(--sb-text-muted)]">
                  Estimated Level:{" "}
                  <strong className="text-[var(--sb-green-accessible)] dark:text-[var(--sb-green)]">{result.proficiency_label}</strong>
                </div>
              </div>
            </div>

            <div className="flex flex-wrap gap-2">
              <Button size="sm" variant="secondary" onClick={startAssessment}>
                <RotateCcw className="w-3.5 h-3.5 mr-1.5" /> Try Fresh Questions
              </Button>
            </div>

            {/* Difficulty breakdown bars */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              {diffBreakdown.map((b) => (
                <div key={b.diff} className="rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] p-3 space-y-1.5">
                  <div className="flex justify-between text-xs">
                    <span className="font-semibold capitalize text-[var(--sb-text)]">{b.diff}</span>
                    <span className="text-[var(--sb-text-muted)]">
                      {b.right}/{b.total} correct
                    </span>
                  </div>
                  <div className="h-2 w-full rounded-full bg-[var(--sb-surface)] overflow-hidden">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-[var(--sb-blue)] to-[var(--sb-green)]"
                      style={{ width: `${b.total ? b.pct : 0}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>

            {/* Adaptive path */}
            <div>
              <div className="text-xs font-semibold text-[var(--sb-text-muted)] mb-2">How difficulty adapted:</div>
              <div className="flex flex-wrap gap-1.5">
                {(result.difficulty_trajectory || []).map((d, idx) => (
                  <span
                    key={idx}
                    className="text-xs px-2.5 py-0.5 rounded-full border border-[var(--sb-border)] bg-[var(--sb-bg)] capitalize text-[var(--sb-text)]"
                  >
                    Q{idx + 1}: {d}
                  </span>
                ))}
              </div>
            </div>

            {/* Question review */}
            <div className="space-y-2.5">
              {(result.responses || []).map((r, i) => (
                <div key={r.question_id} className="rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] p-3 text-xs space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-[var(--sb-text)]">
                      Q{i + 1} ({r.difficulty}): {r.question}
                    </span>
                    <span className={r.is_correct ? "text-[var(--sb-green)] font-bold shrink-0" : "text-red-500 font-bold shrink-0"}>
                      {r.is_correct ? "Correct" : "Incorrect"}
                    </span>
                  </div>
                  <p className="text-[var(--sb-text-muted)]">{r.explanation}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Assessed skills summary & attempt history */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-3">
            <h3 className="font-bold text-[var(--sb-text)]">Assessment-Supported Skills</h3>
            {Object.keys(skillEvidence).length === 0 ? (
              <p className="text-sm text-[var(--sb-text-muted)]">Complete an assessment (5+ questions) to add verified skill evidence.</p>
            ) : (
              <div className="space-y-2">
                {Object.entries(skillEvidence).map(([sk, ev]) => (
                  <div key={sk} className="flex items-center justify-between rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] px-3 py-2">
                    <span className="font-medium text-sm text-[var(--sb-text)]">{sk}</span>
                    <StatusBadge status="verified">
                      {ev.proficiency_label} ({ev.score_pct}%)
                    </StatusBadge>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-3">
            <h3 className="font-bold text-[var(--sb-text)] flex items-center gap-2">
              <History className="w-4 h-4 text-[var(--sb-blue)]" /> Attempt History
            </h3>
            {history.length === 0 ? (
              <p className="text-sm text-[var(--sb-text-muted)]">Your completed attempts will appear here.</p>
            ) : (
              <div className="space-y-2">
                {history.slice(0, 8).map((h) => (
                  <div key={h.id} className="flex items-center justify-between rounded-xl border border-[var(--sb-border)] bg-[var(--sb-bg)] px-3 py-2 text-xs">
                    <div>
                      <span className="font-semibold text-[var(--sb-text)]">{h.skill}</span>
                      <span className="ml-2 text-[var(--sb-text-muted)] capitalize">{h.status.replace("_", " ")}</span>
                    </div>
                    <span className="font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]">
                      {h.score_pct !== null && h.score_pct !== undefined ? `${h.score_pct}% (${h.proficiency_label})` : "In progress"}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </AppShell>
  );
}
