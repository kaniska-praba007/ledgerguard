/**
 * Builds the story as it stands on one date, from the fixtures plus what people
 * tapped. Pure: the same state always gives the same snapshot.
 *
 * Story path (R8 §5.1): the supplier misses the 11 Dec cut-off, so ₹9,000 is
 * carried and comes back in the December 2B on 14 Jan.
 */
import type { CaseEvent, ChaseCase, StorySnapshot, UnknownRecord } from "@/lib/story/types";
import {
  BILL_0457,
  BILL_CEMENT,
  BUSINESS,
  CA_FLAGS,
  CHASE_DATES as D,
  MONTH_CLOSE,
  MONTH_NOV,
  PEOPLE,
  RATE_CASE,
  SUPPLIERS,
  UNKNOWN_RECORD,
  UNKNOWN_RECORD_SHOWN_FROM,
  UPLOADS,
} from "./fixtures";
import type { StoryState } from "./store";

/** ISO dates compare correctly as strings. */
const onOrAfter = (asOf: string, date: string) => asOf >= date;

function chaseAt(state: StoryState): ChaseCase {
  const asOf = state.date;
  const events: CaseEvent[] = [
    {
      at: D.flaggedOn,
      kind: "flagged",
      note: "Bill 0457 not in the supplier's November GSTR-1 (IMS/2A view uploaded 8 Dec).",
      evidenceRef: "upload-ims-nov",
    },
  ];

  // The owner's own tap is recorded with time; past 9 Dec the story assumes he sent it.
  if (state.chaseOpened || asOf > D.chaseOn) {
    events.push({
      at: D.chaseOn,
      kind: "chase_opened",
      note: "Owner opened the Kannada chase message in his own WhatsApp. Whether it was sent is not observable.",
      by: "ramesh",
      time: state.chaseOpened?.time,
    });
  }
  if (onOrAfter(asOf, "2026-12-11")) {
    events.push({
      at: D.cutoff,
      kind: "cutoff_missed",
      note: "Not in the supplier's November GSTR-1 by the 11 Dec cut-off.",
    });
  }
  if (onOrAfter(asOf, D.firstCheckOn)) {
    events.push({
      at: D.firstCheckOn,
      kind: "carried",
      note: "November GSTR-2B confirms the bill is absent. IGST ₹9,000 carried; expected in the December 2B if filed by 11 Jan. Last date to claim: 30 Nov 2027 (s.16(4)).",
      evidenceRef: "upload-2b-nov",
    });
  }
  if (onOrAfter(asOf, D.verifiedOn)) {
    events.push(
      {
        at: D.rechaseOn,
        kind: "rechase_opened",
        note: "Second reminder opened in the owner's WhatsApp.",
        by: "ramesh",
        time: state.rechaseOpened?.time,
      },
      {
        at: D.fixedOn,
        kind: "supplier_filed",
        note: "Supplier's December GSTR-1, filed 12 Jan, includes bill 0457.",
        evidenceRef: "upload-2b-dec",
      },
      {
        at: D.verifiedOn,
        kind: "verified",
        note: "Bill 0457, IGST ₹9,000, present in the December GSTR-2B. Case closed.",
        evidenceRef: "upload-2b-dec",
      },
    );
  }

  const stage = onOrAfter(asOf, D.verifiedOn)
    ? "closed"
    : onOrAfter(asOf, "2026-12-11")
      ? "missed"
      : "chase_now";

  return {
    id: "case-0457",
    billId: BILL_0457.id,
    supplierId: BILL_0457.supplierId,
    amountAtStake: BILL_0457.igst,
    stage,
    fixBy: stage === "chase_now" ? D.cutoff : D.nextCutoff,
    checkOn: stage === "chase_now" ? D.firstCheckOn : D.nextCheckOn,
    lastClaimDate: D.lastClaimDate,
    fixedOn: stage === "closed" ? D.fixedOn : undefined,
    verifiedOn: stage === "closed" ? D.verifiedOn : undefined,
    events,
  };
}

function unknownAt(state: StoryState): UnknownRecord | null {
  if (!onOrAfter(state.date, UNKNOWN_RECORD_SHOWN_FROM)) return null;
  const choice = state.unknownChoice?.choice;
  const status = choice
    ? "owner_decided"
    : onOrAfter(state.date, UNKNOWN_RECORD.deemedAcceptOn)
      ? "deemed_accepted"
      : "awaiting_owner";
  return { ...UNKNOWN_RECORD, status, decision: choice };
}

export function buildSnapshot(state: StoryState): StorySnapshot {
  const asOf = state.date;
  return {
    asOf,
    business: BUSINESS,
    people: PEOPLE,
    suppliers: SUPPLIERS,
    bills: [BILL_0457, BILL_CEMENT],
    month: {
      ...MONTH_NOV,
      basis: onOrAfter(asOf, D.firstCheckOn) ? "final_2b" : "estimate_ims",
    },
    chase: chaseAt(state),
    unknownRecord: unknownAt(state),
    rateCase: RATE_CASE,
    caFlags: CA_FLAGS,
    uploads: UPLOADS.filter((u) => u.roadmap || !u.at || onOrAfter(asOf, u.at)),
    close: onOrAfter(asOf, MONTH_CLOSE.closedOn) ? MONTH_CLOSE : null,
  };
}
