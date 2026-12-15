import type { DocumentOut, PackRef, ResultsOut } from "@/lib/api/documents";
import type { components } from "@/lib/api-types";

export type ExtractionOut = components["schemas"]["ExtractionOut"];
import { ENV } from "@/lib/env";
import type {
  Action,
  Answer,
  AskIn,
  AskTraceStep,
  CaFlag,
  CaseEvent,
  ChannelLinkCode,
  ChannelName,
  DecisionView,
  IsoDate,
  Lang,
  Money,
  MyChannels,
  Person,
  PersonId,
  RateCase,
  StorySnapshot,
  SupplierLinkOut,
  VoiceTranscribeOut,
} from "@/lib/story/types";
import { consumeSseChunk } from "@/lib/voice/ask-stream";

export type TraceLineKind = "sale" | "return_record" | "bill" | "setoff_step" | "hold";

export interface TraceLine {
  ref: string;
  kind: TraceLineKind;
  label: string;
  igst: Money;
  cgst: Money;
  sgst: Money;
  included: boolean;
  reason: string;
}

export interface TraceFigure {
  value: Money;
  lines: TraceLine[];
  packs: PackRef[];
}

export interface FigureTrace {
  period: string;
  asOf: IsoDate;
  basis: "estimate_ims" | "final_2b";
  taxCollected: TraceFigure;
  creditConfirmed: TraceFigure;
  stuck: TraceFigure;
  toPay: TraceFigure;
  toPayIfFixed: TraceFigure;
  creditIfFixed: TraceFigure;
}

export interface Recorded {
  by: PersonId;
  at: IsoDate;
  time: string;
}

export interface ActionResult {
  snapshot: StorySnapshot;
  recorded: Recorded;
}

export interface Prefs {
  lang: Lang;
}

export interface Me {
  person: Person;
  businessIds: string[];
  prefs: Prefs;
  demo: boolean;
}

export interface DeepHealth {
  status: "ok" | "degraded";
  database: boolean;
  killSwitch: boolean;
  demoMode: boolean;
}

export class StoryApiError extends Error {
  status: number;
  detail: string;
  retryAfterSeconds?: number;

  constructor(status: number, detail: string, retryAfterSeconds?: number) {
    super(detail);
    this.name = "StoryApiError";
    this.status = status;
    this.detail = detail;
    this.retryAfterSeconds = retryAfterSeconds;
  }
}

function parseRetryAfter(header: string | null): number | undefined {
  if (!header) return undefined;
  const trimmed = header.trim();
  if (/^\d+$/.test(trimmed)) {
    return Math.max(1, Number.parseInt(trimmed, 10));
  }
  const dateMs = Date.parse(trimmed);
  if (!Number.isNaN(dateMs)) {
    return Math.max(1, Math.ceil((dateMs - Date.now()) / 1000));
  }
  return undefined;
}

async function parseErrorDetail(res: Response): Promise<string> {
  try {
    const body = (await res.json()) as { detail?: unknown };
    if (typeof body.detail === "string") return body.detail;
    if (body.detail && typeof body.detail === "object") {
      return JSON.stringify(body.detail);
    }
  } catch {
    // Fall back to status text below.
  }
  return res.statusText || `HTTP ${res.status}`;
}

export async function storyFetchJson<T>(path: string, personId?: string, init: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = {};
  if (personId) {
    headers["X-Person-Id"] = personId;
  }
  if (init.body) {
    headers["Content-Type"] = "application/json";
  }
  const res = await fetch(`${ENV.apiUrl}${path}`, {
    ...init,
    headers: { ...headers, ...(init.headers as Record<string, string> | undefined) },
    cache: "no-store",
  });
  if (!res.ok) {
    const retryAfter = res.status === 429 ? (parseRetryAfter(res.headers.get("Retry-After")) ?? 60) : undefined;
    throw new StoryApiError(res.status, await parseErrorDetail(res), retryAfter);
  }
  return (await res.json()) as T;
}

export function fetchMe(personId: string): Promise<Me> {
  return storyFetchJson<Me>("/api/me", personId);
}

export function fetchSnapshot(businessId: string, personId: string, asOf?: IsoDate): Promise<StorySnapshot> {
  const query = asOf ? `?as_of=${encodeURIComponent(asOf)}` : "";
  return storyFetchJson<StorySnapshot>(`/api/businesses/${encodeURIComponent(businessId)}/snapshot${query}`, personId);
}

export function fetchFigureTrace(
  businessId: string,
  personId: string,
  period: string,
  asOf?: IsoDate
): Promise<FigureTrace> {
  const query = asOf ? `?as_of=${encodeURIComponent(asOf)}` : "";
  return storyFetchJson<FigureTrace>(
    `/api/businesses/${encodeURIComponent(businessId)}/figures/${encodeURIComponent(period)}/trace${query}`,
    personId
  );
}

