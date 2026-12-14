"use client";

import { useSession } from "@/components/session/SessionProvider";
import { useStoryStatus } from "@/lib/story/repo";
import { StoryLoading, StoryStatusBanner } from "./StoryStates";

/**
 * Live-mode snapshot boundary: waits cleanly for the active business snapshot, surfaces
 * waking/network/410 banners, and passes Door A ("mock" prototype / Story mode) straight through.
 */
export function LiveSnapshotBoundary({ children }: { children: React.ReactNode }) {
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
