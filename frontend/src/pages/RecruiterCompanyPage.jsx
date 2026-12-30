import { useEffect, useState } from "react";
import { Building2, CheckCircle2 } from "lucide-react";
import AppShell from "../layouts/AppShell";
import BackButton from "../components/BackButton";
import Button from "../components/Button";
import Card from "../components/Card";
import FormField, { inputClassName } from "../components/FormField";
import { StatusBadge } from "../components/Status";
import { apiRequest } from "../services/apiClient";

export default function RecruiterCompanyPage() {
  const [companyName, setCompanyName] = useState("");
  const [companyWebsite, setCompanyWebsite] = useState("");
  const [industry, setIndustry] = useState("");
  const [description, setDescription] = useState("");
  const [status, setStatus] = useState("pending");
  const [correctionReason, setCorrectionReason] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    apiRequest("/recruiter/company")
      .then((d) => {
        setCompanyName(d.company_name || "");
        setCompanyWebsite(d.company_website || "");
        setIndustry(d.industry || "");
        setDescription(d.description || "");
        setStatus(d.verification_status || "pending");
        setCorrectionReason(d.correction_reason || "");
      })
      .catch((err) => setError(err.message || "Could not load company profile."))
      .finally(() => setLoading(false));
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    setMessage("");
    try {
      const updated = await apiRequest("/recruiter/company", {
        method: "PATCH",
        body: { company_name: companyName, company_website: companyWebsite, industry, description },
      });
      setStatus(updated.verification_status);
      setCorrectionReason("");
      setMessage("Company profile saved.");
    } catch (err) {
      setError(err.message || "Failed to update company profile.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <AppShell>
      <div className="mx-auto max-w-3xl space-y-6">
        <div>
          <BackButton fallbackTo="/recruiter" label="Back to Dashboard" />
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h1 className="text-2xl font-bold text-[var(--sb-text)] flex items-center gap-2">
                <Building2 className="w-6 h-6 text-[var(--sb-blue)]" /> Company Profile &amp; Verification
              </h1>
              <p className="text-sm text-[var(--sb-text-muted)] mt-1">
                Verified recruiters can publish jobs and discover opted-in candidates.
              </p>
            </div>
            <StatusBadge tone={status === "approved" ? "success" : status === "rejected" ? "danger" : "warning"}>
              {status.replace("_", " ").toUpperCase()}
            </StatusBadge>
          </div>
        </div>

        {correctionReason && (
          <div className="rounded-xl border border-[var(--sb-border)] border-l-4 border-l-amber-500 bg-[var(--sb-surface)] p-4 text-xs sm:text-sm text-[var(--sb-text)]">
            <strong>Reviewer Note:</strong> {correctionReason} — Update your company details below and save to resubmit for review.
          </div>
        )}

        {loading ? (
          <Card><p className="text-sm text-[var(--sb-text-muted)]">Loading...</p></Card>
        ) : (
          <form onSubmit={handleSave} className="space-y-4">
            <Card className="space-y-4">
              <FormField id="cName" label="Company Name" required>
                <input id="cName" className={inputClassName} value={companyName} onChange={(e) => setCompanyName(e.target.value)} required />
              </FormField>
              <div className="grid sm:grid-cols-2 gap-4">
                <FormField id="cWeb" label="Official Website">
                  <input id="cWeb" className={inputClassName} value={companyWebsite} onChange={(e) => setCompanyWebsite(e.target.value)} placeholder="https://company.com" />
                </FormField>
                <FormField id="cInd" label="Industry">
                  <input id="cInd" className={inputClassName} value={industry} onChange={(e) => setIndustry(e.target.value)} placeholder="Software & IT, Finance..." />
                </FormField>
              </div>
              <FormField id="cDesc" label="Company Overview">
                <textarea id="cDesc" rows={4} className={inputClassName} value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Brief overview of your organization..." />
              </FormField>
              {error && <p className="text-sm text-red-500">{error}</p>}
              {message && (
                <p className="text-sm text-[var(--sb-green)] flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4" /> {message}
                </p>
              )}
              <Button type="submit" disabled={saving}>
                {saving ? "Saving..." : status === "rejected" || status === "correction_requested" ? "Save & Resubmit for Approval" : "Save Company Profile"}
              </Button>
            </Card>
          </form>
        )}
      </div>
    </AppShell>
  );
}
