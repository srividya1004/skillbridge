export default function BrandLogo({ size = "md", onDark = false, className = "" }) {
  const heights = {
    sm: "h-9 sm:h-10",
    md: "h-11 sm:h-12",
    lg: "h-14 sm:h-16",
  };

  const darkVisibilityFilter = onDark
    ? "[filter:drop-shadow(0_0_2px_rgba(255,255,255,0.98))_drop-shadow(0_0_12px_rgba(245,248,252,0.85))]"
    : "dark:[filter:drop-shadow(0_0_2px_rgba(255,255,255,0.98))_drop-shadow(0_0_12px_rgba(245,248,252,0.85))]";

  return (
    <img
      src="/brand/SkillBridge Gradient Arch Logo.png"
      alt="SkillBridge — Connecting Talent to Tomorrow"
      width={1774}
      height={887}
      className={`${heights[size] || heights.md} w-auto shrink-0 object-contain select-none ${darkVisibilityFilter} ${className}`}
    />
  );
}
