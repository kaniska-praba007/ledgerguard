import { CoinIcon, GovListIcon, ShopIcon, StatusIcon, SupplierIcon, TeamIcon, type StatusState } from "@/components/icons/vocab";
import { cn } from "cn";

export type TimelineActor = "you" | "supplier" | "gov" | "money" | "team";

export interface TimelineStep {
  key: string;
  actor: TimelineActor;
  label: string;
  /** Already formatted, e.g. "9 Dec" or "by 11 Jan". */
  when?: string;
  state: StatusState;
  /** The step waiting on someone right now. */
  current?: boolean;
}

const ACTOR_ICON: Record<TimelineActor, React.ComponentType<{ className?: string }>> = {
  you: ShopIcon,
  supplier: SupplierIcon,
  gov: GovListIcon,
  money: CoinIcon,
  team: TeamIcon,
};

/**
 * A case from start to proof: who does each step (shop, truck, seal, coin), and ✓ / ✗ / ⏳.
 * A real sequence, so it is drawn as one line from top to bottom.
 */
export function CaseTimeline({ steps, title, className }: { steps: TimelineStep[]; title?: string; className?: string }) {
  return (
    <section className={className} aria-label={title}>
      {title && <h2 className="mb-2 text-sm text-ink-soft">{title}</h2>}
      <ol>
        {steps.map((s, i) => {
          const Icon = ACTOR_ICON[s.actor];
          const last = i === steps.length - 1;
          return (
            <li key={s.key} className="relative grid grid-cols-[2.25rem_1fr_auto] items-center gap-x-3 pb-3 last:pb-0">
              {!last && (
                <span
                  aria-hidden="true"
                  className={cn(
                    "absolute top-9 bottom-0 left-[1.075rem] w-0.5",
                    s.state === "done" ? "bg-settled/50" : "bg-ink/15"
                  )}
                />
              )}
              <span
                className={cn(
                  "relative flex size-9 items-center justify-center rounded-full border-2 bg-paper",
                  s.state === "done" && "border-settled text-settled",
                  s.state === "failed" && "border-red-ink text-red-ink",
                  s.state === "waiting" && (s.current ? "border-brass text-ink ring-4 ring-brass/20" : "border-ink/20 text-ink-soft")
                )}
              >
                <Icon className="size-[1.15rem]" />
              </span>
              <span className={cn("text-[0.98rem] leading-snug", s.current && "font-semibold")}>{s.label}</span>
              <span className="flex items-center gap-1.5 text-sm whitespace-nowrap text-ink-soft">
                {s.when && <span className="tabular-nums">{s.when}</span>}
                <StatusIcon state={s.state} />
              </span>
            </li>
          );
        })}
      </ol>
    </section>
  );
}
