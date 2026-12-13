"use client";

import { useLocale, useTranslations } from "next-intl";
import { BookOpenCheck, BriefcaseBusiness, Check } from "lucide-react";
import { useRouter } from "@/i18n/navigation";
import { routing, type AppLocale } from "@/i18n/routing";
import { LanguageSwitcher, LOCALE_NAMES } from "@/components/LanguageSwitcher";
import { SessionHeaderControls } from "@/components/session/SessionHeaderControls";
import { ShopIcon } from "@/components/icons/vocab";
import { KaavalMascot } from "@/components/story/KaavalMascot";
import { ComplianceLine } from "@/components/story/ComplianceLine";
import { StoryLoading, StoryStatusBanner } from "@/components/story/StoryStates";
import { personByRole, useStoryStatus } from "@/lib/story/repo";
import type { Role } from "@/lib/story/types";
import {
  HOME_BY_ROLE,
  adoptDeviceLang,
  chooseLang,
  langFor,
  langPrefsStore,
  signInAs,
  useLangPrefs,
} from "@/lib/session/session";
import { cn } from "cn";

const ROLES: { role: Exclude<Role, "family">; Icon: (p: { className?: string }) => React.ReactNode }[] = [
  { role: "owner", Icon: ShopIcon },
  { role: "bookkeeper", Icon: BookOpenCheck },
  { role: "ca", Icon: BriefcaseBusiness },
];

/**
 * Who are you? Language first (in its own script), then role. Each role has its own home.
 * Simulated sign-in: mobile number and OTP arrive in P5.
 */
export function StartScreen() {
  const t = useTranslations("story.start");
  const locale = useLocale() as AppLocale;
  const router = useRouter();
  const { story, waking, error, retry } = useStoryStatus();
  const prefs = useLangPrefs();

  const pickLang = (lang: AppLocale) => {
    chooseLang(null, lang);
    if (lang !== locale) router.replace(`/start${window.location.search}`, { locale: lang });
  };

  const pickRole = (role: Role) => {
    if (!story) return;
    const person = personByRole(story, role);
    if (!person) return;
    signInAs(person.id);
    adoptDeviceLang(person.id);
    const next = new URLSearchParams(window.location.search).get("next");
    const target = next && next.startsWith("/") && !next.startsWith("//") ? next : HOME_BY_ROLE[role];
    router.replace(target, { locale: langFor(person, langPrefsStore.get()) });
  };

  return (
    <div className="flex min-h-dvh flex-1 flex-col bg-paper text-ink">
      <ComplianceLine />
      <header className="border-b border-paper-edge bg-white/75">
        <div className="mx-auto flex max-w-xl flex-wrap items-center justify-between gap-2 px-5 py-2.5">
          <div className="flex items-center gap-2">
            <KaavalMascot variant="head" className="size-6 shrink-0" />
            <SessionHeaderControls />
          </div>
          <LanguageSwitcher />
        </div>
      </header>
      <main className="mx-auto w-full max-w-xl flex-1 px-5 pt-6 pb-12">
        <h1 className="text-2xl font-semibold">{t("title")}</h1>

        <section aria-labelledby="lang-title" className="mt-8">
          <h2 id="lang-title" className="text-sm font-medium text-ink-soft">{t("languageTitle")}</h2>
          <div className="mt-2 grid grid-cols-2 gap-2">
            {routing.locales.map((loc) => {
              const active = (prefs.device ?? locale) === loc;
              return (
                <button
                  key={loc}
                  type="button"
                  lang={loc}
                  aria-pressed={active}
                  onClick={() => pickLang(loc)}
                  className={cn(
                    "flex min-h-14 items-center justify-between gap-2 rounded-lg border px-3 py-2 text-left text-base leading-snug outline-none sm:px-4 sm:text-lg focus-visible:ring-2 focus-visible:ring-brass",
                    active ? "border-navy bg-navy text-paper" : "border-paper-edge bg-surface hover:border-ink/50"
                  )}
                >
                  {LOCALE_NAMES[loc]}
                  {active && <Check className="size-5" aria-hidden="true" />}
                </button>
              );
            })}
          </div>
        </section>

        <section aria-labelledby="role-title" className="mt-8">
          <h2 id="role-title" className="text-sm font-medium text-ink-soft">{t("roleTitle")}</h2>
          {!story ? (
            error ? (
              <StoryStatusBanner error={error} onRetry={retry} compact className="mt-2" />
            ) : (
              <StoryLoading waking={waking} className="px-0 py-4" />
            )
          ) : (
            <ul className="mt-2 space-y-2">
              {ROLES.map(({ role, Icon }) => {
                const person = personByRole(story, role);
                return (
                  <li key={role}>
                    <button
                      type="button"
                      onClick={() => pickRole(role)}
                      className="flex w-full items-start gap-3.5 rounded-lg border border-paper-edge bg-surface px-4 py-4 text-left outline-none hover:border-ink/50 focus-visible:ring-2 focus-visible:ring-brass active:translate-y-px"
                    >
                      <span className="mt-0.5 flex size-11 shrink-0 items-center justify-center rounded-full bg-paper text-ink">
                        <Icon className="size-6" />
                      </span>
                      <span className="min-w-0 flex-1">
                        <span className="block text-lg font-semibold leading-snug">{t(`roles.${role}`)}</span>
                        <span className="block text-[0.95rem] leading-snug text-ink-soft">{t(`roleBody.${role}`)}</span>
                        {person && (
                          <span className="mt-1 inline-block rounded-sm border border-dashed border-ink/40 px-1 text-xs text-ink-soft">
                            {t("sample", { name: role === "owner" ? `${person.name} · ${story.business.name}` : person.name })}
                          </span>
                        )}
                      </span>
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
          <p className="mt-4 text-sm text-ink-soft">{t("simulated")}</p>
        </section>
      </main>
    </div>
  );
}
