import { cn } from "cn";

/**
 * Days left as a ring that empties towards the deadline: the number is the message, the ring
 * says how much of the window is gone. Calendar arithmetic only.
 */
export function CountdownRing({
  daysLeft,
  totalDays,
  label,
  className,
}: {
  daysLeft: number;
  totalDays: number;
  /** The whole sentence for screen readers and the caption, e.g. "2 days left". */
  label: string;
  className?: string;
}) {
  const r = 20;
  const circumference = 2 * Math.PI * r;
  const fraction = totalDays > 0 ? Math.max(0, Math.min(1, daysLeft / totalDays)) : 0;
  const urgent = daysLeft <= 1;
  return (
    <div className={cn("flex flex-col items-center", className)} role="img" aria-label={label}>
      <svg viewBox="0 0 48 48" className="size-16" aria-hidden="true">
        <circle cx="24" cy="24" r={r} fill="none" stroke="currentColor" strokeWidth="4" className="text-ink/10" />
        <circle
          cx="24"
          cy="24"
          r={r}
          fill="none"
          stroke="currentColor"
          strokeWidth="4"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={circumference * (1 - fraction)}
          transform="rotate(-90 24 24)"
          className={cn("ring-drain", urgent ? "text-red-ink" : "text-brass")}
        />
        <text x="24" y="24" textAnchor="middle" dominantBaseline="central" className="figures fill-ink text-[17px]">
          {daysLeft}
        </text>
      </svg>
      <span aria-hidden="true" className={cn("mt-0.5 text-center text-xs font-medium", urgent ? "text-red-ink" : "text-ink-soft")}>
        {label}
      </span>
    </div>
  );
}
