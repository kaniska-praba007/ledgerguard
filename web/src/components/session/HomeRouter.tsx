"use client";

import { useEffect } from "react";
import { useRouter } from "@/i18n/navigation";
import { useHydrated } from "@/lib/browser-store";
import { useDemo } from "@/lib/demo/demo";
import { personByRole, useStoryStatus } from "@/lib/story/repo";
import { HOME_BY_ROLE, signInAs } from "@/lib/session/session";
import { ComplianceLine } from "@/components/story/ComplianceLine";
import { KaavalMascot } from "@/components/story/KaavalMascot";
import { StoryStatusBanner } from "@/components/story/StoryStates";

/** "/" sends each person to their own home; nobody signed in goes to the start screen. */
export function HomeRouter() {
  const hydrated = useHydrated();
  const { story, me, loading, error, retry } = useStoryStatus();
  const demo = useDemo();
  const router = useRouter();

  useEffect(() => {
    if (!hydrated || !story || loading) return;
    if (me) {
      router.replace(HOME_BY_ROLE[me.role]);
    } else if (demo.on) {
      const owner = personByRole(story, "owner");
      if (owner) signInAs(owner.id);
    } else {
      router.replace("/start");
    }
  }, [hydrated, me, loading, demo.on, router, story]);

  if (!story && error) {
    return (
      <div className="flex min-h-dvh flex-1 flex-col bg-paper">
        <ComplianceLine />
        <div className="flex flex-1 items-center justify-center p-4">
          <StoryStatusBanner error={error} onRetry={retry} />
        </div>
      </div>
    );
  }

  return (
    <div className="flex min-h-dvh flex-1 flex-col bg-paper" aria-busy="true">
      <ComplianceLine />
      <div className="flex flex-1 items-center justify-center">
        <KaavalMascot variant="analyze" size="lg" className="motion-safe:animate-pulse" />
      </div>
    </div>
  );
}
