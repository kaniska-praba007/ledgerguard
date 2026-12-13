import type { FigureTrace } from "@/lib/api/story";
import { buildPassport, type LogEntry } from "@/lib/mock/story/passport";
import type { StoryState } from "@/lib/mock/story/store";
import { rateCases } from "@/lib/story/repo";
import type { Decided, StorySnapshot } from "@/lib/story/types";

export function caPackFilename(story: StorySnapshot): string {
  const slug =
    story.business.id
      .toLowerCase()
      .replace(/[^a-z0-9-]+/g, "-")
      .replace(/^-+|-+$/g, "") || "business";
  return `${slug}-${story.month.period}-ca-pack.sample.json`;
}

export function buildCaCaseLog(
  story: StorySnapshot,
  state: StoryState,
  mockActive: boolean
): LogEntry[] {
  if (mockActive) {
    return buildPassport(story, state).log;
  }
  const entries: LogEntry[] = (story.feed ?? []).map((item) => ({
    at: item.at,
    time: item.time,
    by: item.actor.type === "person" ? item.actor.id : undefined,
    text: item.summary,
  }));
  return entries.sort((a, b) => (a.at + (a.time ?? "")).localeCompare(b.at + (b.time ?? "")));
}

export function resolveCaSignOff(
  story: StorySnapshot,
  state: StoryState,
  mockActive: boolean
): { realSignOff: Decided | null; storySignOff: Decided | null; activeSignOff: Decided | null } {
  const realFeedSignOff = !mockActive
    ? story.feed?.find((f) => f.kind === "person_acted" && f.evidenceRefs.includes("signed_off"))
    : undefined;
  const realSignOff: Decided | null = mockActive
    ? (state.signedOff ?? null)
    : realFeedSignOff
      ? { by: realFeedSignOff.actor.id, on: realFeedSignOff.at, time: realFeedSignOff.time ?? "" }
      : null;
  const rawStorySignOff = story.close?.caSignedOff;
  const storySignOff: Decided | null =
    !realSignOff && rawStorySignOff
      ? {
          by: rawStorySignOff.by,
          on: rawStorySignOff.on,
          time:
            "time" in rawStorySignOff && typeof rawStorySignOff.time === "string"
              ? rawStorySignOff.time
              : "",
        }
      : null;
  return {
    realSignOff,
    storySignOff,
    activeSignOff: realSignOff ?? storySignOff ?? null,
  };
}

export function deriveAuditChainId(story: StorySnapshot): string | null {
  const ids = [
    ...(story.feed ?? []).map((f) => f.decisionId),
    ...(story.proposals ?? []).map((p) => p.decisionId),
  ];
  for (const id of ids) {
    if (!id) continue;
    const match = id.match(/^dc-([^-]+)-/);
    if (match) {
      return `period:${match[1]}:${story.month.period}`;
    }
  }
  return null;
}

export function downloadCaPackJson({
  story,
  trace,
  caseLog,
  signedOff,
}: {
  story: StorySnapshot;
  trace: FigureTrace | null;
  caseLog: LogEntry[];
  signedOff: Decided | null;
}): void {
  const pack = {
    sample: story.business.sample,
    synthetic: true,
    notice: "Synthetic data · simulated filing · not advice",
    passportId: story.passportId,
    asOf: story.asOf,
    business: story.business,
    period: story.month.period,
    figures: story.month,
    trace,
    caFlags: story.caFlags,
    rateCases: rateCases(story),
    caseLog,
    signedOff,
  };
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(pack, null, 2)], { type: "application/json" })
  );
  const a = document.createElement("a");
  a.href = url;
  a.download = caPackFilename(story);
  a.click();
  URL.revokeObjectURL(url);
}
