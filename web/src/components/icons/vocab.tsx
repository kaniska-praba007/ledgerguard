/**
 * The icon vocabulary. One meaning per icon, used the same way on every screen:
 *   shop = you · truck = supplier · seal = the government's list · ₹ coin = money ·
 *   people = your team · lamp = Kaaval · ✓ done · ✗ not done / missing · ⏳ waiting.
 * States always pair shape with colour, never colour alone.
 */
import { Check, CircleDashed, Clock, Loader2, Scale, Store, Truck, Users, X } from "lucide-react";
import { cn } from "cn";
import { KaavalMascot } from "@/components/story/KaavalMascot";

type IconProps = { className?: string; title?: string };

function a11y(title?: string) {
  return title ? { role: "img" as const, "aria-label": title } : { "aria-hidden": true as const };
}

/** You: the owner's shop. */
export function ShopIcon({ className, title }: IconProps) {
  return <Store className={cn("size-5", className)} strokeWidth={1.75} {...a11y(title)} />;
}

/** The supplier. */
export function SupplierIcon({ className, title }: IconProps) {
  return <Truck className={cn("size-5", className)} strokeWidth={1.75} {...a11y(title)} />;
}

/** Your team (bookkeeper, CA, family). */
export function TeamIcon({ className, title }: IconProps) {
  return <Users className={cn("size-5", className)} strokeWidth={1.75} {...a11y(title)} />;
}

/** Kanakku Kaaval, the assistant (2D checkmark-shield emblem). */
export function KaavalIcon({ className, title }: IconProps) {
  return <KaavalMascot variant="head" size="xs" label={title} className={cn("size-full", className)} />;
}

/**
 * The government's list (GSTR-2B and the supplier returns behind it): a round seal with
 * list lines. Deliberately not the State Emblem, which may not be used this way.
 */
export function GovListIcon({ className, title }: IconProps) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.75}
      strokeLinecap="round"
      strokeLinejoin="round"
      className={cn("size-5", className)}
      {...a11y(title)}
    >
      <circle cx="12" cy="12" r="8.75" fill="currentColor" fillOpacity={0.07} />
      <path d="M8.5 9.5h7M8.5 12h7M8.5 14.5h4.5" />
    </svg>
  );
}

/** Money: a ₹ coin. */
export function CoinIcon({ className, title }: IconProps) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.75}
      strokeLinecap="round"
      strokeLinejoin="round"
      className={cn("size-5", className)}
      {...a11y(title)}
    >
      <circle cx="12" cy="12" r="9.25" fill="currentColor" fillOpacity={0.08} />
      <path d="M8.75 7.5h6.5M8.75 10h6.5M8.75 12.5h1.6c3.4 0 3.4-5 0-5M10.35 12.5l4.4 4.5" />
    </svg>
  );
}

export type StatusState =
  | "queued"
  | "working"
  | "done"
  | "approval"
  | "waiting"
  | "escalated"
  | "failed";

/** Six-state operational badge icon: shape + calm semantic colour. */
export function StatusIcon({ state, className, title }: IconProps & { state: StatusState }) {
  const Icon =
    state === "done"
      ? Check
      : state === "failed"
        ? X
        : state === "working"
          ? Loader2
          : state === "queued"
            ? CircleDashed
            : state === "escalated"
              ? Scale
              : Clock;
  const resolved = state === "waiting" ? "approval" : state;
  return (
    <span
      className={cn(
        "inline-flex size-5 shrink-0 items-center justify-center rounded-full",
        resolved === "done" && "bg-settled text-white",
        resolved === "failed" && "bg-red-ink text-white",
        resolved === "approval" && "border border-amber/45 bg-amber-soft text-amber",
        resolved === "working" && "border border-working/40 bg-working-soft text-working",
        resolved === "escalated" && "border border-stamp/40 bg-stamp/10 text-stamp",
        resolved === "queued" && "border border-ink-soft/30 bg-ink-soft/10 text-ink-soft",
        className
      )}
      {...a11y(title)}
    >
      <Icon className={cn("size-3.5", resolved === "working" && "animate-spin")} strokeWidth={resolved === "done" || resolved === "failed" ? 2.75 : 2} />
    </span>
  );
}
