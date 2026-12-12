"use client";

import { useEffect } from "react";
import { useLocale, useTranslations } from "next-intl";
import { ChevronDown, ChevronLeft, ChevronRight, LogOut, RotateCcw, Smartphone } from "lucide-react";
import { useRouter } from "@/i18n/navigation";
import { isMockActive } from "@/lib/env";
import { useHydrated } from "@/lib/browser-store";
import { applyDemoParams, setDemo, setPhoneFrame, toggleDemoMenu, useDemo } from "@/lib/demo/demo";
import { STORY_DATES, resetStory, setStoryDate, useStoryState } from "@/lib/mock/story/store";
import { personByRole, useStoryStatus } from "@/lib/story/repo";
import { formatStoryDate } from "@/lib/story/format";
import type { Role } from "@/lib/story/types";
import { HOME_BY_ROLE, signInAs } from "@/lib/session/session";
import { cn } from "cn";

const VIEW_AS: Exclude<Role, "family">[] = ["owner", "bookkeeper", "ca"];

/**
 * The demo layer around the whole app. Off: nothing here renders. On: one slim bar at the top
 * whose menu holds the story date, "View as…", the phone frame, reset and "Leave demo".
 * It sits above the product, never on top of its buttons.
 */
export function DemoLayer({ children }: { children: React.ReactNode }) {
  const hydrated = useHydrated();
  const demo = useDemo();

  useEffect(() => {
    if (isMockActive()) applyDemoParams();
  }, []);

  if (!hydrated || !demo.on || !isMockActive()) return <>{children}</>;

  return (
    <>
      <DemoBar />
      {demo.phoneFrame ? (
        <div className="flex flex-1 justify-center bg-[#d9ddd6] py-6 max-md:contents">
          <div className="relative flex h-[min(844px,calc(100dvh-6rem))] w-[390px] flex-col overflow-y-auto overscroll-contain rounded-[2.2rem] border-[10px] border-[#1d2330] bg-paper shadow-[0_30px_60px_-30px_rgb(0_0_0/0.6)] max-md:contents">
            {children}
          </div>
        </div>
      ) : (
        children
      )}
    </>
  );
}

