import { motion } from "motion/react";

export default function AtsGauge({ score = 0 }) {
  const clamped = Math.max(0, Math.min(100, Number(score) || 0));
  const ratio = clamped / 100;

  const strokeColor =
    clamped >= 75 ? "#10B981" : clamped >= 50 ? "#087DB4" : "#F59E0B";
  const tierLabel =
    clamped >= 75 ? "Strong Alignment" : clamped >= 50 ? "Moderate Alignment" : "Needs Improvement";

  return (
    <div className="flex flex-col items-center justify-center">
      <div className="relative h-32 w-56">
        <svg viewBox="0 0 220 120" className="h-full w-full" role="img" aria-label={`ATS score ${clamped} out of 100`}>
          {/* Background track */}
          <path
            d="M 20 105 A 90 90 0 0 1 200 105"
            fill="none"
            stroke="var(--sb-border)"
            strokeWidth="16"
            strokeLinecap="round"
          />
          {/* Animated score arc */}
          <motion.path
            d="M 20 105 A 90 90 0 0 1 200 105"
            fill="none"
            stroke={strokeColor}
            strokeWidth="16"
            strokeLinecap="round"
            initial={{ pathLength: 0 }}
            animate={{ pathLength: ratio }}
            transition={{ duration: 0.75, ease: "easeOut" }}
          />
        </svg>
        <div className="absolute inset-x-0 bottom-1 flex flex-col items-center">
          <span className="font-heading text-3xl font-extrabold text-[var(--sb-text)]">
            {clamped.toFixed(1)}
          </span>
          <span className="text-xs font-medium text-[var(--sb-text-muted)]">out of 100</span>
        </div>
      </div>
      <span
        className="mt-1 text-xs font-semibold"
        style={{ color: strokeColor }}
      >
        {tierLabel}
      </span>
    </div>
  );
}
