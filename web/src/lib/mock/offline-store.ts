import type { components } from "@/lib/api-types";

type DocumentOut = components["schemas"]["DocumentOut"];
type ResultsOut = components["schemas"]["ResultsOut"];
type ProcessResponse = components["schemas"]["ProcessResponse"];
type UploadBatchResponse = components["schemas"]["UploadBatchResponse"];

const STORAGE_KEY = "ledgerguard:offline-mock-docs-v2";

interface OfflineState {
  nextId: number;
  docs: DocumentOut[];
  /** Document id -> when its latest mock run started (ms). */
  startedAt: Record<number, number>;
}

/** How long a mock run stays PROCESSING. */
const MOCK_READ_MS = 5_000;

function readState(): OfflineState {
  const fallback: OfflineState = { nextId: 1, docs: [], startedAt: {} };
  if (typeof window === "undefined") return fallback;
  try {
    const raw = window.sessionStorage.getItem(STORAGE_KEY);
    if (!raw) return fallback;
    return JSON.parse(raw) as OfflineState;
  } catch {
    return fallback;
  }
}

function writeState(state: OfflineState): void {
  if (typeof window === "undefined") return;
  try {
    window.sessionStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch {
    // Ignore storage errors.
  }
}

export function offlineListDocuments(): DocumentOut[] {
  return readState().docs;
}

export function offlineGetDocument(documentId: number): DocumentOut | null {
  return readState().docs.find((d) => d.id === documentId) ?? null;
}

export function offlineUploadDocuments(
  files: File[],
  clientId: number
): UploadBatchResponse {
  const state = readState();
  const items = files.map((file) => {
    const id = state.nextId++;
    const doc: DocumentOut = {
      id,
      client_id: clientId,
      sha256: id.toString(16).padStart(64, "0"),
      mime: file.type || "application/octet-stream",
      size: file.size,
      original_filename: file.name,
      channel: "web",
      uploaded_at: new Date().toISOString(),
    };
    state.docs.push(doc);
    return { document: doc, duplicate_of: null };
  });
  writeState(state);
  return { items };
}

function isReading(startedAt: number | undefined): boolean {
  return startedAt !== undefined && Date.now() - startedAt < MOCK_READ_MS;
}

/** Null stands for the API's 409: the document is already being read. */
export function offlineProcessDocument(
  documentId: number
): ProcessResponse | null {
  const state = readState();
  if (isReading(state.startedAt[documentId])) return null;
  state.startedAt[documentId] = Date.now();
  writeState(state);
  return { document_id: documentId, status: "PROCESSING" };
}

export function offlineGetResults(documentId: number): ResultsOut | null {
  const startedAt = readState().startedAt[documentId];
  if (startedAt === undefined) return null;
  const reading = isReading(startedAt);
  return {
    document_id: documentId,
    status: reading ? "PROCESSING" : "DONE",
    error: null,
    doc_type: reading ? null : "INVOICE",
    extraction_id: null,
    extraction_version: null,
    decision_id: reading ? null : `offline-${documentId}`,
    processed_at: reading ? null : new Date(startedAt).toISOString(),
    fields: {},
    rule_results: [],
  };
}
