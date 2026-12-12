import type { PackRef } from "@/lib/api/documents";
import { ENV } from "@/lib/env";
import type { DecisionView, IsoDate, Lang, Money, Person, StorySnapshot } from "@/lib/story/types";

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

async function storyFetchJson<T>(path: string, personId?: string): Promise<T> {
  const headers: Record<string, string> = {};
  if (personId) {
    headers["X-Person-Id"] = personId;
  }
  const res = await fetch(`${ENV.apiUrl}${path}`, {
    headers,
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

export function fetchDecision(decisionId: string, personId: string): Promise<DecisionView> {
  return storyFetchJson<DecisionView>(`/api/decisions/${encodeURIComponent(decisionId)}`, personId);
}

export async function fetchDeepHealth(): Promise<DeepHealth> {
  const res = await fetch(`${ENV.apiUrl}/health/deep`, { cache: "no-store" });
  const contentType = res.headers.get("content-type") ?? "";
  if (contentType.includes("application/json")) {
    return (await res.json()) as DeepHealth;
  }
  throw new StoryApiError(res.status, res.statusText || `HTTP ${res.status}`);
}
