export default function Card({ children, className = "", glass = false }) {
  return (
    <div
      className={`rounded-2xl p-5 sm:p-6 ${glass ? "sb-glass" : "sb-surface"} ${className}`}
    >
      {children}
    </div>
  );
}
