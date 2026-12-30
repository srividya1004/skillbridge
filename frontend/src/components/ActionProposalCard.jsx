import { CheckCircle2, ShieldAlert, XCircle } from "lucide-react";

export default function ActionProposalCard({
  proposal,
  busy = false,
  onConfirm,
  onCancel,
}) {
  if (!proposal) return null;
  const status = proposal.status || "pending";
  const isPending = status === "pending";

  return (
    <div className="mt-2.5 rounded-xl border border-[#087DB4]/30 bg-[var(--sb-surface)] p-3 text-xs shadow-sm">
      <div className="flex items-start gap-2">
        <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-[#087DB4]" />
        <div className="min-w-0 flex-1">
          <div className="font-semibold text-[var(--sb-text)]">
            Confirmation required
          </div>
          <p className="mt-0.5 text-[var(--sb-text-muted)]">
            {proposal.preview_summary}
          </p>
        </div>
      </div>

      {isPending ? (
        <div className="mt-2.5 flex flex-wrap gap-2">
          <button
            type="button"
            disabled={busy}
            onClick={() => onConfirm?.(proposal.nonce)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-[#06628E] px-3 py-1.5 font-medium text-white transition hover:bg-[#063B65] disabled:opacity-50"
          >
            <CheckCircle2 className="h-3.5 w-3.5" />
            Confirm
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => onCancel?.(proposal.nonce)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--sb-border)] bg-[var(--sb-surface-subtle)] px-3 py-1.5 font-medium text-[var(--sb-text)] transition hover:opacity-85 disabled:opacity-50"
          >
            <XCircle className="h-3.5 w-3.5" />
            Cancel
          </button>
        </div>
      ) : (
        <div className="mt-2 inline-flex items-center gap-1.5 rounded-full bg-[var(--sb-surface-subtle)] px-2.5 py-0.5 text-[11px] font-medium text-[var(--sb-text-muted)]">
          {status === "executed" ? "Confirmed & completed" : status === "cancelled" ? "Cancelled" : status}
        </div>
      )}
    </div>
  );
}
