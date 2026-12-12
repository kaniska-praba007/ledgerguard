/**
 * The CA's Exception Passport for November, built from the story snapshot and what people
 * tapped. English evidence (the CA's language). Decision-card fields use the enums in
 * schemas/decision_card.schema.json so the API's cards map straight onto this view.
 */
import type { CaseEvent, Money, PersonId, StorySnapshot } from "@/lib/story/types";
import { rateCases, stuckCase, unknownCases } from "@/lib/story/repo";
import { messageKey, type Stamp, type StoryState } from "./store";

export type FlagKind = "missing2b" | "rate" | "ims" | "decision";
export type FlagStatus =
  | "chase"
  | "missed"
  | "closed"
  | "held"
  | "awaiting"
  | "deemed"
  | "ownerReject"
  | "ownerPending"
  | "ownerMine"
  | "portalDone"
  | "open"
  | "decided";

export interface PassportFlag {
  id: string;
  kind: FlagKind;
  title: string;
  amount: Money;
  status: FlagStatus;
  billId?: string;
  govRecord: string;
  rule: { id: string; text: string; pack?: string };
  arithmetic: string[];
  card: {
    agent: "DOCUMENT" | "EXCEPTION" | "RESOLUTION" | "WATCHER";
    autonomy: "L0" | "L1" | "L2";
    action: string;
    approval?: string;
  };
  notes: string[];
  /** Present when the flag needs an accountant's decision. */
  options?: { id: string; label: string }[];
}

export interface LogEntry {
  at: string;
  time?: string;
  by?: PersonId;
  text: string;
}

const RATE_OPTIONS = [
  { id: "hold", label: "Hold until a revised invoice or credit note arrives" },
  { id: "credit_note", label: "Ask the supplier for a credit note now" },
];

const who = (s?: Stamp) => (s ? `${s.by}, ${s.on} ${s.time}` : undefined);

