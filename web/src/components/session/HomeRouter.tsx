"use client";

import { useEffect } from "react";
import { useRouter } from "@/i18n/navigation";
import { useHydrated } from "@/lib/browser-store";
import { useDemo } from "@/lib/demo/demo";
import { personByRole, useStory } from "@/lib/story/repo";
import { HOME_BY_ROLE, signInAs } from "@/lib/session/session";
import { LampGlyph } from "@/components/story/LampGlyph";

/** "/" sends each person to their own home; nobody signed in goes to the start screen. */
export function HomeRouter() {
  const hydrated = useHydrated();
  const { story, me } = useStory();
  const demo = useDemo();
  const router = useRouter();

  useEffect(() => {
    if (!hydrated) return;
    if (me) {
      router.replace(HOME_BY_ROLE[me.role]);
    } else if (demo.on) {
      const owner = personByRole(story, "owner");
      if (owner) signInAs(owner.id);
    } else {
      router.replace("/start");
    }
  }, [hydrated, me, demo.on, router, story]);

  return (
    <div className="flex min-h-dvh flex-1 items-center justify-center bg-paper" aria-busy="true">
      <LampGlyph className="size-10 motion-safe:animate-pulse" />
    </div>
  );
}
