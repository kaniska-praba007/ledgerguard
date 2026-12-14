/**
 * Builds the story as it stands on one date, from the fixtures plus what people
 * tapped. Pure: the same state always gives the same snapshot.
 *
 * Story path (R8 §5.1): the supplier misses the 11 Dec cut-off, so ₹9,000 is
 * carried and comes back in the December 2B on 14 Jan.
 */
import type { CaseEvent, ChaseCase, IsoDate, StorySnapshot, UnknownRecordCase } from "@/lib/story/types";
import {
  BILL_0457,
  BILL_CEMENT,
  BILL_TILES_A117,
  BUSINESS,
  CALENDAR_NOV,
  CA_FLAGS,
  CHASE_CASE_ID,
  CHASE_DATES as D,
  DATA_WINDOW,
  LATEST_CAPTURE,
  MONTH_CLOSE,
  MONTH_NOV,
  PASSPORT_ID,
  PEOPLE,
  RATE_CASE,
  RATE_CASE_CA_NOTES,
  SUPPLIERS,
  UNKNOWN_RECORD,
  UNKNOWN_RECORD_PORTAL_ON,
  UNKNOWN_RECORD_SHOWN_FROM,
  UPLOADS,
  WHY_0457_CA_NOTES,
} from "../sample/sri-murugan";
import { agentLayerAt } from "./agent";
import { messageKey, type StoryState } from "./store";

const OWNER_ID = PEOPLE.find((p) => p.role === "owner")!.id;
const BOOKKEEPER_ID = PEOPLE.find((p) => p.role === "bookkeeper")!.id;

/** ISO dates compare correctly as strings. */
const onOrAfter = (asOf: string, date: string) => asOf >= date;

function chaseAt(state: StoryState, asOf: IsoDate): ChaseCase {
  const opened1 = state.opened[messageKey(CHASE_CASE_ID, 1)];
  const opened2 = state.opened[messageKey(CHASE_CASE_ID, 2)];
  const events: CaseEvent[] = [
    {
      at: D.flaggedOn,
      kind: "flagged",
      note: "Bill 0457 not in the supplier's November GSTR-1 (IMS/2A view uploaded 8 Dec).",
      evidenceRef: "upload-ims-nov",
    },
  ];

  // The owner's own tap is recorded with time; past 9 Dec the story assumes he sent it.
  if (opened1 || asOf > D.chaseOn) {
    events.push({
      at: D.chaseOn,
      kind: "chase_opened",
      note: "Owner opened the Kannada chase message in his own WhatsApp. Whether it was sent is not observable.",
      by: opened1?.by ?? OWNER_ID,
      time: opened1?.time,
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
        by: opened2?.by ?? OWNER_ID,
        time: opened2?.time,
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
    id: CHASE_CASE_ID,
    kind: "supplier_chase",
    billId: BILL_0457.id,
    supplierId: BILL_0457.supplierId,
    amountAtStake: BILL_0457.igst,
    stage,
    fixBy: stage === "chase_now" ? D.cutoff : D.nextCutoff,
    checkOn: stage === "chase_now" ? D.firstCheckOn : D.nextCheckOn,
    lastClaimDate: D.lastClaimDate,
    chasedOn: D.chaseOn,
    rechasedOn: stage === "closed" ? D.rechaseOn : undefined,
    claimReturnDue: D.claimReturnDue,
    fixedOn: stage === "closed" ? D.fixedOn : undefined,
    verifiedOn: stage === "closed" ? D.verifiedOn : undefined,
    events,
    caNotes: WHY_0457_CA_NOTES,
  };
}

/**
 * The tiles record. A tap in the demo wins; then the bookkeeper's portal step is hers to tap.
 * With no tap, the sample story has the owner answer "not mine" on the day he is asked and
 * the bookkeeper reject it on the portal the next day, so nothing is accepted by silence.
 */
function unknownAt(state: StoryState, asOf: IsoDate): UnknownRecordCase | null {
  if (!onOrAfter(asOf, UNKNOWN_RECORD_SHOWN_FROM)) return null;
  const tapped = state.unknownChoice;
  if (tapped) {
    const portal = state.imsActedOnPortal;
    return {
      ...UNKNOWN_RECORD,
      status: "owner_decided",
      decision: tapped.choice,
      decided: { on: tapped.on, by: tapped.by, time: tapped.time },
      portalDone: portal ? { on: portal.on, by: portal.by, time: portal.time } : undefined,
    };
  }
  if (asOf === UNKNOWN_RECORD_SHOWN_FROM) return { ...UNKNOWN_RECORD, status: "awaiting_owner" };
  return {
    ...UNKNOWN_RECORD,
    status: "owner_decided",
    decision: "reject",
    decided: { on: UNKNOWN_RECORD_SHOWN_FROM, by: OWNER_ID, assumed: true },
    portalDone: { on: UNKNOWN_RECORD_PORTAL_ON, by: BOOKKEEPER_ID, assumed: true },
  };
}

/** The date the sample can show: the real (or demo) date, held inside the data window. */
export function clampToWindow(date: IsoDate): IsoDate {
  if (date < DATA_WINDOW.from) return DATA_WINDOW.from;
  if (date > DATA_WINDOW.to) return DATA_WINDOW.to;
  return date;
}

export function buildSnapshot(state: StoryState, requested: IsoDate): StorySnapshot {
  const asOf = clampToWindow(requested);
  const unknown = unknownAt(state, asOf);
  const chase = chaseAt(state, asOf);
  const tilesDecision = state.caDecisions["p5-own-shop-tiles"];
  const tilesKept = Boolean(
    tilesDecision && tilesDecision.option === "not_blocked" && onOrAfter(asOf, tilesDecision.on)
  );
  const rateClosed = state.caseClosed?.[RATE_CASE.id];
  const rateCase =
    rateClosed && onOrAfter(asOf, rateClosed.on)
      ? {
          ...RATE_CASE,
          status: "closed" as const,
          passportClosed: { by: rateClosed.by, on: rateClosed.on, time: rateClosed.time },
          caNotes: RATE_CASE_CA_NOTES,
        }
      : { ...RATE_CASE, caNotes: RATE_CASE_CA_NOTES };
  const close = onOrAfter(asOf, MONTH_CLOSE.closedOn)
    ? state.signedOff && onOrAfter(asOf, state.signedOff.on)
      ? { ...MONTH_CLOSE, caSignedOff: { on: state.signedOff.on, by: state.signedOff.by } }
      : MONTH_CLOSE
    : null;

  return {
    ...agentLayerAt(state, asOf, chase, unknown),
    asOf,
    dataWindow: { ...DATA_WINDOW },
    calendar: CALENDAR_NOV,
    passportId: PASSPORT_ID,
    latestCapture: { ...LATEST_CAPTURE },
    business: BUSINESS,
    people: PEOPLE,
    suppliers: SUPPLIERS,
    bills: [BILL_0457, BILL_CEMENT, BILL_TILES_A117],
    month: {
      ...MONTH_NOV,
      ...(tilesKept
        ? {
            creditConfirmed: "62600.00",
            toPay: "28000.00",
            toPayIfFixed: "19000.00",
            creditIfFixed: "71600.00",
          }
        : {}),
      basis: onOrAfter(asOf, D.firstCheckOn) ? "final_2b" : "estimate_ims",
    },
    cases: [chase, ...(unknown ? [unknown] : []), rateCase],
    caFlags: CA_FLAGS,
    uploads: UPLOADS.filter((u) => u.roadmap || !u.at || onOrAfter(asOf, u.at)),
    close,
  };
}