export type DecisionCardOut = components["schemas"]["DecisionCardOut"];

export function fetchDecision(decisionId: string, personId: string): Promise<DecisionView> {
  return storyFetchJson<DecisionView>(`/api/decisions/${encodeURIComponent(decisionId)}`, personId);
}

export async function fetchDecisionCard(
  decisionId: string,
  personId: string
): Promise<DecisionCardOut | null> {
  try {
    return await storyFetchJson<DecisionCardOut>(
      `/decision-cards/${encodeURIComponent(decisionId)}`,
      personId
    );
  } catch (err) {
    if (err instanceof StoryApiError && (err.status === 404 || err.status === 401)) {
      return null;
    }
    throw err;
  }
}

export function clientIdFromSnapshot(story: StorySnapshot): number | null {
  const candidates = [
    ...(story.feed ?? []).map((f) => f.decisionId),
    ...(story.proposals ?? []).map((p) => p.decisionId),
  ];
  for (const id of candidates) {
    if (!id) continue;
    const m = id.match(/^dc-(\d+)-/);
    if (m) {
      const parsed = Number.parseInt(m[1], 10);
      if (Number.isInteger(parsed) && parsed > 0) return parsed;
    }
  }
  return null;
}

export function fetchClientDocuments(clientId: number, personId: string): Promise<DocumentOut[]> {
  return storyFetchJson<DocumentOut[]>(`/documents?client_id=${clientId}`, personId);
}

export async function fetchDocumentResultsSafe(
  documentId: number,
  clientId: number,
  personId: string
): Promise<ResultsOut | null> {
  try {
    return await storyFetchJson<ResultsOut>(
      `/documents/${documentId}/results?client_id=${clientId}`,
      personId
    );
  } catch (err) {
    if (err instanceof StoryApiError && err.status === 404) {
      return null;
    }
    throw err;
  }
}

export async function fetchDocumentExtractionsSafe(
  documentId: number,
  clientId: number,
  personId: string
): Promise<ExtractionOut[]> {
  try {
    return await storyFetchJson<ExtractionOut[]>(
      `/documents/${documentId}/extractions?client_id=${clientId}`,
      personId
    );
  } catch (err) {
    if (err instanceof StoryApiError && err.status === 404) {
      return [];
    }
    throw err;
  }
}

export function postAction(
  businessId: string,
  personId: string,
  action: Action,
  asOf: IsoDate
): Promise<ActionResult> {
  const query = `?as_of=${encodeURIComponent(asOf)}`;
  return storyFetchJson<ActionResult>(
    `/api/businesses/${encodeURIComponent(businessId)}/actions${query}`,
    personId,
    { method: "POST", body: JSON.stringify(action) }
  );
}

export function fetchSupplierLink(
  caseId: string,
  personId: string,
  round: 1 | 2 = 1
): Promise<SupplierLinkOut> {
  return storyFetchJson<SupplierLinkOut>(
    `/api/cases/${encodeURIComponent(caseId)}/supplier-link?round=${round}`,
    personId
  );
}

export interface CaFlagDecision {
  option: string;
  note: string;
  by: PersonId;
  on: IsoDate;
  time: string;
}

export type LiveCaFlag = CaFlag & {
  decision?: CaFlagDecision | null;
};

export type LiveCaseEvent = CaseEvent & {
  decisionId?: string;
};

export type LiveRateCase = RateCase & {
  events?: LiveCaseEvent[];
};

export interface DemoResetOut {
  businessId: string;
}

export function postDemoReset(businessId: string, personId: string): Promise<DemoResetOut> {
  return storyFetchJson<DemoResetOut>(
    `/api/businesses/${encodeURIComponent(businessId)}/demo/reset`,
    personId,
    { method: "POST" }
  );
}

export function fetchMyChannels(personId: string): Promise<MyChannels> {
  return storyFetchJson<MyChannels>("/api/me/channels", personId);
}

export function createTelegramLink(personId: string): Promise<ChannelLinkCode> {
  return storyFetchJson<ChannelLinkCode>("/api/me/channels/telegram/link", personId, {
    method: "POST",
  });
}

export function disconnectChannel(personId: string, channel: ChannelName): Promise<MyChannels> {
  return storyFetchJson<MyChannels>(`/api/me/channels/${encodeURIComponent(channel)}`, personId, {
    method: "DELETE",
  });
}

export async function fetchDeepHealth(): Promise<DeepHealth> {
  const res = await fetch(`${ENV.apiUrl}/health/deep`, { cache: "no-store" });
  const contentType = res.headers.get("content-type") ?? "";
  if (contentType.includes("application/json")) {
    return (await res.json()) as DeepHealth;
  }
  throw new StoryApiError(res.status, res.statusText || `HTTP ${res.status}`);
}

