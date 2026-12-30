export default function AudioWaveform({ levels = [], active = false }) {
  const bars = levels.length > 0 ? levels : Array(12).fill(0.2);

  return (
    <div
      className="flex h-6 items-center gap-0.5 px-1"
      aria-hidden="true"
    >
      {bars.map((lvl, idx) => {
        const pct = active ? Math.max(20, Math.min(100, Math.round(lvl * 100))) : 22;
        return (
          <span
            key={idx}
            className="w-1 rounded-full bg-gradient-to-t from-[#087DB4] via-[#00A9C5] to-[#10B981] transition-[height] duration-75"
            style={{ height: `${pct}%` }}
          />
        );
      })}
    </div>
  );
}
