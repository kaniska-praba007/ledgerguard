import { Link } from "@/i18n/navigation";
import { cn } from "cn";

type Variant = "primary" | "secondary" | "quiet";

const BASE =
  "inline-flex min-h-11 items-center justify-center gap-2 rounded-full px-4 text-[0.95rem] font-medium outline-none transition-[background-color,transform,box-shadow] duration-100 focus-visible:ring-2 focus-visible:ring-brass focus-visible:ring-offset-2 focus-visible:ring-offset-paper active:translate-y-px disabled:pointer-events-none disabled:opacity-50";

const VARIANTS: Record<Variant, string> = {
  primary: "bg-bahi text-white shadow-[0_2px_0_var(--bahi-deep)] hover:bg-[#7a1717] active:shadow-none",
  secondary: "border border-ink/30 bg-paper text-ink hover:bg-white",
  quiet: "min-h-9 px-2 text-ink-soft underline decoration-ink/30 underline-offset-4 hover:text-ink",
};

export function storyButtonClass(variant: Variant = "primary", className?: string) {
  return cn(BASE, VARIANTS[variant], className);
}

export function StoryLink({
  href,
  variant = "primary",
  className,
  children,
}: {
  href: string;
  variant?: Variant;
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <Link href={href} className={storyButtonClass(variant, className)}>
      {children}
    </Link>
  );
}

export function StoryButton({
  variant = "primary",
  className,
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
  return <button type="button" className={storyButtonClass(variant, className)} {...props} />;
}

/**
 * The screen's main action stays in reach on a phone: pinned just above the bottom bar
 * (and the mic that rises out of it). On wider screens it sits in the flow.
 */
export const stickyActionsClass =
  "sticky bottom-[5.5rem] z-20 bg-paper/95 py-2 backdrop-blur @3xl/app:static @3xl/app:bg-transparent @3xl/app:py-0 @3xl/app:backdrop-blur-none";
