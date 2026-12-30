import { useEffect, useId, useRef, useState } from "react";
import { ChevronDown, X } from "lucide-react";
import { inputClassName } from "./FormField";

/**
 * Accessible searchable combobox that reopens all suggestions even when a value is already selected,
 * supports custom input, clearing, keyboard navigation, and mobile touch.
 */
export default function SearchableCombobox({
  value,
  onChange,
  options = [],
  placeholder = "Select or type...",
  ariaLabel,
  leadingIcon: LeadingIcon = null,
}) {
  const [open, setOpen] = useState(false);
  const [showAllOnOpen, setShowAllOnOpen] = useState(false);
  const [activeIndex, setActiveIndex] = useState(-1);
  const containerRef = useRef(null);
  const listboxId = useId();

  useEffect(() => {
    function handleOutside(e) {
      if (containerRef.current && !containerRef.current.contains(e.target)) {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", handleOutside);
    return () => document.removeEventListener("mousedown", handleOutside);
  }, []);

  const query = (value || "").trim().toLowerCase();
  const filteredOptions =
    showAllOnOpen || !query
      ? options
      : options.filter((opt) => opt.toLowerCase().includes(query));

  const selectOption = (opt) => {
    onChange(opt);
    setOpen(false);
    setActiveIndex(-1);
  };

  const handleKeyDown = (e) => {
    if (!open && (e.key === "ArrowDown" || e.key === "ArrowUp")) {
      setOpen(true);
      setShowAllOnOpen(true);
      return;
    }
    if (!open) return;
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setActiveIndex((prev) => Math.min(filteredOptions.length - 1, prev + 1));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActiveIndex((prev) => Math.max(0, prev - 1));
    } else if (e.key === "Enter" && activeIndex >= 0 && filteredOptions[activeIndex]) {
      e.preventDefault();
      selectOption(filteredOptions[activeIndex]);
    } else if (e.key === "Escape") {
      setOpen(false);
    }
  };

  return (
    <div ref={containerRef} className="relative">
      <div className="relative flex items-center">
        {LeadingIcon && (
          <LeadingIcon className="pointer-events-none absolute left-3 h-4 w-4 text-[var(--sb-text-muted)]" />
        )}
        <input
          type="text"
          role="combobox"
          aria-expanded={open}
          aria-controls={listboxId}
          aria-autocomplete="list"
          aria-label={ariaLabel || placeholder}
          value={value}
          placeholder={placeholder}
          onFocus={() => {
            setOpen(true);
            setShowAllOnOpen(true);
          }}
          onClick={() => {
            setOpen(true);
            setShowAllOnOpen(true);
          }}
          onChange={(e) => {
            onChange(e.target.value);
            setOpen(true);
            setShowAllOnOpen(false);
            setActiveIndex(-1);
          }}
          onKeyDown={handleKeyDown}
          className={`${inputClassName} ${LeadingIcon ? "pl-9" : ""} pr-14`}
        />
        <div className="absolute right-2 flex items-center gap-0.5">
          {value && (
            <button
              type="button"
              onClick={() => {
                onChange("");
                setOpen(true);
                setShowAllOnOpen(true);
              }}
              aria-label={`Clear ${ariaLabel || placeholder}`}
              className="rounded-md p-1 text-[var(--sb-text-muted)] hover:text-rose-500"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          )}
          <button
            type="button"
            onClick={() => {
              setOpen((prev) => !prev);
              setShowAllOnOpen(true);
            }}
            aria-label={`Toggle ${ariaLabel || placeholder} options`}
            className="rounded-md p-1 text-[var(--sb-text-muted)] hover:text-[var(--sb-text)]"
          >
            <ChevronDown className={`h-4 w-4 sb-transition ${open ? "rotate-180" : ""}`} />
          </button>
        </div>
      </div>

      {open && filteredOptions.length > 0 && (
        <ul
          id={listboxId}
          role="listbox"
          className="sb-surface absolute z-40 mt-1.5 max-h-56 w-full overflow-y-auto rounded-xl p-1.5 text-sm shadow-lg"
        >
          {filteredOptions.map((opt, idx) => (
            <li
              key={opt}
              role="option"
              aria-selected={opt.toLowerCase() === query}
              onMouseDown={(e) => {
                e.preventDefault();
                selectOption(opt);
              }}
              className={`cursor-pointer rounded-lg px-3 py-2 text-xs font-medium sb-transition ${
                idx === activeIndex || opt.toLowerCase() === query
                  ? "bg-[var(--sb-blue)]/15 text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]"
                  : "text-[var(--sb-text)] hover:bg-[var(--sb-surface-subtle)]"
              }`}
            >
              {opt}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
