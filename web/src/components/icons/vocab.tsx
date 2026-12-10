/**
 * The icon vocabulary. One meaning per icon, used the same way on every screen:
 *   shop = you · truck = supplier · seal = the government's list · ₹ coin = money ·
 *   people = your team · lamp = Kaaval · ✓ done · ✗ not done / missing · ⏳ waiting.
 * States always pair shape with colour, never colour alone.
 */
import { Check, Hourglass, Store, Truck, Users, X } from "lucide-react";
import { cn } from "cn";
import { LampGlyph } from "@/components/story/LampGlyph";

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

/** Kanakku Kaaval, the assistant. */
export function KaavalIcon({ className, title }: IconProps) {
  return (
    <span className={cn("inline-flex", className)} {...a11y(title)}>
      <LampGlyph className="size-full" />
    </span>
  );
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
      <path d="M12 2.5l2 1.6 2.5-.3 1 2.3 2.3 1-.3 2.5 1.6 2-1.6 2 .3 2.5-2.3 1-1 2.3-2.5-.3-2 1.6-2-1.6-2.5.3-1-2.3-2.3-1 .3-2.5L2.5 12l1.6-2-.3-2.5 2.3-1 1-2.3 2.5.3z" />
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
      <circle cx="12" cy="12" r="9.25" />
      <path d="M8.75 7.5h6.5M8.75 10h6.5M8.75 12.5h1.6c3.4 0 3.4-5 0-5M10.35 12.5l4.4 4.5" />
    </svg>
  );
}

export type StatusState = "done" | "failed" | "waiting";

/** ✓ / ✗ / ⏳, each with its own shape and colour. */
export function StatusIcon({ state, className, title }: IconProps & { state: StatusState }) {
  const Icon = state === "done" ? Check : state === "failed" ? X : Hourglass;
  return (
    <span
      className={cn(
        "inline-flex size-5 shrink-0 items-center justify-center rounded-full",
        state === "done" && "bg-settled text-white",
        state === "failed" && "bg-red-ink text-white",
        state === "waiting" && "border border-brass bg-brass-soft text-ink",
        className
      )}
      {...a11y(title)}
    >
      <Icon className="size-3.5" strokeWidth={state === "waiting" ? 2 : 3} />
    </span>
  );
}