export interface AuditBreakOut {
  seq: number;
  eventType: string;
  reason: "hash_mismatch" | "previous_hash_mismatch" | "missing_event";
}

export interface AuditVerifyOut {
  chain: string;
  ok: boolean;
  events: number;
  firstBreak?: AuditBreakOut | null;
}

export function auditVerifyUrl(chain: string): string {
  return `${ENV.apiUrl}/api/audit/verify?chain=${encodeURIComponent(chain)}`;
}

export function fetchAuditVerify(chain: string): Promise<AuditVerifyOut> {
  return storyFetchJson<AuditVerifyOut>(`/api/audit/verify?chain=${encodeURIComponent(chain)}`);
}

export function postAsk(
  businessId: string,
  personId: string,
  body: AskIn,
  asOf?: IsoDate
): Promise<Answer> {
  const query = asOf ? `?as_of=${encodeURIComponent(asOf)}` : "";
  return storyFetchJson<Answer>(
    `/api/businesses/${encodeURIComponent(businessId)}/ask${query}`,
    personId,
    { method: "POST", body: JSON.stringify(body) }
  );
}

export async function postAskStream(
  businessId: string,
  personId: string,
  body: AskIn,
  asOf: IsoDate | undefined,
  options: {
    onStep?: (step: AskTraceStep) => void;
    signal?: AbortSignal;
  } = {}
): Promise<Answer> {
  const query = asOf ? `?as_of=${encodeURIComponent(asOf)}` : "";
  const res = await fetch(
    `${ENV.apiUrl}/api/businesses/${encodeURIComponent(businessId)}/ask/stream${query}`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Person-Id": personId,
      },
      body: JSON.stringify(body),
      cache: "no-store",
      signal: options.signal,
    }
  );
  if (!res.ok) {
    const retryAfter =
      res.status === 429 ? (parseRetryAfter(res.headers.get("Retry-After")) ?? 60) : undefined;
    throw new StoryApiError(res.status, await parseErrorDetail(res), retryAfter);
  }
  if (!res.body) {
    throw new Error("Streaming response unavailable");
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let finalAnswer: Answer | null = null;

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    const chunk = decoder.decode(value, { stream: true });
    const parsed = consumeSseChunk(buffer, chunk);
    buffer = parsed.rest;
    for (const ev of parsed.events) {
      if (ev.event === "step") {
        options.onStep?.(JSON.parse(ev.data) as AskTraceStep);
      } else if (ev.event === "answer") {
        finalAnswer = JSON.parse(ev.data) as Answer;
      } else if (ev.event === "error") {
        const err = JSON.parse(ev.data) as { detail?: string };
        throw new StoryApiError(500, err.detail || "Ask stream error");
      }
    }
  }

  if (buffer.trim()) {
    const trailing = consumeSseChunk(buffer, "\n\n");
    for (const ev of trailing.events) {
      if (ev.event === "step") {
        options.onStep?.(JSON.parse(ev.data) as AskTraceStep);
      } else if (ev.event === "answer") {
        finalAnswer = JSON.parse(ev.data) as Answer;
      }
    }
  }

  if (!finalAnswer) {
    throw new Error("Ask stream ended before an answer arrived");
  }
  return finalAnswer;
}

export async function transcribeVoice(
  audio: Blob,
  filename: string,
  personId: string,
  lang: Lang,
  signal?: AbortSignal
): Promise<VoiceTranscribeOut> {
  const form = new FormData();
  form.append("file", audio, filename);
  form.append("lang", lang);
  const res = await fetch(`${ENV.apiUrl}/api/voice/transcribe`, {
    method: "POST",
    headers: { "X-Person-Id": personId },
    body: form,
    cache: "no-store",
    signal,
  });
  if (!res.ok) {
    const retryAfter =
      res.status === 429 ? (parseRetryAfter(res.headers.get("Retry-After")) ?? 60) : undefined;
    throw new StoryApiError(res.status, await parseErrorDetail(res), retryAfter);
  }
  return (await res.json()) as VoiceTranscribeOut;
}

export async function synthesizeVoice(
  text: string,
  personId: string,
  lang: Lang,
  signal?: AbortSignal
): Promise<Blob> {
  const res = await fetch(`${ENV.apiUrl}/api/voice/synthesize`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-Person-Id": personId,
    },
    body: JSON.stringify({ text, lang }),
    cache: "no-store",
    signal,
  });
  if (!res.ok) {
    const retryAfter =
      res.status === 429 ? (parseRetryAfter(res.headers.get("Retry-After")) ?? 60) : undefined;
    throw new StoryApiError(res.status, await parseErrorDetail(res), retryAfter);
  }
  return await res.blob();
}