export function buildPassport(story: StorySnapshot, state: StoryState) {
  const chase = stuckCase(story);
  const rec = unknownCases(story)[0] ?? null;
  const rateCase = rateCases(story)[0];
  const after2b = story.asOf >= "2026-12-14";
  const p5 = story.caFlags[0];

  const flags: PassportFlag[] = [
    ...(chase
      ? [
          {
            id: "flag-0457",
            kind: "missing2b" as const,
            title: "Invoice 0457 · Nandi Paint Distributors (29LSKCW3901K3ZJ)",
            amount: chase.amountAtStake,
            status: (chase.stage === "closed" ? "closed" : chase.stage === "missed" ? "missed" : "chase") as FlagStatus,
            billId: chase.billId,
            govRecord:
              chase.stage === "closed"
                ? "Present in December GSTR-2B (14 Jan 2027): IGST ₹9,000. Supplier's December GSTR-1 filed 12 Jan."
                : after2b
                  ? "Absent from November GSTR-2B (14 Dec 2026). Absent from the IMS/2A view of 8 Dec."
                  : "Absent from the IMS/2A view of 8 Dec 2026 (supplier's November GSTR-1 not yet showing it).",
            rule: {
              id: "s.16(2)(aa) CGST Act; Rule 36(4)",
              text: "Invoice must be furnished by the supplier in GSTR-1/IFF and communicated in GSTR-2B.",
            },
            arithmetic: [
              "Output 90,600 − ITC used 59,000 = cash 31,600",
              "With 0457 in the Nov 2B: 90,600 − 68,000 = 22,600 (R2 §9.4 what-if A)",
            ],
            card: {
              agent: (chase.stage === "closed" ? "WATCHER" : "RESOLUTION") as "WATCHER" | "RESOLUTION",
              autonomy: (chase.stage === "closed" ? "L1" : "L2") as "L1" | "L2",
              action: chase.stage === "closed" ? "NO_ACTION (case closed on 2B)" : "DRAFT_SUPPLIER_QUERY (Kannada, sent by owner)",
              approval: chase.stage === "closed" ? undefined : who(state.opened[messageKey(chase.id, 1)]) ?? (story.asOf > "2026-12-09" ? "ramesh, 2026-12-09 (story)" : undefined),
            },
            notes: chase.caNotes,
          },
        ]
      : []),
    ...(rateCase
      ? [
          {
            id: "flag-a045",
            kind: "rate" as const,
            title: "Invoice A-045 · Kaveri Agencies (29GODOE6094V6ZP)",
            amount: rateCase.printedTax,
            status: (state.caseClosed?.[rateCase.id] || state.caDecisions["flag-a045"] || rateCase.status === "closed" ? "closed" : "held") as FlagStatus,
            billId: rateCase.billId,
            govRecord: "Rate check runs on the invoice itself. The invoice is held out of the month's figures.",
            rule: {
              id: "TAX_RATE",
              text: `HSN ${rateCase.hsn} at ${rateCase.ruleRate}% IGST from ${rateCase.rulePack.effectiveFrom}. ${rateCase.rulePack.citation}.`,
              pack: `${rateCase.rulePack.id} v${rateCase.rulePack.version} · ${rateCase.rulePack.status}`,
            },
            arithmetic: [
              "Charged: 27,703.50 × 28% = 7,756.98 (on the invoice)",
              "Rule: 27,703.50 × 18% = 4,986.63",
              "Difference: 2,770.35",
            ],
            card: { agent: "EXCEPTION" as const, autonomy: "L1" as const, action: "ROUTE_TO_ACCOUNTANT" },
            notes: rateCase.caNotes,
            options: RATE_OPTIONS,
          },
        ]
      : []),
    ...(rec
      ? [
          {
            id: "flag-ims-tiles",
            kind: "ims" as const,
            title: "IMS record · ceramic tiles · Hosur GSTIN (masked in sample)",
            amount: rec.tax,
            status: (rec.portalDone
              ? "portalDone"
              : rec.decision === "reject"
                ? "ownerReject"
                : rec.decision === "pending"
                  ? "ownerPending"
                  : rec.decision === "mine"
                    ? "ownerMine"
                    : rec.status === "deemed_accepted"
                      ? "deemed"
                      : "awaiting") as FlagStatus,
            govRecord: `In IMS for November (view of ${rec.seenOn}). Taxable ₹40,000, tax ₹7,200. No matching purchase invoice.`,
            rule: {
              id: "IMS deemed acceptance",
              text: "Records not acted on are deemed accepted when GSTR-2B is generated on the 14th; can still be rejected until GSTR-3B is filed (IMS advisory; R2 §2).",
            },
            arithmetic: ["Not in the four numbers. Tax at stake if accepted: 7,200"],
            card: {
              agent: "EXCEPTION" as const,
              autonomy: "L2" as const,
              action: "SUGGEST_IMS_ACTION (reject); bookkeeper acts on the portal",
              approval: rec.decided
                ? `${rec.decided.by}, ${rec.decided.on}${rec.decided.time ? ` ${rec.decided.time}` : ""}${rec.decided.assumed ? " (story)" : ""}`
                : undefined,
            },
            notes: [
              "Owner has no invoice from this GSTIN. Possible misuse of GSTIN or wrong recipient GSTIN by the supplier.",
              "Sample record (R8 §5.1 step 7).",
            ],
          },
        ]
      : []),
    ...(p5
      ? [
          {
            id: p5.id,
            kind: "decision" as const,
            title: p5.title,
            amount: p5.amount,
            status: (state.caDecisions[p5.id] ? "decided" : "open") as FlagStatus,
            govRecord: "In November GSTR-2B; accepted in IMS; auto-populated in 3B Table 4A(5).",
            rule: { id: p5.ruleRef, text: "Held for the CA's decision — potential s.17(5)(d) restriction if goods are capitalised." },
            arithmetic: ["CGST 1,800 + SGST 1,800 = 3,600; net cash effect nil if reversed"],
            card: { agent: "EXCEPTION" as const, autonomy: "L1" as const, action: "ROUTE_TO_ACCOUNTANT" },
            notes: [p5.detail, `Source: ${p5.source}.`],
            options: p5.options,
          },
        ]
      : []),
  ];

  const log: LogEntry[] = [
    ...(chase ? chase.events.map((e: CaseEvent) => ({ at: e.at, time: e.time, by: e.by, text: `0457: ${e.note}` })) : []),
    ...(rec ? [{ at: rec.seenOn, text: "Tiles IMS record matches no invoice (IMS/2A view)." }] : []),
    ...(rateCase ? [{ at: "2026-11-30", text: "A-045: TAX_RATE fails (28% vs 18%); held out of the month." }] : []),
  ];
  if (state.captureConfirmed) log.push({ at: state.captureConfirmed.on, time: state.captureConfirmed.time, by: state.captureConfirmed.by, text: "A-045: owner confirmed the read-back." });
  if (rec?.decided) log.push({ at: rec.decided.on, time: rec.decided.time, by: rec.decided.by, text: `Tiles record: owner says ${rec.decision}.` });
  if (rec?.status === "deemed_accepted") log.push({ at: rec.deemedAcceptOn, text: "Tiles record deemed accepted (no action by the 14th)." });
  if (rec?.portalDone) log.push({ at: rec.portalDone.on, time: rec.portalDone.time, by: rec.portalDone.by, text: "Tiles record: action taken on the GST portal (IMS)." });
  if (state.callChosen) log.push({ at: state.callChosen.on, time: state.callChosen.time, by: state.callChosen.by, text: "0457: owner called the supplier." });
  for (const [flagId, dec] of Object.entries(state.caDecisions)) {
    const opt = flags.find((f) => f.id === flagId)?.options?.find((o) => o.id === dec.option);
    log.push({ at: dec.on, time: dec.time, by: dec.by, text: `${flagId}: ${opt?.label ?? dec.option}${dec.note ? ` · “${dec.note}”` : ""}` });
  }
  for (const [caseId, closed] of Object.entries(state.caseClosed ?? {})) {
    log.push({ at: closed.on, time: closed.time, by: closed.by, text: `${caseId}: closed · “${closed.note}”` });
  }
  if (state.signedOff) log.push({ at: state.signedOff.on, time: state.signedOff.time, by: state.signedOff.by, text: `November signed off${state.signedOff.note ? ` · “${state.signedOff.note}”` : ""}.` });
  log.sort((a, b) => (a.at + (a.time ?? "")).localeCompare(b.at + (b.time ?? "")));

  return { flags, log };
}
