/**
 * The agentic layer of the snapshot (P3): plan, feed, proposals and learned rules, as of a date.
 *
 * Pure, like the rest of the snapshot: the same taps and the same date always give the same
 * result, so stepping back and forth through the demo is stable (S2 decision D7 does the same
 * on the server by replaying stored runs). Shapes follow PR #46.
 */
import type {
  ChaseCase,
  Decided,
  FeedItem,
  IsoDate,
  LearnedRule,
  PlanItem,
  Proposal,
  UnknownRecordCase,
} from "@/lib/story/types";
import { CHASE_CASE_ID, CHASE_DATES as D, PEOPLE, RATE_CASE } from "../sample/sri-murugan";
import { A117_QUESTION_ON, PLAN_RUNS, RULE_DEFS, RULE_KAVERI_ID, RULE_TILES_ID } from "../sample/sri-murugan-agent";
import { messageKey, type Stamp, type StoryState } from "./store";
import { supplierMessage } from "./supplier-messages";

const OWNER = PEOPLE.find((p) => p.role === "owner")!;
const A117 = "hosur-007";
const SOURCE = "Sample story (sri-murugan-agent.ts); clock times ASSUMED";

const decided = (s: { by: string; on: string; time?: string }): Decided => ({ by: s.by, on: s.on, time: s.time ?? "" });

export interface AgentLayer {
  plan: PlanItem[];
  feed: FeedItem[];
  proposals: Proposal[];
  learnedRules: LearnedRule[];
}

