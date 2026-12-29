export default function BrandLogo({ size = "md", className = "" }) {
  const heights = {
    sm: "h-8",
    md: "h-10",
    lg: "h-14",
  };

  return (
    <span
      className={`inline-flex items-center rounded-xl bg-white px-2.5 py-1 shadow-sm ring-1 ring-slate-200/80 ${className}`}
    >
      <img
        src="/brand/SkillBridge Gradient Arch Logo.png"
        alt="SkillBridge — Connecting Talent to Tomorrow"
        className={`${heights[size] || heights.md} w-auto object-contain select-none`}
      />
    </span>
  );
}
