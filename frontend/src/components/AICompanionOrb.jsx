import { useId } from "react";

export default function AICompanionOrb({ state = "idle", size = "md", className = "" }) {
  const uid = useId().replace(/:/g, "");
  const dims =
    size === "lg" ? "h-16 w-16" : size === "sm" ? "h-10 w-10" : "h-13 w-13";

  const stateClass =
    state === "listening"
      ? "sb-orb-listening"
      : state === "thinking"
      ? "sb-orb-thinking"
      : state === "speaking"
      ? "sb-orb-speaking"
      : "sb-orb-idle";

  const haloColor =
    state === "listening"
      ? "from-[#00A9C5]/55 via-[#10B981]/45 to-[#087DB4]/45"
      : state === "thinking"
      ? "from-[#087DB4]/50 via-[#00A9C5]/45 to-[#B6D934]/35"
      : state === "speaking"
      ? "from-[#10B981]/55 via-[#38BDF8]/55 to-[#087DB4]/45"
      : "from-[#087DB4]/35 via-[#00A9C5]/30 to-[#10B981]/25";

  return (
    <div
      className={`relative inline-flex items-center justify-center select-none ${dims} ${stateClass} ${className}`}
      aria-hidden="true"
    >
      {/* Radiant aura halo */}
      <span className={`sb-orb-halo absolute -inset-1 rounded-full bg-gradient-to-tr ${haloColor} blur-md transition-colors duration-300`} />

      {/* Listening / Speaking pulse ring */}
      {(state === "listening" || state === "speaking") && (
        <span
          className={`absolute -inset-1.5 rounded-full border ${
            state === "speaking" ? "border-[#10B981]/60" : "border-[#00A9C5]/60"
          } animate-ping`}
        />
      )}

      <svg
        viewBox="0 0 96 96"
        className="relative h-full w-full overflow-visible drop-shadow-[0_6px_16px_rgba(8,125,180,0.42)]"
        fill="none"
      >
        <defs>
          <radialGradient id={`${uid}-core`} cx="36%" cy="30%" r="70%">
            <stop offset="0%" stopColor="#F0FDFF" />
            <stop offset="32%" stopColor="#38BDF8" />
            <stop offset="72%" stopColor="#087DB4" />
            <stop offset="100%" stopColor="#063B65" />
          </radialGradient>
          <linearGradient id={`${uid}-prism`} x1="50%" y1="0%" x2="50%" y2="100%">
            <stop offset="0%" stopColor="#E0F7FA" stopOpacity="0.52" />
            <stop offset="55%" stopColor="#00A9C5" stopOpacity="0.16" />
            <stop offset="100%" stopColor="#063B65" stopOpacity="0.32" />
          </linearGradient>
          <linearGradient id={`${uid}-wingL`} x1="0%" y1="10%" x2="100%" y2="90%">
            <stop offset="0%" stopColor="#E0F7FA" stopOpacity="0.88" />
            <stop offset="55%" stopColor="#00A9C5" stopOpacity="0.52" />
            <stop offset="100%" stopColor="#087DB4" stopOpacity="0.2" />
          </linearGradient>
          <linearGradient id={`${uid}-wingR`} x1="100%" y1="10%" x2="0%" y2="90%">
            <stop offset="0%" stopColor="#E0F7FA" stopOpacity="0.88" />
            <stop offset="55%" stopColor="#10B981" stopOpacity="0.46" />
            <stop offset="100%" stopColor="#00A9C5" stopOpacity="0.2" />
          </linearGradient>
        </defs>

        {/* Translucent crystalline prism frame */}
        <polygon
          points="48,12 82,72 14,72"
          fill={`url(#${uid}-prism)`}
          stroke="rgba(224,247,250,0.65)"
          strokeWidth="1.1"
          strokeLinejoin="round"
        />

        {/* Layered left angel-inspired translucent wing */}
        <g className="sb-wing-left origin-[36px_48px]">
          <path
            d="M36 46 C18 22, 2 20, 6 37 C9 47, 22 51, 35 49 Z"
            fill={`url(#${uid}-wingL)`}
            stroke="rgba(255,255,255,0.6)"
            strokeWidth="0.8"
          />
          <path
            d="M35 50 C20 38, 9 41, 13 51 C16 58, 26 57, 36 53 Z"
            fill={`url(#${uid}-wingL)`}
            opacity="0.78"
          />
        </g>

        {/* Layered right angel-inspired translucent wing */}
        <g className="sb-wing-right origin-[60px_48px]">
          <path
            d="M60 46 C78 22, 94 20, 90 37 C87 47, 74 51, 61 49 Z"
            fill={`url(#${uid}-wingR)`}
            stroke="rgba(255,255,255,0.6)"
            strokeWidth="0.8"
          />
          <path
            d="M61 50 C76 38, 87 41, 83 51 C80 58, 70 57, 60 53 Z"
            fill={`url(#${uid}-wingR)`}
            opacity="0.78"
          />
        </g>

        {/* Glowing 3D sapphire-cyan orb core */}
        <circle cx="48" cy="49" r="16.5" fill={`url(#${uid}-core)`} stroke="rgba(224,247,250,0.65)" strokeWidth="0.9" />
        <ellipse cx="42" cy="42" rx="5.8" ry="3.2" fill="rgba(255,255,255,0.58)" transform="rotate(-26 42 42)" />

        {/* Expressive companion eyes synchronized with state */}
        {state === "speaking" ? (
          <>
            <path d="M40.5 49 Q42.5 46.5 44.5 49" stroke="#F0FDFF" strokeWidth="1.6" strokeLinecap="round" />
            <path d="M51.5 49 Q53.5 46.5 55.5 49" stroke="#F0FDFF" strokeWidth="1.6" strokeLinecap="round" />
            <path d="M45.5 54 Q48 56.5 50.5 54" stroke="#E0F7FA" strokeWidth="1.3" strokeLinecap="round" />
          </>
        ) : state === "listening" ? (
          <>
            <circle cx="42.5" cy="49" r="2.1" fill="#F0FDFF" />
            <circle cx="53.5" cy="49" r="2.1" fill="#F0FDFF" />
            <circle cx="48" cy="54.5" r="1.2" fill="#E0F7FA" opacity="0.85" />
          </>
        ) : state === "thinking" ? (
          <>
            <circle cx="42.5" cy="47.5" r="1.6" fill="#F0FDFF" />
            <circle cx="53.5" cy="47.5" r="1.6" fill="#F0FDFF" />
            <line x1="45.5" y1="54.5" x2="50.5" y2="54.5" stroke="#E0F7FA" strokeWidth="1.2" strokeLinecap="round" opacity="0.8" />
          </>
        ) : (
          <>
            <circle cx="42.5" cy="49" r="1.6" fill="#F0FDFF" opacity="0.92" />
            <circle cx="53.5" cy="49" r="1.6" fill="#F0FDFF" opacity="0.92" />
            <path d="M45.8 53.8 Q48 55.5 50.2 53.8" stroke="#E0F7FA" strokeWidth="1.1" strokeLinecap="round" opacity="0.85" />
          </>
        )}

        {/* Subtle luminous particle motes */}
        <circle cx="24" cy="22" r="1.6" fill="#E0F7FA" className="sb-orb-sparkle-1" />
        <circle cx="74" cy="20" r="1.4" fill="#38BDF8" className="sb-orb-sparkle-2" />
        <circle cx="78" cy="64" r="1.3" fill="#10B981" className="sb-orb-sparkle-1" />
        <circle cx="18" cy="62" r="1.3" fill="#00A9C5" className="sb-orb-sparkle-2" />
      </svg>
    </div>
  );
}
