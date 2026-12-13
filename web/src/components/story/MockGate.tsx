"use client";

import { useSession } from "@/components/session/SessionProvider";
import { useStoryStatus } from "@/lib/story/repo";
import { StoryLoading, StoryStatusBanner } from "./StoryStates";

/**
 * Story screens read offline fixtures when the active session is `"mock"` (or `NEXT_PUBLIC_USE_MOCK=true`
 * fallback), or read the live snapshot when in `"sample"` / `"own"` mode.
 */
export function MockGate({ children }: { children: React.ReactNode }) {
  const { mode } = useSession();
  const { story, waking, error, actionError, clearActionError, lastLoadedAt, retry } = useStoryStatus();

  if (mode === "mock") return <>{children}</>;

  if (!story) {
    if (error) {
      return <StoryStatusBanner error={error} onRetry={retry} />;
    }
    return <StoryLoading waking={waking} />;
  }

  return (
    <>
      {error && (
        <StoryStatusBanner
          error={error}
          lastLoadedAt={lastLoadedAt}
          onRetry={retry}
          compact
          className="mx-4 mt-3"
        />
      )}
      {actionError && (
        <StoryStatusBanner
          error={actionError}
          onRetry={clearActionError}
          compact
          className="mx-4 mt-3"
        />
      )}
      {children}
    </>
  );
}
