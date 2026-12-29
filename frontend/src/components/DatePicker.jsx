import { useEffect, useRef, useState } from "react";
import { DayPicker } from "react-day-picker";
import { format, isValid, parseISO } from "date-fns";
import { Calendar as CalendarIcon, X } from "lucide-react";
import "react-day-picker/style.css";

/**
 * Brand-styled accessible DatePicker with direct month/year dropdown navigation,
 * keyboard support, and disabled invalid dates.
 */
export default function DatePicker({
  id,
  value,
  onChange,
  minDate,
  maxDate,
  placeholder = "Select date",
}) {
  const [open, setOpen] = useState(false);
  const containerRef = useRef(null);

  const selectedDate = value ? parseISO(value) : undefined;
  const validSelected = selectedDate && isValid(selectedDate) ? selectedDate : undefined;

  useEffect(() => {
    function handleOutside(e) {
      if (containerRef.current && !containerRef.current.contains(e.target)) {
        setOpen(false);
      }
    }
    function handleEscape(e) {
      if (e.key === "Escape") setOpen(false);
    }
    document.addEventListener("mousedown", handleOutside);
    document.addEventListener("keydown", handleEscape);
    return () => {
      document.removeEventListener("mousedown", handleOutside);
      document.removeEventListener("keydown", handleEscape);
    };
  }, []);

  const disabledRules = [];
  if (minDate) disabledRules.push({ before: minDate });
  if (maxDate) disabledRules.push({ after: maxDate });

  return (
    <div className="relative" ref={containerRef}>
      <div className="flex items-center gap-2">
        <button
          id={id}
          type="button"
          onClick={() => setOpen((prev) => !prev)}
          aria-expanded={open}
          aria-haspopup="dialog"
          className="sb-transition flex w-full items-center justify-between rounded-xl border border-[var(--sb-border)] bg-[var(--sb-surface)] px-3.5 py-2.5 text-left text-sm text-[var(--sb-text)] hover:border-[var(--sb-blue)] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--sb-blue)]"
        >
          <span className={validSelected ? "" : "text-[var(--sb-text-muted)]"}>
            {validSelected ? format(validSelected, "dd MMM yyyy") : placeholder}
          </span>
          <CalendarIcon className="h-4 w-4 text-[var(--sb-blue)]" />
        </button>
        {validSelected && (
          <button
            type="button"
            onClick={() => onChange("")}
            aria-label="Clear date"
            className="sb-transition rounded-xl border border-[var(--sb-border)] bg-[var(--sb-surface)] p-2.5 text-[var(--sb-text-muted)] hover:text-rose-500"
          >
            <X className="h-4 w-4" />
          </button>
        )}
      </div>

      {open && (
        <div
          role="dialog"
          aria-label="Choose date"
          className="sb-surface absolute z-40 mt-2 rounded-2xl p-3"
        >
          <DayPicker
            mode="single"
            className="sb-rdp"
            captionLayout="dropdown"
            startMonth={new Date(2020, 0)}
            endMonth={new Date(2032, 11)}
            selected={validSelected}
            disabled={disabledRules}
            onSelect={(day) => {
              if (day) {
                onChange(format(day, "yyyy-MM-dd"));
                setOpen(false);
              }
            }}
          />
        </div>
      )}
    </div>
  );
}
