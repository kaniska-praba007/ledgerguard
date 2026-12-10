import type { Money } from "@/lib/story/types";
import { cn } from "cn";
import { Figure } from "./Figure";

/**
 * Two futures as bars sized by amount, so ₹22,600 against ₹31,600 reads before any digit does.
 * Widths are display only.
 */
export function CompareBars({
  rows,
  className,
}: {
  rows: { id: string; label: string; amount: Money; tone: "good" | "plain" }[];
  className?: string;
}) {
  const max = Math.max(...rows.map((r) => Number(r.amount)));
  return (
    <div className={cn("space-y-2.5", className)}>
      {rows.map((r) => (
        <div key={r.id}>
          <div className="flex items-baseline justify-between gap-3">
            <span className={cn("text-sm", r.tone === "good" ? "text-settled" : "text-ink-soft")}>{r.label}</span>
            <Figure id={`bar-${r.id}`} value={r.amount} className={cn("text-2xl", r.tone === "good" ? "text-settled" : "text-ink")} />
          </div>
          <div className="mt-1 h-3 rounded-full bg-ink/8" aria-hidden="true">
            <div
              className={cn("bar-grow h-full rounded-full", r.tone === "good" ? "bg-settled" : "bg-ink/70")}
              style={{ width: `${(Number(r.amount) / max) * 100}%` }}
            />
          </div>
        </div>
      ))}
    </div>
  );
}
