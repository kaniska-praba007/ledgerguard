import type { components } from "../api-types";
import type {
  Bill,
  Case,
  CaseEvent,
  ChaseCase,
  DecisionView,
  FeedItem,
  Proposal,
  RateCase,
  StorySnapshot,
  UnknownRecordCase,
  UploadRecord,
} from "./types";

export type DecisionCardOut = components["schemas"]["DecisionCardOut"];
export type DocumentOut = components["schemas"]["DocumentOut"];
export type ResultsOut = components["schemas"]["ResultsOut"];
export type ExtractionOut = components["schemas"]["ExtractionOut"];

export interface AuditVerifyResult {
  chain: string;
  ok: boolean;
  events: number;
  firstBreak?: { seq: number; eventType: string; reason: string } | null;
}

export type TraceTarget =
  | { kind: "case"; caseId: string }
  | { kind: "feed"; feedId: string };

export interface ResolvedTraceContext {
  target: TraceTarget;
  caseItem?: Case;
  bill?: Bill;
  upload?: UploadRecord;
  focusFeedItem?: FeedItem;
  feedItems: FeedItem[];
  proposals: Proposal[];
  decisionIds: string[];
}

export interface TraceFactRow {
  kind:
    | "channel"
    | "uploadedBy"
    | "uploadedOn"
    | "fileHash"
    | "docType"
    | "sampleDirect"
    | "recon2b"
    | "exceptionType"
    | "amountAtStake"
    | "agent"
    | "autonomy"
    | "whyReason"
    | "execution"
    | "verifierSummary"
    | "approvedBy"
    | "decisionHash"
    | "prevHash"
    | "auditChain";
  value: string;
  meta?: string;
  tone?: "default" | "good" | "warn" | "bad" | "mono";
}

export interface TraceFieldRow {
  field: string;
  value: string;
  confidencePct: number;
  uncertain: boolean;
}

export interface TraceRuleRow {
  ruleId: string;
  status: string;
  packId?: string;
  packVersion?: number;
  packStatus?: string;
  message?: string;
  hedged?: boolean;
}

export interface TraceVerifierItem {
  key:
    | "arithmetic_recomputed"
    | "schema_ok"
    | "citations_valid"
    | "action_in_allowed_set"
    | "linter_ok";
  ok: boolean;
}

export type TraceStepKind =
  | "received"
  | "reader"
  | "rules"
  | "decision"
  | "verifier"
  | "approval_audit";

export interface TraceStep {
  id: string;
  kind: TraceStepKind;
  titleKey: string;
  titleParams?: Record<string, string | number>;
  subtitle?: string;
  timestamp?: string;
  statusTone: "done" | "waiting" | "escalated" | "failed";
  facts: TraceFactRow[];
  extractedFields?: TraceFieldRow[];
  rules?: TraceRuleRow[];
  verifierChecks?: TraceVerifierItem[];
  aiWritten?: DecisionView["explanation"];
  templateId?: string;
}

export interface BuildAgentTraceInput {
  story: StorySnapshot;
  context: ResolvedTraceContext;
  decisions: Record<string, DecisionView | undefined>;
  cards: Record<string, DecisionCardOut | undefined>;
  document?: DocumentOut | null;
  results?: ResultsOut | null;
  extractions?: ExtractionOut[];
  auditVerify?: AuditVerifyResult | null;
  mockActive: boolean;
}

export const AUTONOMY_KEY_BY_LEVEL: Record<string, "L0" | "L1" | "L2" | "L3"> = {
  L0: "L0",
  L1: "L1",
  L2: "L2",
  L3: "L3",
};

export function shortHash(hash: string | null | undefined): string {
  if (!hash) return "";
  if (hash.length <= 20) return hash;
  return `${hash.slice(0, 12)}…${hash.slice(-8)}`;
}

export function isCodeOnlyStep(
  promptId?: string | null,
  modelName?: string | null
): boolean {
  if (!modelName || modelName === "none" || modelName === "synthetic-manifest") {
    return true;
  }
  if (promptId && promptId.includes("-note-")) {
    return true;
  }
  return false;
}

function rupeesDisplay(raw: string): string {
  const num = Number(raw);
  if (!Number.isFinite(num)) return `₹${raw}`;
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: raw.includes(".") && !raw.endsWith(".00") ? 2 : 0,
  }).format(num);
}