function DemoBar() {
  const t = useTranslations("story.demo");
  const tShell = useTranslations("story.shell");
  const locale = useLocale();
  const router = useRouter();
  const demo = useDemo();
  const state = useStoryState();
  const { story, me } = useStoryStatus();
  const index = STORY_DATES.indexOf(state.date);

  useEffect(() => {
    if (!demo.menuOpen) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") toggleDemoMenu(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [demo.menuOpen]);

  const step = (delta: number) => {
    const next = STORY_DATES[index + delta];
    if (next) setStoryDate(next);
  };

  const viewAs = (role: Role) => {
    if (!story) return;
    const person = personByRole(story, role);
    if (!person) return;
    signInAs(person.id);
    toggleDemoMenu(false);
    router.push(HOME_BY_ROLE[role]);
  };

  return (
    <div className="no-print sticky top-0 z-50 border-b border-[#1d2330] bg-[#1d2330] text-[#e8ecf3]">
      <div className="mx-auto flex max-w-6xl items-center gap-2 px-3 py-1 text-xs">
        <button
          type="button"
          onClick={() => toggleDemoMenu()}
          aria-expanded={demo.menuOpen}
          className="inline-flex min-h-8 items-center gap-1.5 rounded-full border border-white/25 px-3 font-medium hover:bg-white/10 focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none"
        >
          {t("toggle")}
          <span className="opacity-80">· {formatStoryDate(state.date, locale, "weekday")}</span>
          {me && <span className="opacity-80">· {tShell(`roles.${me.role}`)}</span>}
          <ChevronDown className={cn("size-3.5 transition-transform", demo.menuOpen && "rotate-180")} />
        </button>
        <div className="ml-auto flex items-center">
          <button type="button" onClick={() => step(-1)} disabled={index <= 0} aria-label={t("previous")} className="rounded-full p-1.5 hover:bg-white/10 disabled:opacity-30">
            <ChevronLeft className="size-4" />
          </button>
          <button
            type="button"
            onClick={() => step(1)}
            disabled={index >= STORY_DATES.length - 1}
            aria-label={t("next")}
            className="rounded-full p-1.5 hover:bg-white/10 disabled:opacity-30"
          >
            <ChevronRight className="size-4" />
          </button>
        </div>
      </div>

      {demo.menuOpen && (
        <section aria-label={t("title")} className="absolute inset-x-0 top-full border-b border-ink/20 bg-white text-ink shadow-[0_12px_30px_-12px_rgb(31_42_68/0.45)]">
          <div className="mx-auto grid max-w-6xl gap-5 px-4 py-4 sm:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)]">
            <div>
              <h2 className="text-sm font-semibold">{t("dateTitle")}</h2>
              <p className="text-xs text-ink-soft">{t("hint")}</p>
              <ol className="mt-2 grid grid-cols-2 gap-1 sm:grid-cols-3">
                {STORY_DATES.map((d, i) => {
                  const active = d === state.date;
                  return (
                    <li key={d}>
                      <button
                        type="button"
                        onClick={() => setStoryDate(d)}
                        aria-current={active ? "step" : undefined}
                        className={cn(
                          "flex w-full flex-col items-start rounded-md border px-2 py-1.5 text-left text-sm",
                          active ? "border-ink bg-ink text-white" : "border-ink/15 hover:bg-ink/5",
                          i < index && !active && "text-ink-soft"
                        )}
                      >
                        <span className="font-medium tabular-nums">{formatStoryDate(d, locale, "weekday")}</span>
                        <span className="text-xs opacity-85">{t(`captions.d${d.replaceAll("-", "")}`)}</span>
                      </button>
                    </li>
                  );
                })}
              </ol>
            </div>
            <div className="space-y-4">
              <div>
                <h2 className="text-sm font-semibold">{t("viewAs")}</h2>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {VIEW_AS.map((role) => {
                    const person = story ? personByRole(story, role) : undefined;
                    const active = me?.role === role;
                    return (
                      <button
                        key={role}
                        type="button"
                        onClick={() => viewAs(role)}
                        aria-pressed={active}
                        className={cn(
                          "rounded-full border px-3 py-1.5 text-sm",
                          active ? "border-ink bg-ink text-white" : "border-ink/25 hover:bg-ink/5"
                        )}
                      >
                        {tShell("nameWithRole", { name: person?.name ?? "", role: tShell(`roles.${role}`) })}
                      </button>
                    );
                  })}
                </div>
              </div>
              <div className="flex flex-wrap gap-2 text-sm">
                <button
                  type="button"
                  onClick={() => setPhoneFrame(!demo.phoneFrame)}
                  aria-pressed={demo.phoneFrame}
                  className={cn(
                    "inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 max-md:hidden",
                    demo.phoneFrame ? "border-ink bg-ink text-white" : "border-ink/25 hover:bg-ink/5"
                  )}
                >
                  <Smartphone className="size-4" />
                  {t("phoneFrame")}
                </button>
                <button type="button" onClick={resetStory} className="inline-flex items-center gap-1.5 rounded-full border border-ink/25 px-3 py-1.5 hover:bg-ink/5">
                  <RotateCcw className="size-4" />
                  {t("reset")}
                </button>
                <button type="button" onClick={() => setDemo(false)} className="inline-flex items-center gap-1.5 rounded-full border border-ink/25 px-3 py-1.5 hover:bg-ink/5">
                  <LogOut className="size-4" />
                  {t("leave")}
                </button>
              </div>
              <p className="text-xs text-ink-soft">{t("note")}</p>
            </div>
          </div>
        </section>
      )}
    </div>
  );
}
