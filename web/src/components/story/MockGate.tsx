"use client";

import { isMockActive } from "@/lib/env";
import { useStoryStatus } from "@/lib/story/repo";
import { StoryLoading, StoryStatusBanner } from "./StoryStates";

/**
 * Story screens read offline fixtures in mock mode (`NEXT_PUBLIC_USE_MOCK=true`) or the live
 * snapshot in live mode, showing shared loading and error states until the snapshot arrives.
 */
export function MockGate({ children }: { children: React.ReactNode }) {
  const { story, waking, error, actionError, clearActionError, lastLoadedAt, retry } = useStoryStatus();

  if (isMockActive()) return <>{children}</>;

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
