import type { components } from "@/lib/api-types";
import { ENV } from "@/lib/env";
import {
  offlineGetDocument,
  offlineGetResults,
  offlineListDocuments,
  offlineProcessDocument,
  offlineUploadDocuments,
} from "@/lib/mock/offline-store";

export type DocumentOut = components["schemas"]["DocumentOut"];
export type UploadResponse = components["schemas"]["UploadResponse"];
export type UploadBatchResponse = components["schemas"]["UploadBatchResponse"];
export type ProcessResponse = components["schemas"]["ProcessResponse"];
export type ResultsOut = components["schemas"]["ResultsOut"];
export type ExtractedField = components["schemas"]["ExtractedField"];
export type LineEntry = components["schemas"]["LineEntry"];
export type RuleResultView = components["schemas"]["RuleResultView"];
export type RuleStatus = components["schemas"]["RuleStatus"];
export type PackRef = components["schemas"]["PackRef"];
export type PackStatus = components["schemas"]["PackStatus"];
export type DocType = components["schemas"]["DocType"];

export const MAX_UPLOAD_BYTES = 5 * 1024 * 1024;
export const ACCEPTED_MIME_TYPES = new Set([
  "image/jpeg",
  "image/png",
  "image/webp",
  "application/pdf",
]);

export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.status = status;
    this.detail = detail;
  }
}

/**
 * Uses the same-origin Next.js rewrite `/api/backend/*` in the browser so CORS
 * never blocks requests to NEXT_PUBLIC_API_URL, and calls NEXT_PUBLIC_API_URL
 * directly on the server. Every request attaches `client_id`.
 */
export function buildApiUrl(
  path: string,
  extraParams?: Record<string, string | number | undefined>
): string {
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  const params = new URLSearchParams();
  params.set("client_id", ENV.demoClientId);
  if (extraParams) {
    for (const [key, value] of Object.entries(extraParams)) {
      if (value !== undefined) {
        params.set(key, String(value));
      }
    }
  }

  if (typeof window !== "undefined") {
    return `/api/backend${normalizedPath}?${params.toString()}`;
  }
  return `${ENV.apiUrl}${normalizedPath}?${params.toString()}`;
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

export async function listDocuments(): Promise<DocumentOut[]> {
  if (ENV.useMock === "true") {
    return offlineListDocuments();
  }
  const res = await fetch(buildApiUrl("/documents"), {
    cache: "no-store",
  });
  if (!res.ok) {
    throw new ApiError(res.status, await parseErrorDetail(res));
  }
  return (await res.json()) as DocumentOut[];
}

export async function getDocument(documentId: number): Promise<DocumentOut> {
  if (ENV.useMock === "true") {
    const doc = offlineGetDocument(documentId);
    if (!doc) throw new ApiError(404, "document not found");
    return doc;
  }
  const res = await fetch(buildApiUrl(`/documents/${documentId}`), {
    cache: "no-store",
  });
  if (!res.ok) {
    throw new ApiError(res.status, await parseErrorDetail(res));
  }
  return (await res.json()) as DocumentOut;
}

export async function uploadDocuments(
  files: File[]
): Promise<UploadBatchResponse> {
  if (ENV.useMock === "true") {
    return offlineUploadDocuments(files, Number(ENV.demoClientId) || 1);
  }
  const formData = new FormData();
  for (const file of files) {
    formData.append("files", file);
  }
  const res = await fetch(buildApiUrl("/documents"), {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    throw new ApiError(res.status, await parseErrorDetail(res));
  }
  return (await res.json()) as UploadBatchResponse;
}

export function getDocumentFileUrl(documentId: number): string {
  return buildApiUrl(`/documents/${documentId}/file`);
}

export async function processDocument(
  documentId: number
): Promise<ProcessResponse> {
  if (ENV.useMock === "true") {
    return offlineProcessDocument(documentId);
  }
  const res = await fetch(buildApiUrl(`/documents/${documentId}/process`), {
    method: "POST",
  });
  if (!res.ok) {
    throw new ApiError(res.status, await parseErrorDetail(res));
  }
  return (await res.json()) as ProcessResponse;
}

/**
 * Returns ResultsOut if the document has been processed, or null if the backend
 * reports 404 ("document has not been processed").
 */
export async function getDocumentResults(
  documentId: number
): Promise<ResultsOut | null> {
  if (ENV.useMock === "true") {
    return offlineGetResults(documentId);
  }
  const res = await fetch(buildApiUrl(`/documents/${documentId}/results`), {
    cache: "no-store",
  });
  if (res.status === 404) {
    return null;
  }
  if (!res.ok) {
    throw new ApiError(res.status, await parseErrorDetail(res));
  }
  return (await res.json()) as ResultsOut;
}
