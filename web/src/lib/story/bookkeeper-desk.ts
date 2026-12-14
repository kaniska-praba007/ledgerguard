import type { Bill, ChaseCase, RateCase, StorySnapshot, UnknownRecordCase } from "./types";

export type BookkeeperKaavalPose = "head" | "needs-you" | "watch" | "verified";

export interface BookkeeperDeskOptions {
  killSwitch?: boolean;
  gstinHeldBill?: Bill | null;
  decidedFlagIds?: ReadonlySet<string>;
}

export interface BookkeeperDeskSummary {
  uploadedStatements: number;
  expectedStatements: number;
  billsCount: number;
  heldCount: number;
  needsBookkeeperCount: number;
  gstinHeldBill: Bill | null;
  imsNeedsPortal: boolean;
  pose: BookkeeperKaavalPose;
}

/**
 * Derives bookkeeper desk strip counts, open bookkeeper tasks (IMS portal + GSTIN hold),
 * and the appropriate OG Kaaval mascot pose from the current StorySnapshot.
 */
export function deriveBookkeeperDeskSummary(
  story: StorySnapshot,
  options: BookkeeperDeskOptions = {}
): BookkeeperDeskSummary {
  const { killSwitch = false, gstinHeldBill = null, decidedFlagIds } = options;
  const nonRoadmap = story.uploads.filter((u) => !u.roadmap);
  const uploadedStatements = nonRoadmap.filter((u) => Boolean(u.at && story.asOf >= u.at)).length;

  const chase = story.cases.find((c): c is ChaseCase => c.kind === "supplier_chase") ?? null;
  const rate = story.cases.find((c): c is RateCase => c.kind === "rate_mismatch") ?? null;
  const unknown = story.cases.find((c): c is UnknownRecordCase => c.kind === "unknown_record") ?? null;

  const imsNeedsPortal = Boolean(unknown && unknown.decided && unknown.decision && !unknown.portalDone);
  const openCaFlags = story.caFlags.filter((f) => {
    const liveDecided = "decision" in f && Boolean((f as { decision?: unknown }).decision);
    return !liveDecided && !decidedFlagIds?.has(f.id);
  }).length;
  const openRate = rate && rate.status === "held" ? 1 : 0;

  const heldCount = openCaFlags + openRate + (gstinHeldBill ? 1 : 0);
  const needsBookkeeperCount = (imsNeedsPortal ? 1 : 0) + (gstinHeldBill ? 1 : 0);

  let pose: BookkeeperKaavalPose;
  if (killSwitch) {
    pose = "head";
  } else if (needsBookkeeperCount > 0) {
    pose = "needs-you";
  } else if ((chase && chase.stage !== "closed") || openRate > 0 || openCaFlags > 0) {
    pose = "watch";
  } else {
    pose = "verified";
  }

  return {
    uploadedStatements,
    expectedStatements: nonRoadmap.length,
    billsCount: story.bills.length,
    heldCount,
    needsBookkeeperCount,
    gstinHeldBill,
    imsNeedsPortal,
    pose,
  };
}
