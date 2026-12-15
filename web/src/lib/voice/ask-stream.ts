import type { Answer, AskTraceStep, Lang, StorySnapshot } from "../story/types";

export interface ParsedSseEvent {
  event: string;
  data: string;
}

/**
 * Incrementally parses `\n\n`-delimited SSE blocks from a streaming chunk buffer,
 * returning parsed events and any trailing incomplete fragment.
 */
export function consumeSseChunk(
  buffer: string,
  chunk: string
): { events: ParsedSseEvent[]; rest: string } {
  const combined = (buffer + chunk).replace(/\r\n/g, "\n");
  const parts = combined.split("\n\n");
  const rest = parts.pop() ?? "";
  const events: ParsedSseEvent[] = [];

  for (const block of parts) {
    if (!block.trim()) continue;
    let eventName = "message";
    const dataLines: string[] = [];
    for (const line of block.split("\n")) {
      if (line.startsWith(":")) continue;
      if (line.startsWith("event:")) {
        eventName = line.slice("event:".length).trim() || "message";
      } else if (line.startsWith("data:")) {
        dataLines.push(line.slice("data:".length).trimStart());
      }
    }
    if (dataLines.length > 0) {
      events.push({ event: eventName, data: dataLines.join("\n") });
    }
  }

  return { events, rest };
}

/** Merge a newly arrived SSE AskTraceStep into the ordered per-turn trace list. */
export function mergeTraceStep(
  current: AskTraceStep[],
  incoming: AskTraceStep
): AskTraceStep[] {
  const idx = current.findIndex((item) => item.id === incoming.id);
  if (idx === -1) return [...current, incoming];
  const next = [...current];
  next[idx] = { ...current[idx], ...incoming };
  return next;
}

/** Build deterministic trace steps for Door A ("mock") Prototype turns. */
export function buildMockTraceSteps(
  story: StorySnapshot,
  answer: Answer,
  lang: Lang
): AskTraceStep[] {
  const facts = answer.aiWritten.facts.slice(0, 6).map((f) => ({
    ref: f.ref,
    label: f.label,
    value: f.value,
  }));
  if (answer.refused) {
    return [
      { id: "scope_guard", status: "done", passed: false, reason: answer.refused.reason },
    ];
  }
  return [
    { id: "scope_guard", status: "done", passed: true },
    {
      id: "retrieve_snapshot",
      status: "done",
      period: story.month.period,
      bills: story.bills.length,
      cases: story.cases.length,
      proposals: story.proposals?.length ?? 0,
    },
    {
      id: "facts_retrieved",
      status: "done",
      totalFacts: facts.length,
      facts,
    },
    {
      id: "draft_model",
      status: "done",
      runtime: "local",
      model: answer.aiWritten.model,
      provider: answer.aiWritten.provider,
      fallback: answer.aiWritten.fallback,
    },
    {
      id: "verifier",
      status: "done",
      passed: true,
      checks: { schema_ok: true, citations_valid: true, linter_ok: true },
      period: lang,
    },
  ];
}
