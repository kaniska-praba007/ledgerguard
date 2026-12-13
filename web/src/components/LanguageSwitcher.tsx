"use client";

import { useEffect, useId, useRef, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { Check, Languages } from "lucide-react";
import { usePathname, useRouter } from "@/i18n/navigation";
import { routing, type AppLocale } from "@/i18n/routing";
import { useSession } from "@/components/session/SessionProvider";
import { chooseLang } from "@/lib/session/session";
import { cn } from "cn";

/** Each language in its own script, so anyone can find theirs. */
export const LOCALE_NAMES: Record<AppLocale, string> = {
  ta: "தமிழ்",
  kn: "ಕನ್ನಡ",
  hi: "हिन्दी",
  en: "English",
};

/**
 * One small button with the current language; it opens the four choices. A choice is
 * remembered for the signed-in person (or this device before sign-in) and always wins
 * over the role's default.
 */
export function LanguageSwitcher({ className, tone = "light" }: { className?: string; tone?: "light" | "dark" }) {
  const locale = useLocale() as AppLocale;
  const pathname = usePathname();
  const router = useRouter();
  const t = useTranslations("app");
  const { session, setLocale } = useSession();
  const personId = session.personId;
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);
  const listId = useId();

  useEffect(() => {
    if (!open) return;
    const onDown = (e: PointerEvent) => {
      if (!rootRef.current?.contains(e.target as Node)) setOpen(false);
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    document.addEventListener("pointerdown", onDown);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("pointerdown", onDown);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  function onSelect(next: AppLocale) {
    setOpen(false);
    chooseLang(personId, next);
    setLocale(next);
    if (next !== locale) router.replace(`${pathname}${window.location.search}`, { locale: next });
  }

  return (
    <div ref={rootRef} className={cn("relative", className)}>
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        aria-controls={listId}
        aria-label={`${t("languageLabel")}: ${LOCALE_NAMES[locale]}`}
        className={cn(
          "inline-flex min-h-9 items-center gap-1 rounded-full border px-2.5 text-sm font-medium outline-none focus-visible:ring-2 focus-visible:ring-brass",
          tone === "dark" ? "border-paper/30 text-paper hover:bg-paper/10" : "border-ink/20 text-ink hover:bg-white"
        )}
      >
        <Languages className="size-4" aria-hidden="true" />
        {LOCALE_NAMES[locale]}
      </button>
      {open && (
        <ul
          id={listId}
          className="absolute right-0 z-40 mt-1 min-w-36 overflow-hidden rounded-md border border-ink/15 bg-white py-1 text-ink shadow-[0_8px_30px_-12px_rgb(31_42_68/0.45)]"
        >
          {routing.locales.map((loc) => (
            <li key={loc}>
              <button
                type="button"
                lang={loc}
                onClick={() => onSelect(loc)}
                aria-current={loc === locale ? "true" : undefined}
                className="flex min-h-11 w-full items-center justify-between gap-3 px-3 text-left text-[0.95rem] hover:bg-ink/5 focus-visible:bg-ink/5 focus-visible:outline-none"
              >
                {LOCALE_NAMES[loc]}
                {loc === locale && <Check className="size-4 text-settled" aria-hidden="true" />}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