function personDisplay(story: StorySnapshot, id?: string | null): string {
  if (!id) return "";
  return story.people.find((p) => p.id === id)?.name ?? id;
}

export function resolveTraceContext(
  story: StorySnapshot,
  target: TraceTarget
): ResolvedTraceContext {
  const focusFeedItem =
    target.kind === "feed"
      ? (story.feed ?? []).find((f) => f.id === target.feedId)
      : undefined;

  const caseId =
    target.kind === "case"
      ? target.caseId
      : focusFeedItem?.caseId ?? undefined;
  const caseItem = caseId ? story.cases.find((c) => c.id === caseId) : undefined;

  let bill: Bill | undefined;
  if (caseItem && "billId" in caseItem) {
    bill = story.bills.find((b) => b.id === caseItem.billId);
  }
  if (!bill && focusFeedItem?.params?.billId) {
    bill = story.bills.find((b) => b.id === focusFeedItem.params?.billId);
  }
  if (!bill && focusFeedItem) {
    bill = story.bills.find((b) => focusFeedItem.evidenceRefs.includes(b.id));
  }

  const refSet = new Set<string>(focusFeedItem?.evidenceRefs ?? []);
  if (caseItem) {
    for (const ev of ("events" in caseItem ? caseItem.events : undefined) ?? []) {
      if (ev.evidenceRef) refSet.add(ev.evidenceRef);
    }
  }
  const upload =
    (story.uploads ?? []).find((u) => refSet.has(u.id)) ??
    (caseItem?.kind === "unknown_record"
      ? (story.uploads ?? []).find((u) => u.kind === "IMS_2A_VIEW" && u.at === caseItem.seenOn)
      : undefined);

  const feedItems =
    target.kind === "feed" && !caseItem
      ? focusFeedItem
        ? [focusFeedItem]
        : []
      : (story.feed ?? []).filter((f) => {
          if (caseItem && f.caseId === caseItem.id) return true;
          if (bill && (f.params?.billId === bill.id || f.evidenceRefs.includes(bill.id))) {
            return true;
          }
          return false;
        });

  const proposals = (story.proposals ?? []).filter((p) => {
    if (caseItem && p.caseId === caseItem.id) return true;
    if (bill && p.params?.billId === bill.id) return true;
    return false;
  });

  const decisionIds: string[] = [];
  const addId = (id?: string) => {
    if (id && !decisionIds.includes(id)) decisionIds.push(id);
  };

  if (target.kind === "feed") {
    addId(focusFeedItem?.decisionId);
  }
  for (const f of feedItems) addId(f.decisionId);
  for (const p of proposals) addId(p.decisionId);
  if (caseItem && "events" in caseItem && Array.isArray(caseItem.events)) {
    for (const ev of caseItem.events as (CaseEvent & { decisionId?: string })[]) {
      addId(ev.decisionId);
    }
  }

  return {
    target,
    caseItem,
    bill,
    upload,
    focusFeedItem,
    feedItems,
    proposals,
    decisionIds,
  };
}

function isChaseResolved(c: ChaseCase): boolean {
  return c.stage === "closed" || Boolean(c.verifiedOn);
}