export function agentLayerAt(
  state: StoryState,
  asOf: IsoDate,
  chase: ChaseCase,
  unknown: UnknownRecordCase | null
): AgentLayer {
  const seen = (date: string) => date <= asOf;
  const opened1 = state.opened[messageKey(CHASE_CASE_ID, 1)];
  const opened2 = state.opened[messageKey(CHASE_CASE_ID, 2)];
  const rateAsked = state.opened[messageKey(RATE_CASE.id, 1)];
  const useAnswer = state.corrections[`${A117}#use`];
  const tilesRule = state.rules[RULE_TILES_ID];
  const kaveriRule = state.rules[RULE_KAVERI_ID];

  // ---------- Plan ----------
  const plan: PlanItem[] = PLAN_RUNS.map((r) => ({
    ...r,
    status: seen(r.dueOn) ? "done" : "due",
    ranOn: seen(r.dueOn) ? r.dueOn : undefined,
  }));

  // ---------- Feed ----------
  const agent = (id: string) => ({ type: "agent" as const, id });
  const person = (id: string) => ({ type: "person" as const, id });
  const feed: FeedItem[] = [
    { id: "f-ims-08", at: "2026-12-08", time: "09:05", kind: "returns_matched", actor: agent("EXCEPTION"), summary: "Matched November bills with suppliers' IMS filings", decisionId: "d-ims-08", evidenceRefs: ["upload-ims-nov"], level: "L0" },
    { id: "f-0457-flag", at: "2026-12-08", time: "09:06", kind: "mismatch_found", actor: agent("EXCEPTION"), summary: "Bill 0457 (Nandi Paint) missing from the supplier's filing", caseId: CHASE_CASE_ID, decisionId: "d-0457-flag", evidenceRefs: ["hosur-013"], level: "L0" },
    { id: "f-a117-gstin", at: "2026-12-08", time: "09:06", kind: "mismatch_found", actor: agent("EXCEPTION"), summary: "Bill A-117 (Kaveri): supplier GSTIN fails its check character", decisionId: "d-a117-gstin", evidenceRefs: [A117], level: "L0" },
    { id: "f-0457-draft-1", at: D.chaseOn, time: "08:00", kind: "message_drafted", actor: agent("RESOLUTION"), summary: "Drafted a Kannada reminder to Nandi Paint for bill 0457", caseId: CHASE_CASE_ID, decisionId: "d-0457-draft-1", evidenceRefs: ["round-1"], level: "L2" },
    { id: "f-cement-read", at: D.chaseOn, time: "11:20", kind: "bill_read", actor: agent("DOCUMENT"), summary: "Read Kaveri bill A-045 from Karthik's photo", decisionId: "d-cement-read", evidenceRefs: [RATE_CASE.billId], level: "L0" },
    { id: "f-cement-flag", at: D.chaseOn, time: "11:20", kind: "mismatch_found", actor: agent("EXCEPTION"), summary: "Bill A-045: cement at 28%, rate list 18%; held", caseId: RATE_CASE.id, decisionId: "d-cement-read", evidenceRefs: [RATE_CASE.billId], level: "L0" },
    { id: "f-tiles-flag", at: "2026-12-10", time: "09:00", kind: "mismatch_found", actor: agent("EXCEPTION"), summary: "A tiles record on the GSTIN with no bill in the books", caseId: "ims-tiles", decisionId: "d-tiles-ims", evidenceRefs: ["upload-ims-nov-refresh"], level: "L0" },
    { id: "f-0457-carried", at: D.cutoff, time: "23:59", kind: "figures_updated", actor: agent("WATCHER"), summary: "Nandi missed the GSTR-1 cut-off; ₹9,000 carried to January", caseId: CHASE_CASE_ID, decisionId: "d-0457-carried", evidenceRefs: ["carried"], level: "L0" },
    { id: "f-2b-14", at: D.firstCheckOn, time: "09:00", kind: "figures_updated", actor: agent("WATCHER"), summary: "November figures final from the GSTR-2B", decisionId: "d-2b-14", evidenceRefs: ["final"], level: "L0" },
    { id: "f-0457-draft-2", at: D.rechaseOn, time: "08:00", kind: "message_drafted", actor: agent("RESOLUTION"), summary: "Drafted the second reminder to Nandi Paint", caseId: CHASE_CASE_ID, decisionId: "d-0457-draft-2", evidenceRefs: ["round-2"], level: "L2" },
    { id: "f-0457-verified", at: D.verifiedOn, time: "09:00", kind: "case_verified", actor: agent("WATCHER"), summary: "Bill 0457 is in the December GSTR-2B; ₹9,000 credit back", caseId: CHASE_CASE_ID, decisionId: "d-0457-verified", evidenceRefs: ["upload-2b-dec"], level: "L0" },
  ];

  // What people did, from the taps (each recorded with who and when).
  const acted = (id: string, s: Stamp, what: string, caseId?: string, extra: string[] = []) =>
    feed.push({ id, at: s.on, time: s.time, kind: "person_acted", actor: person(s.by), summary: `${s.by}: ${what}`, caseId, evidenceRefs: [what, ...extra], level: "L2" });
  for (const [key, s] of Object.entries(state.opened)) acted(`p-open-${key}`, s, "message_opened", key.split("#")[0]);
  for (const [key, s] of Object.entries(state.sent)) acted(`p-sent-${key}`, s, "message_sent", key.split("#")[0]);
  if (unknown?.decided && unknown.decision) {
    const d = unknown.decided;
    feed.push({ id: "p-tiles-decided", at: d.on, time: d.time, kind: "person_acted", actor: person(d.by), summary: `${d.by}: unknown_decided ${unknown.decision}`, caseId: unknown.id, evidenceRefs: ["unknown_decided", unknown.decision], level: "L2" });
  }
  if (unknown?.portalDone) {
    const d = unknown.portalDone;
    feed.push({ id: "p-tiles-portal", at: d.on, time: d.time, kind: "person_acted", actor: person(d.by), summary: `${d.by}: portal_action_recorded`, caseId: unknown.id, evidenceRefs: ["portal_action_recorded"], level: "L2" });
  }
  if (state.captureConfirmed) acted("p-capture", state.captureConfirmed, "capture_confirmed", RATE_CASE.id);
  if (useAnswer) acted("p-a117-use", useAnswer, "capture_corrected", undefined, [A117, useAnswer.value]);
  for (const [ruleId, r] of Object.entries(state.rules)) {
    if (r.status === "active") {
      feed.push({ id: `f-learned-${ruleId}`, at: r.on, time: r.time, kind: "rule_learned", actor: agent(ruleId === RULE_TILES_ID ? "EXCEPTION" : "RESOLUTION"), summary: `Remembered: ${RULE_DEFS[ruleId as keyof typeof RULE_DEFS]?.title ?? ruleId}`, ruleId, decisionId: ruleId === RULE_TILES_ID ? "d-rule-tiles" : "d-rule-kaveri", evidenceRefs: [], level: "L1" });
    }
  }
  // The tiles rule at work: once it is active and A-117's tiles are for the shop floor, the bill
  // goes to the CA. Reversible (L1): "Done. Undo?"
  if (tilesRule?.status === "active" && useAnswer?.value === "shop_floor") {
    const later = tilesRule.on > useAnswer.on || (tilesRule.on === useAnswer.on && tilesRule.time > useAnswer.time) ? tilesRule : useAnswer;
    const undone = state.undone["f-a117-to-ca"];
    feed.push({
      id: "f-a117-to-ca",
      at: later.on,
      time: later.time,
      kind: "rule_applied",
      actor: agent("EXCEPTION"),
      summary: "Used the tiles rule: bill A-117 put in the CA's list to check (inside the app)",
      decisionId: "d-rule-tiles",
      ruleId: RULE_TILES_ID,
      evidenceRefs: [A117],
      level: "L1",
      undone: undone ? decided(undone) : undefined,
    });
  }

  const visibleFeed = feed
    .filter((f) => seen(f.at))
    .sort((a, b) => (a.at + (a.time ?? "")).localeCompare(b.at + (b.time ?? "")));

  // ---------- Proposals (L2: a person approves, with who and when) ----------
  const proposals: Proposal[] = [];
  const recorded = (id: string): Pick<Proposal, "status" | "decided"> | null => {
    const p = state.proposals[id];
    return p ? { status: p.status, decided: decided(p) } : null;
  };
  const kn1 = supplierMessage("chase-1", "kn");
  const kn2 = supplierMessage("chase-2", "kn");
  if (seen(D.chaseOn)) {
    // After the cut-off the story has the owner sending the first reminder on the chase day
    // (the chase timeline does the same), so its approval is the story's, not a tap.
    const assumedSent = chase.stage !== "chase_now" ? { status: "approved" as const, decided: { by: OWNER.id, on: D.chaseOn, time: "" } } : null;
    const status = opened1 ? { status: "approved" as const, decided: decided(opened1) } : (recorded("prop-0457-1") ?? assumedSent);
    if (status || chase.stage === "chase_now") {
      proposals.push({ id: "prop-0457-1", at: D.chaseOn, agent: "RESOLUTION", kind: "send_chase", caseId: CHASE_CASE_ID, why: "Bill 0457 missing from Nandi's filing; cut-off 11 Dec", decisionId: "d-0457-draft-1", draft: { lang: "kn", text: kn1.body, factLine: kn1.factLine, templateId: "p-chase-01.kn" }, approverRoles: ["owner"], status: "pending", ...status });
    }
  }
  if (chase.stage !== "chase_now") {
    const status = opened2 ? { status: "approved" as const, decided: decided(opened2) } : recorded("prop-0457-2");
    if (status || chase.stage === "missed") {
      proposals.push({ id: "prop-0457-2", at: D.cutoff, agent: "RESOLUTION", kind: "send_chase", caseId: CHASE_CASE_ID, why: "Missed the November cut-off; next cut-off 11 Jan", decisionId: "d-0457-draft-2", draft: { lang: "kn", text: kn2.body, factLine: kn2.factLine, templateId: "p-chase-02.kn" }, approverRoles: ["owner"], status: "pending", ...status });
    }
  }
  if (unknown) {
    const answered = unknown.decided
      ? { status: unknown.decision === "reject" ? ("approved" as const) : ("skipped" as const), decided: decided(unknown.decided) }
      : recorded("prop-tiles-ims");
    proposals.push({ id: "prop-tiles-ims", at: unknown.seenOn, agent: "EXCEPTION", kind: "ims_action", caseId: unknown.id, why: "No bill in the books for this record; suggest reject", decisionId: "d-tiles-ims", approverRoles: ["owner"], status: "pending", ...answered });
  }
  if (seen(A117_QUESTION_ON)) {
    proposals.push({
      id: "prop-a117-use",
      at: A117_QUESTION_ON,
      agent: "EXCEPTION",
      kind: "confirm_reading",
      why: "Floor tiles on A-117: the bill does not say if they are stock or for the shop floor",
      decisionId: "d-a117-use",
      approverRoles: ["owner", "bookkeeper"],
      status: useAnswer ? "approved" : "pending",
      decided: useAnswer ? decided(useAnswer) : undefined,
      question: { billId: A117, field: "use", options: ["for_sale", "shop_floor"], answer: useAnswer?.value },
    });
    proposals.push(ruleProposal("prop-rule-tiles", RULE_TILES_ID, RULE_DEFS[RULE_TILES_ID].proposedOn, "d-rule-tiles", tilesRule));
  }
  if (rateAsked) proposals.push(ruleProposal("prop-rule-kaveri", RULE_KAVERI_ID, rateAsked.on, "d-rule-kaveri", kaveriRule));

  // ---------- Learned rules ----------
  const learnedRules: LearnedRule[] = [];
  const ruleAt = (id: typeof RULE_TILES_ID | typeof RULE_KAVERI_ID, proposedOn: string, r: StoryState["rules"][string] | undefined) => {
    const def = RULE_DEFS[id];
    learnedRules.push({
      id,
      version: 1,
      title: def.title,
      scope: def.scope,
      effect: def.effect,
      changesTaxOutcome: false,
      status: r ? (r.status === "active" ? "active" : "declined") : "proposed",
      proposedOn,
      proposedFrom: def.proposedFrom,
      acceptedBy: r?.status === "active" ? decided(r) : undefined,
      caApprovedBy: r?.caApproved ? decided(r.caApproved) : undefined,
      source: SOURCE,
    });
  };
  if (seen(A117_QUESTION_ON)) ruleAt(RULE_TILES_ID, RULE_DEFS[RULE_TILES_ID].proposedOn, tilesRule);
  if (rateAsked) ruleAt(RULE_KAVERI_ID, rateAsked.on, kaveriRule);

  return { plan, feed: visibleFeed, proposals: proposals.filter((p) => seen(p.at)), learnedRules };
}

function ruleProposal(id: string, ruleId: string, at: string, decisionId: string, r: StoryState["rules"][string] | undefined): Proposal {
  return {
    id,
    at,
    agent: ruleId === RULE_TILES_ID ? "EXCEPTION" : "RESOLUTION",
    kind: "remember_rule",
    ruleId,
    why: RULE_DEFS[ruleId as keyof typeof RULE_DEFS].title,
    decisionId,
    approverRoles: [OWNER.role],
    status: r ? (r.status === "active" ? "approved" : "skipped") : "pending",
    decided: r ? decided(r) : undefined,
  };
}
