"use client";

import { useLocale, useTranslations } from "next-intl";
import { ArrowRight, Compass, Lock, Play, Store } from "lucide-react";
import { Link } from "@/i18n/navigation";
import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { useSession } from "@/components/session/SessionProvider";
import { ComplianceLine } from "@/components/story/ComplianceLine";
import { KaavalMascot } from "@/components/story/KaavalMascot";
import { TelegramDemo } from "@/components/session/TelegramDemo";
import { HOME_BY_ROLE, useSessionState } from "@/lib/session/session";
import type { AppLocale } from "@/i18n/routing";
import { cn } from "cn";

/**
 * Public three-door landing page at /[locale]:
 * 1. View the prototype -> mock mode (in-browser, nothing saved)
 * 2. Try the sample shop -> live API mode (/start to pick Ramesh / Lakshmi / Prakash)
 * 3. Start your own shop -> disabled ("Coming next")
 */
export function LandingScreen() {
  const t = useTranslations("story.landing");
  const tApp = useTranslations("app");
  const tSession = useTranslations("story.session");
  const locale = useLocale() as AppLocale;
  const { hydrated, mode, hasExplicitSession, startPrototype, startSampleShop, leaveSession } = useSession();
  const { personId } = useSessionState();

  const resumeHref =
    personId === "lakshmi"
      ? HOME_BY_ROLE.bookkeeper
      : personId === "prakash"
        ? HOME_BY_ROLE.ca
        : personId
          ? HOME_BY_ROLE.owner
          : "/start";

  return (
    <div className="flex min-h-dvh flex-1 flex-col bg-paper text-ink">
      <ComplianceLine />

      <header className="border-b border-paper-edge bg-surface/95 backdrop-blur">
        <div className="mx-auto flex max-w-5xl items-center justify-between gap-3 px-4 py-3">
          <div className="flex min-w-0 items-center gap-2.5">
            <KaavalMascot variant="head" className="size-8 shrink-0" />
            <span className="font-display truncate text-lg font-semibold tracking-tight text-navy">
              {tApp("name")}
            </span>
          </div>
          <LanguageSwitcher />
        </div>
      </header>

      <main className="mx-auto w-full max-w-5xl flex-1 px-4 pt-8 pb-16 sm:pt-12">
        {hydrated && hasExplicitSession && (
          <div className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-brass/50 bg-brass-soft/45 px-4 py-3 text-sm">
            <p className="font-medium text-ink">
              {t("activeBanner", {
                mode: mode === "mock" ? tSession("modePrototype") : tSession("modeSample"),
              })}
            </p>
            <div className="flex flex-wrap items-center gap-2">
              <Link
                href={resumeHref}
                className="inline-flex min-h-10 items-center gap-1.5 rounded-full bg-bahi px-4 text-sm font-medium text-white hover:bg-bahi-deep"
              >
                {t("resumeButton")}
                <ArrowRight className="size-4" aria-hidden="true" />
              </Link>
              <button
                type="button"
                onClick={leaveSession}
                className="inline-flex min-h-10 items-center rounded-full border border-ink/25 bg-white px-3.5 text-sm font-medium text-ink hover:bg-ink/5"
              >
                {tSession("leaveSession")}
              </button>
            </div>
          </div>
        )}

        <section aria-labelledby="landing-title" className="flex flex-col-reverse items-start justify-between gap-4 sm:flex-row sm:items-center">
          <div className="max-w-2xl space-y-3">
            <p className="inline-flex items-center gap-2 rounded-full border border-paper-edge bg-surface px-3 py-1 text-xs font-medium text-ink-soft">
              {t("trustLine")}
            </p>
            <h1 id="landing-title" className="font-display text-3xl font-semibold tracking-tight text-navy sm:text-4xl">
              {t("title")}
            </h1>
            <p className="font-display text-lg font-medium leading-snug text-bahi sm:text-xl">{t("tagline")}</p>
            <p className="text-lg leading-relaxed text-ink-soft sm:text-xl">
              {t("promise")}
            </p>
          </div>
          <KaavalMascot variant="wave" size="xl" className="self-center sm:self-auto" />
        </section>

        <section aria-labelledby="doors-heading" className="mt-8">
          <h2 id="doors-heading" className="sr-only">
            {t("doorsHeading")}
          </h2>

          <div className="grid gap-4 md:grid-cols-3">
            {/* Door A: View the prototype (mock mode, zero API calls) */}
            <button
              type="button"
              onClick={() => startPrototype(locale)}
              className="group flex flex-col justify-between rounded-2xl border border-bahi/35 bg-surface p-5 text-left shadow-xs outline-none transition hover:border-bahi hover:shadow-md focus-visible:ring-2 focus-visible:ring-brass active:translate-y-px"
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span className="flex size-11 items-center justify-center rounded-xl bg-brass-soft text-ink">
                    <Play className="size-5" aria-hidden="true" />
                  </span>
                  <span className="rounded-full border border-brass/50 bg-brass-soft/50 px-2.5 py-0.5 text-xs font-semibold text-ink">
                    {t("doorA.badge")}
                  </span>
                </div>
                <h3 className="mt-4 text-xl font-semibold text-ink">{t("doorA.title")}</h3>
                <p className="mt-1.5 text-sm leading-relaxed text-ink-soft">{t("doorA.body")}</p>
              </div>
              <span className="mt-5 inline-flex min-h-11 items-center gap-1.5 text-sm font-semibold text-bahi group-hover:underline">
                {t("doorA.cta")}
                <ArrowRight className="size-4 transition-transform group-hover:translate-x-0.5" aria-hidden="true" />
              </span>
            </button>

            {/* Door B: Try the sample shop (live mode -> /start) */}
            <button
              type="button"
              onClick={() => startSampleShop(locale)}
              className="group flex flex-col justify-between rounded-2xl border border-paper-edge bg-surface p-5 text-left shadow-xs outline-none transition hover:border-ink/50 hover:shadow-md focus-visible:ring-2 focus-visible:ring-brass active:translate-y-px"
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span className="flex size-11 items-center justify-center rounded-xl bg-settled/12 text-settled">
                    <Compass className="size-5" aria-hidden="true" />
                  </span>
                  <span className="rounded-full border border-settled/40 bg-settled/10 px-2.5 py-0.5 text-xs font-semibold text-settled">
                    {t("doorB.badge")}
                  </span>
                </div>
                <h3 className="mt-4 text-xl font-semibold text-ink">{t("doorB.title")}</h3>
                <p className="mt-1.5 text-sm leading-relaxed text-ink-soft">{t("doorB.body")}</p>
              </div>
              <span className="mt-5 inline-flex min-h-11 items-center gap-1.5 text-sm font-semibold text-ink group-hover:underline">
                {t("doorB.cta")}
                <ArrowRight className="size-4 transition-transform group-hover:translate-x-0.5" aria-hidden="true" />
              </span>
            </button>

            {/* Door C: Start your own shop (disabled / Coming next) */}
            <button
              type="button"
              disabled
              aria-disabled="true"
              className={cn(
                "flex cursor-not-allowed flex-col justify-between rounded-2xl border border-dashed border-ink/25 bg-white/55 p-5 text-left opacity-80"
              )}
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span className="flex size-11 items-center justify-center rounded-xl bg-ink/6 text-ink-soft">
                    <Store className="size-5" aria-hidden="true" />
                  </span>
                  <span className="inline-flex items-center gap-1 rounded-full border border-dashed border-ink/35 px-2.5 py-0.5 text-xs font-medium text-ink-soft">
                    <Lock className="size-3" aria-hidden="true" />
                    {t("doorC.badge")}
                  </span>
                </div>
                <h3 className="mt-4 text-xl font-semibold text-ink-soft">{t("doorC.title")}</h3>
                <p className="mt-1.5 text-sm leading-relaxed text-ink-soft">{t("doorC.body")}</p>
              </div>
              <span className="mt-5 inline-flex min-h-11 items-center text-sm font-medium text-ink-soft">
                {t("doorC.badge")}
              </span>
            </button>
          </div>
        </section>

        <TelegramDemo />
      </main>
    </div>
  );
}
