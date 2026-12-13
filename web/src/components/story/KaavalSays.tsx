import { cn } from "cn";
import { KaavalMascot, type KaavalVariant } from "./KaavalMascot";

/**
 * Kanakku Kaaval speaks: money first, then the reason, in one line; then at most three
 * choices, the recommended one first (R8 §4.1 DECIDE, R9 voice rule 1).
 */
export function KaavalSays({
  children,
  actions,
  tone = "calm",
  pose,
  className,
}: {
  children: React.ReactNode;
  actions?: React.ReactNode;
  tone?: "calm" | "alert" | "good";
  pose?: KaavalVariant;
  className?: string;
}) {
  const resolvedPose: KaavalVariant =
    pose ?? (tone === "alert" ? "watch" : tone === "good" ? "verified" : "head");

  return (
    <section
      aria-live="polite"
      className={cn(
        "border-l-4 bg-white/55 px-4 py-3",
        tone === "alert" && "border-red-ink",
        tone === "calm" && "border-brass",
        tone === "good" && "border-settled",
        className
      )}
    >
      <div className="flex items-start gap-3">
        <KaavalMascot
          variant={resolvedPose}
          size={resolvedPose === "head" ? "sm" : "md"}
          className="mt-0.5 shrink-0"
        />
        <p className="text-[1.05rem] leading-relaxed text-ink">{children}</p>
      </div>
      {actions && <div className="mt-3 flex flex-wrap gap-2 pl-9">{actions}</div>}
    </section>
  );
}
