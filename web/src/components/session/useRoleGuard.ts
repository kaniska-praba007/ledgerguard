"use client";

import { useEffect } from "react";
import { useLocale } from "next-intl";
import { usePathname, useRouter } from "@/i18n/navigation";
import { useHydrated } from "@/lib/browser-store";
import { useDemo } from "@/lib/demo/demo";
import { personByRole, useStoryStatus } from "@/lib/story/repo";
import type { Role } from "@/lib/story/types";
import { useSession } from "@/components/session/SessionProvider";
import { chooseLang, HOME_BY_ROLE, langFor, signInAs, useLangPrefs } from "@/lib/session/session";

/**
 * True until the first language decision after a full page load. A link opened from outside the
 * app (/ta/khata shared on WhatsApp) carries the language the sender meant, so on that first
 * load the URL wins and becomes the person's choice. In-app moves (a person switch in Story
 * mode) still follow each person's own language.
 */
let firstLoad = true;

/**
 * Keeps each screen with its owner and in that person's language:
 * - nobody signed in → the start screen (in demo mode: the sample owner is signed in);
 * - a person on another role's screen → their own home;
 * - the page language differs from the person's language → the same page in theirs.
 * So no screen ever falls back to another language mid-flow.
 */
export function useRoleGuard(roles: Role[], enabled = true) {
  const hydrated = useHydrated();
  const { leaving } = useSession();
  const { story, me, loading } = useStoryStatus();
  const demo = useDemo();
  const prefs = useLangPrefs();
  const locale = useLocale();
  const pathname = usePathname();
  const router = useRouter();
  const roleKey = roles.join(",");

  useEffect(() => {
    if (!enabled || leaving || !hydrated || !story || loading) return;
    if (!me) {
      if (demo.on) {
        const fallback = personByRole(story, roles[0]) ?? personByRole(story, "owner");
        if (fallback) signInAs(fallback.id);
        return;
      }
      router.replace(`/start?next=${encodeURIComponent(pathname)}`);
      return;
    }
    if (!roles.includes(me.role)) {
      router.replace(HOME_BY_ROLE[me.role]);
      return;
    }
    const want = langFor(me, prefs);
    if (firstLoad) {
      firstLoad = false;
      if (want !== locale) {
        chooseLang(me.id, locale as typeof want);
        return;
      }
    }
    if (want !== locale) router.replace(`${pathname}${window.location.search}`, { locale: want });
    // roles is compared through roleKey
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [enabled, leaving, hydrated, me, loading, demo.on, prefs, locale, pathname, router, roleKey, story]);

  return { me, ready: hydrated && !!story && (!enabled || (!!me && roles.includes(me.role))) };
}
