import { useEffect, useState } from "react";
import { Plus, Target } from "lucide-react";
import AppShell from "../layouts/AppShell";
import BackButton from "../components/BackButton";
import Button from "../components/Button";
import { inputClassName } from "../components/FormField";
import { apiRequest } from "../services/apiClient";

export default function AdminCatalogPage() {
  const [roles, setRoles] = useState([]);
  const [audit, setAudit] = useState([]);
  const [roleForm, setRoleForm] = useState({ role_name: "", industry: "Software & IT", required_skills: "" });
  const [qForm, setQForm] = useState({ skill: "", difficulty: "medium", question: "", opt0: "", opt1: "", opt2: "", opt3: "", correct_index: 0, explanation: "" });
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const load = () => {
    Promise.all([
      apiRequest("/admin/catalog/roles").catch(() => ({ items: [] })),
      apiRequest("/admin/audit").catch(() => ({ items: [] })),
    ]).then(([r, a]) => {
      setRoles(r.items || []);
      setAudit(a.items || []);
    });
  };

  useEffect(() => {
    load();
  }, []);

  const addRole = async (e) => {
    e.preventDefault();
    setError("");
    setMessage("");
    try {
      await apiRequest("/admin/catalog/roles", {
        method: "POST",
        body: {
          role_name: roleForm.role_name,
          industry: roleForm.industry,
          required_skills: roleForm.required_skills.split(",").map((s) => s.trim()).filter(Boolean),
        },
      });
      setRoleForm({ role_name: "", industry: "Software & IT", required_skills: "" });
      setMessage("Role saved directly to MongoDB catalog.");
      load();
    } catch (err) {
      setError(err.message || "Could not save role.");
    }
  };

  const addQuestion = async (e) => {
    e.preventDefault();
    setError("");
    setMessage("");
    try {
      await apiRequest("/admin/catalog/questions", {
        method: "POST",
        body: {
          skill: qForm.skill,
          difficulty: qForm.difficulty,
          question: qForm.question,
          options: [qForm.opt0, qForm.opt1, qForm.opt2, qForm.opt3],
          correct_index: Number(qForm.correct_index),
          explanation: qForm.explanation,
        },
      });
      setQForm({ skill: "", difficulty: "medium", question: "", opt0: "", opt1: "", opt2: "", opt3: "", correct_index: 0, explanation: "" });
      setMessage("Validated assessment question added to MongoDB catalog.");
      load();
    } catch (err) {
      setError(err.message || "Could not add question.");
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <BackButton fallbackTo="/admin" label="Back to Overview" />
          <div className="sb-glass rounded-2xl border border-[var(--sb-border)] p-5 sm:p-6">
            <div className="inline-flex items-center gap-2 text-xs font-semibold text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)] mb-1">
              <Target className="w-4 h-4" /> Expandable Catalog &amp; Audit Logs
            </div>
            <h1 className="text-2xl sm:text-3xl font-bold text-[var(--sb-text)]">Skills, Roles &amp; Question Bank</h1>
            <p className="text-sm text-[var(--sb-text-muted)] mt-1">
              Add new career roles or assessment questions directly to MongoDB—changes reflect across Skill Gaps, Roadmaps, and Assessments without code edits.
            </p>
          </div>
        </div>

        {error && <p className="text-sm text-red-600 dark:text-red-400">{error}</p>}
        {message && <p className="text-sm text-[var(--sb-green)]">{message}</p>}

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <form onSubmit={addRole} className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-3">
            <h2 className="font-bold text-sm text-[var(--sb-text)]">Add / Update Career Role ({roles.length} active)</h2>
            <input required className={inputClassName} placeholder="Role name (e.g., Cloud DevOps Engineer)" value={roleForm.role_name} onChange={(e) => setRoleForm({ ...roleForm, role_name: e.target.value })} />
            <input className={inputClassName} placeholder="Industry" value={roleForm.industry} onChange={(e) => setRoleForm({ ...roleForm, industry: e.target.value })} />
            <input required className={inputClassName} placeholder="Required skills (comma-separated)" value={roleForm.required_skills} onChange={(e) => setRoleForm({ ...roleForm, required_skills: e.target.value })} />
            <Button type="submit" size="sm"><Plus className="w-3.5 h-3.5 mr-1" /> Save Role</Button>
          </form>

          <form onSubmit={addQuestion} className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-3">
            <h2 className="font-bold text-sm text-[var(--sb-text)]">Add Assessment Question</h2>
            <div className="grid grid-cols-2 gap-2">
              <input required className={inputClassName} placeholder="Skill (e.g., Java, Docker)" value={qForm.skill} onChange={(e) => setQForm({ ...qForm, skill: e.target.value })} />
              <select className={inputClassName} value={qForm.difficulty} onChange={(e) => setQForm({ ...qForm, difficulty: e.target.value })}>
                <option value="easy">Easy</option>
                <option value="medium">Medium</option>
                <option value="hard">Hard</option>
              </select>
            </div>
            <input required className={inputClassName} placeholder="Question text" value={qForm.question} onChange={(e) => setQForm({ ...qForm, question: e.target.value })} />
            <div className="grid grid-cols-2 gap-2">
              <input required className={inputClassName} placeholder="Option A" value={qForm.opt0} onChange={(e) => setQForm({ ...qForm, opt0: e.target.value })} />
              <input required className={inputClassName} placeholder="Option B" value={qForm.opt1} onChange={(e) => setQForm({ ...qForm, opt1: e.target.value })} />
              <input required className={inputClassName} placeholder="Option C" value={qForm.opt2} onChange={(e) => setQForm({ ...qForm, opt2: e.target.value })} />
              <input required className={inputClassName} placeholder="Option D" value={qForm.opt3} onChange={(e) => setQForm({ ...qForm, opt3: e.target.value })} />
            </div>
            <div className="grid grid-cols-3 gap-2">
              <select className={inputClassName} value={qForm.correct_index} onChange={(e) => setQForm({ ...qForm, correct_index: e.target.value })}>
                <option value={0}>Correct: A</option>
                <option value={1}>Correct: B</option>
                <option value={2}>Correct: C</option>
                <option value={3}>Correct: D</option>
              </select>
              <input className={`${inputClassName} col-span-2`} placeholder="Explanation" value={qForm.explanation} onChange={(e) => setQForm({ ...qForm, explanation: e.target.value })} />
            </div>
            <Button type="submit" size="sm"><Plus className="w-3.5 h-3.5 mr-1" /> Add Question</Button>
          </form>
        </div>

        <div className="rounded-2xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-5 space-y-3">
          <h2 className="font-bold text-sm text-[var(--sb-text)]">Recent Audit Logs</h2>
          {audit.length === 0 ? (
            <p className="text-xs text-[var(--sb-text-muted)]">No audit logs recorded yet.</p>
          ) : (
            <div className="space-y-1.5 max-h-64 overflow-y-auto">
              {audit.slice(0, 15).map((a) => (
                <div key={a.id} className="text-xs rounded-lg border border-[var(--sb-border)] bg-[var(--sb-bg)] px-3 py-2 flex justify-between gap-2">
                  <span><strong>{a.operation}</strong> ({a.role}) → {a.target_id || "system"}</span>
                  <span className="text-[var(--sb-text-muted)]">{a.outcome}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}
