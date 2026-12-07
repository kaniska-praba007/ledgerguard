import { ENV } from "@/lib/env";
import { markMockProcessStarted } from "@/lib/mock/process-state";

/**
 * Matches backend/app/api/models/documents.py.
 * TODO(PR-#32): Replace with generated OpenAPI types from src/lib/api-types.ts via `just types`.
 */
export interface DocumentOut {
  id: number;
  client_id: number;
  sha256: string;
  mime: string;
  size: number;
  original_filename: string;
  channel: string;
  uploaded_at: string;
}

export interface UploadResponse {
  document: DocumentOut;
  duplicate_of: number | null;
}

export interface UploadBatchResponse {
  items: UploadResponse[];
}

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

export function buildApiUrl(
  path: string,
  extraParams?: Record<string, string | number | undefined>
): string {
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  const url = new URL(`${ENV.apiUrl}${normalizedPath}`);
  url.searchParams.set("client_id", ENV.demoClientId);
  if (extraParams) {
    for (const [key, value] of Object.entries(extraParams)) {
      if (value !== undefined) {
        url.searchParams.set(key, String(value));
      }
    }
  }
  return url.toString();
}

async function parseErrorDetail(res: Response): Promise<string> {
  try {
    const body = (await res.json()) as { detail?: unknown };
    if (typeof body.detail === "string") return body.detail;
  } catch {
    // Fall back to status text below.
  }
  return res.statusText || `HTTP ${res.status}`;
}

export async function listDocuments(): Promise<DocumentOut[]> {
  const res = await fetch(buildApiUrl("/documents"), {
    cache: "no-store",
  });
  if (!res.ok) {
    throw new ApiError(res.status, await parseErrorDetail(res));
  }
  return (await res.json()) as DocumentOut[];
}

export async function getDocument(documentId: number): Promise<DocumentOut> {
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

/**
 * Triggers document processing for a newly uploaded document.
 * In "partial" / "true" mock mode (before backend PR #32 merges), records local
 * processing state without inventing /process or /results response types.
 */
export async function triggerProcessDocument(
  documentId: number
): Promise<{ mocked: boolean }> {
  if (ENV.useMock !== "false") {
    markMockProcessStarted(documentId);
    return { mocked: true };
  }

  const res = await fetch(buildApiUrl(`/documents/${documentId}/process`), {
    method: "POST",
  });
  if (!res.ok) {
    throw new ApiError(res.status, await parseErrorDetail(res));
  }
  return { mocked: false };
}
