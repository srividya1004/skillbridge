import { ArrowLeft } from "lucide-react";
import { useNavigate } from "react-router-dom";

/**
 * Contextual Back navigation button that uses browser history when safe,
 * falls back to a known route on direct entry, and optionally guards unsaved work.
 */
export default function BackButton({ fallbackTo = "/seeker", label = "Back", confirmMessage = "" }) {
  const navigate = useNavigate();

  const handleBack = () => {
    if (confirmMessage && !window.confirm(confirmMessage)) {
      return;
    }
    if (window.history.state && typeof window.history.state.idx === "number" && window.history.state.idx > 0) {
      navigate(-1);
    } else {
      navigate(fallbackTo);
    }
  };

  return (
    <button
      type="button"
      onClick={handleBack}
      className="inline-flex items-center gap-1.5 text-xs sm:text-sm font-semibold text-[var(--sb-text-muted)] hover:text-[var(--sb-blue-accessible)] dark:hover:text-[var(--sb-cyan)] transition mb-2"
    >
      <ArrowLeft className="w-4 h-4" />
      <span>{label}</span>
    </button>
  );
}