export function buildAgentTraceSteps(input: BuildAgentTraceInput): TraceStep[] {
  const {
    story,
    context,
    decisions,
    cards,
    document,
    results,
    extractions,
    auditVerify,
    mockActive,
  } = input;
  const { caseItem, bill, upload, feedItems, proposals, decisionIds } = context;
  const steps: TraceStep[] = [];

  // 1. Received / original evidence file
  const fileHash = document?.sha256 ?? bill?.sha256;
  const receivedFacts: TraceFactRow[] = [];
  if (document?.channel) {
    receivedFacts.push({ kind: "channel", value: document.channel });
  }
  if (upload?.by) {
    receivedFacts.push({ kind: "uploadedBy", value: personDisplay(story, upload.by) });
  }
  const uploadedAt = document?.uploaded_at ?? upload?.at ?? bill?.invoiceDate;
  if (uploadedAt) {
    receivedFacts.push({ kind: "uploadedOn", value: uploadedAt });
  }
  if (fileHash) {
    receivedFacts.push({
      kind: "fileHash",
      value: shortHash(fileHash),
      meta: fileHash,
      tone: "mono",
    });
  }
  if (receivedFacts.length > 0 && (bill || upload || document)) {
    steps.push({
      id: "step-received",
      kind: "received",
      titleKey: "steps.receivedTitle",
      subtitle: bill
        ? `${bill.invoiceNumber} · ${rupeesDisplay(bill.total)}`
        : upload?.fileName ?? document?.original_filename,
      timestamp: uploadedAt,
      statusTone: "done",
      facts: receivedFacts,
    });
  }

  // 2. Document reader & classifier
  const isSampleBill =
    document?.channel === "sample" || (Boolean(bill) && bill?.badge === "SAMPLE" && !results);
  if (bill || document || results) {
    if (isSampleBill) {
      steps.push({
        id: "step-reader",
        kind: "reader",
        titleKey: "steps.readerTitle",
        subtitle: bill ? bill.invoiceNumber : document?.original_filename,
        statusTone: "done",
        facts: [{ kind: "sampleDirect", value: "sample" }],
      });
    } else if (!mockActive && (results || (extractions && extractions.length > 0))) {
      const latestExtraction = extractions?.[extractions.length - 1];
      const docType = results?.doc_type ?? latestExtraction?.doc_type;
      const rawFields = results?.fields ?? latestExtraction?.fields ?? {};
      const extractedFields: TraceFieldRow[] = [];
      for (const [name, entry] of Object.entries(rawFields)) {
        if (!entry || name === "line_items") continue;
        if (entry.value === null || entry.value === undefined || typeof entry.value !== "string") {
          continue;
        }
        extractedFields.push({
          field: name,
          value: entry.value,
          confidencePct: Math.round(entry.confidence * 100),
          uncertain: Boolean(entry.uncertain),
        });
      }
      const readerFacts: TraceFactRow[] = [];
      if (docType) {
        readerFacts.push({ kind: "docType", value: docType });
      }
      if (latestExtraction) {
        const isCode = isCodeOnlyStep(latestExtraction.prompt_version, latestExtraction.model_name);
        readerFacts.push({
          kind: "execution",
          value: isCode ? "code_only" : latestExtraction.model_name,
        });
      }
      steps.push({
        id: "step-reader",
        kind: "reader",
        titleKey: "steps.readerTitle",
        subtitle: results?.processed_at ?? latestExtraction?.created_at,
        statusTone: extractedFields.some((f) => f.uncertain) ? "escalated" : "done",
        facts: readerFacts,
        extractedFields: extractedFields.length > 0 ? extractedFields : undefined,
      });
    }
  }

  // 3. Rule checks & 2B reconciliation (no match tier invented or shown)
  const rulesFacts: TraceFactRow[] = [];
  const ruleRows: TraceRuleRow[] = [];

  if (!isSampleBill && results?.rule_results?.length) {
    for (const rr of results.rule_results) {
      ruleRows.push({
        ruleId: rr.rule_id,
        status: rr.status,
        packId: rr.pack_ref?.id,
        packVersion: rr.pack_ref?.version,
        packStatus: rr.pack_ref?.status,
        message: rr.message,
        hedged: rr.hedged,
      });
    }
  }

  if (caseItem?.kind === "rate_mismatch") {
    const rateCase = caseItem as RateCase;
    rulesFacts.push({ kind: "exceptionType", value: "rate_mismatch", tone: "warn" });
    rulesFacts.push({
      kind: "amountAtStake",
      value: `${rupeesDisplay(rateCase.printedTax)} vs ${rupeesDisplay(rateCase.ruleTax)}`,
      tone: "warn",
    });
    if (!ruleRows.some((r) => r.packId === rateCase.rulePack.id)) {
      ruleRows.push({
        ruleId: "TAX_RATE",
        status: rateCase.status === "closed" ? "CLOSED" : "FAIL",
        packId: rateCase.rulePack.id,
        packVersion: rateCase.rulePack.version,
        packStatus: rateCase.rulePack.status,
        message: rateCase.rulePack.citation,
        hedged: rateCase.rulePack.status !== "VERIFIED",
      });
    }
  } else if (caseItem?.kind === "supplier_chase") {
    const chase = caseItem as ChaseCase;
    const closed = isChaseResolved(chase);
    rulesFacts.push({ kind: "exceptionType", value: "supplier_chase", tone: closed ? "good" : "warn" });
    rulesFacts.push({
      kind: "amountAtStake",
      value: rupeesDisplay(chase.amountAtStake),
      tone: closed ? "good" : "warn",
    });
    rulesFacts.push({
      kind: "recon2b",
      value: closed ? "verified_in_2b" : "not_in_2b",
      tone: closed ? "good" : "warn",
    });
  } else if (caseItem?.kind === "unknown_record") {
    const rec = caseItem as UnknownRecordCase;
    rulesFacts.push({ kind: "exceptionType", value: "unknown_record", tone: "warn" });
    rulesFacts.push({
      kind: "amountAtStake",
      value: rupeesDisplay(rec.tax),
      tone: rec.portalDone ? "good" : "warn",
    });
    rulesFacts.push({ kind: "recon2b", value: "unknown_in_2b", tone: "warn" });
  }

  for (const id of decisionIds) {
    const card = cards[id];
    const packVersions = card?.inputs?.rule_pack_versions ?? {};
    for (const [packId, version] of Object.entries(packVersions)) {
      if (!ruleRows.some((r) => r.packId === packId && r.packVersion === version)) {
        ruleRows.push({
          ruleId: packId,
          status: "EVALUATED",
          packId,
          packVersion: version,
        });
      }
    }
    const view = decisions[id];
    if (view?.ruleRef && ruleRows.length === 0) {
      ruleRows.push({ ruleId: view.ruleRef, status: "RECORDED" });
    }
  }

  if (rulesFacts.length > 0 || ruleRows.length > 0) {
    steps.push({
      id: "step-rules",
      kind: "rules",
      titleKey: "steps.rulesTitle",
      statusTone:
        caseItem?.kind === "supplier_chase" && isChaseResolved(caseItem)
          ? "done"
          : caseItem?.kind === "rate_mismatch" && caseItem.status === "closed"
            ? "done"
            : "escalated",
      facts: rulesFacts,
      rules: ruleRows.length > 0 ? ruleRows : undefined,
    });
  }

  // 4. Agent step & autonomy decisions
  const renderedDecisionIds = decisionIds.length > 0 ? decisionIds : [];
  for (const id of renderedDecisionIds) {
    const view = decisions[id];
    const card = cards[id];
    if (!view && !card) continue;

    const agentName = card?.agent ?? view?.agent ?? "";
    const level = card?.autonomy_level ?? view?.autonomyLevel;
    const matchingProposal = proposals.find((p) => p.decisionId === id);
    const matchingFeed = feedItems.find((f) => f.decisionId === id);
    const rationaleText =
      matchingProposal?.why ??
      card?.rationale?.claims?.map((c) => c.text).filter(Boolean).join(" ") ??
      view?.summary;

    const decisionFacts: TraceFactRow[] = [];
    if (agentName) {
      decisionFacts.push({ kind: "agent", value: agentName });
    }
    if (level) {
      decisionFacts.push({ kind: "autonomy", value: level });
    }
    if (rationaleText) {
      decisionFacts.push({ kind: "whyReason", value: rationaleText });
    }

    if (!mockActive) {
      const promptId = view?.model?.promptId ?? card?.model?.prompt_version;
      const modelName = view?.model?.name ?? card?.model?.name;
      const runtime = view?.model?.runtime ?? card?.model?.runtime;
      const fallback = view?.model?.fallback ?? card?.model?.fallback ?? false;
      if (isCodeOnlyStep(promptId, modelName)) {
        decisionFacts.push({ kind: "execution", value: "code_only" });
      } else if (modelName) {
        const runtimeTag = runtime === "lyzr" ? "Lyzr" : runtime === "local" ? "Local" : "";
        const metaParts = [runtimeTag, fallback ? "fallback_used" : ""].filter(Boolean);
        decisionFacts.push({
          kind: "execution",
          value: modelName,
          meta: metaParts.join("|") || undefined,
        });
      }
    }

    steps.push({
      id: `step-decision-${id}`,
      kind: "decision",
      titleKey: "steps.decisionTitle",
      subtitle: matchingFeed?.summary ?? view?.summary ?? id,
      timestamp: card?.ts ?? (matchingFeed ? `${matchingFeed.at}${matchingFeed.time ? ` ${matchingFeed.time}` : ""}` : undefined),
      statusTone: (level as string) === "L2" || (level as string) === "L3" ? "escalated" : "done",
      facts: decisionFacts,
      templateId: matchingProposal?.draft?.templateId ?? view?.explanation?.templateId,
    });
  }

  // 5. Draft & verifier checks (prefer the decision carrying a raw card verifier or explanation)
  const verifierEntries = decisionIds
    .map((id) => ({ id, card: cards[id], view: decisions[id] }))
    .filter((entry) => Boolean(entry.card?.verifier || entry.view?.verifier));
  const cardWithVerifier =
    verifierEntries.find((e) => Boolean(e.card?.verifier && e.view?.explanation)) ??
    verifierEntries.find((e) => Boolean(e.card?.verifier)) ??
    verifierEntries[0];
  if (cardWithVerifier) {
    const { card, view } = cardWithVerifier;
    const verifierFacts: TraceFactRow[] = [];
    let verifierChecks: TraceVerifierItem[] | undefined;

    if (card?.verifier) {
      const v = card.verifier;
      verifierChecks = [
        { key: "arithmetic_recomputed", ok: v.arithmetic_recomputed },
        { key: "schema_ok", ok: v.schema_ok },
        { key: "citations_valid", ok: v.citations_valid },
        { key: "action_in_allowed_set", ok: v.action_in_allowed_set },
        { key: "linter_ok", ok: v.linter_ok },
      ];
    } else if (view?.verifier) {
      verifierFacts.push({
        kind: "verifierSummary",
        value: view.verifier,
        tone: view.verifier === "passed" ? "good" : "bad",
      });
    }

    const allOk = verifierChecks
      ? verifierChecks.every((c) => c.ok)
      : view?.verifier === "passed";

    steps.push({
      id: "step-verifier",
      kind: "verifier",
      titleKey: "steps.verifierTitle",
      statusTone: allOk ? "done" : "failed",
      facts: verifierFacts,
      verifierChecks,
      aiWritten: view?.explanation,
    });
  }

  // 6. Human approval & audit chain
  const approvalFacts: TraceFactRow[] = [];
  const approvalsSeen = new Set<string>();
  const addApproval = (by: string, on: string, time?: string) => {
    const key = `${by}|${on}|${time ?? ""}`;
    if (approvalsSeen.has(key)) return;
    approvalsSeen.add(key);
    const name = personDisplay(story, by);
    approvalFacts.push({
      kind: "approvedBy",
      value: time ? `${name} · ${on} ${time}` : `${name} · ${on}`,
      tone: "good",
    });
  };

  for (const id of decisionIds) {
    const app = decisions[id]?.approval;
    if (app) addApproval(app.by, app.on, app.time);
  }
  for (const p of proposals) {
    if (p.decided) addApproval(p.decided.by, p.decided.on, p.decided.time);
  }
  if (caseItem?.kind === "rate_mismatch" && caseItem.passportClosed) {
    addApproval(caseItem.passportClosed.by, caseItem.passportClosed.on, caseItem.passportClosed.time);
  }
  if (caseItem?.kind === "unknown_record" && caseItem.decided) {
    addApproval(caseItem.decided.by, caseItem.decided.on, caseItem.decided.time);
  }

  if (!mockActive) {
    const primaryCard = decisionIds.map((id) => cards[id]).find((c) => Boolean(c?.hash));
    if (primaryCard?.hash) {
      approvalFacts.push({
        kind: "decisionHash",
        value: shortHash(primaryCard.hash),
        meta: primaryCard.hash,
        tone: "mono",
      });
    }
    if (primaryCard?.prev_hash) {
      approvalFacts.push({
        kind: "prevHash",
        value: shortHash(primaryCard.prev_hash),
        meta: primaryCard.prev_hash,
        tone: "mono",
      });
    }
    if (auditVerify) {
      approvalFacts.push({
        kind: "auditChain",
        value: auditVerify.ok ? "ok" : "broken",
        meta: String(auditVerify.events),
        tone: auditVerify.ok ? "good" : "bad",
      });
    }
  }

  if (approvalFacts.length > 0) {
    steps.push({
      id: "step-approval-audit",
      kind: "approval_audit",
      titleKey: "steps.approvalTitle",
      statusTone: auditVerify && !auditVerify.ok ? "failed" : "done",
      facts: approvalFacts,
    });
  }

  return steps;
}
