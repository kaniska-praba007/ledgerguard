import type { components } from "@/lib/api-types";

type DocumentOut = components["schemas"]["DocumentOut"];
type ResultsOut = components["schemas"]["ResultsOut"];
type ProcessResponse = components["schemas"]["ProcessResponse"];
type UploadBatchResponse = components["schemas"]["UploadBatchResponse"];

const STORAGE_KEY = "ledgerguard:offline-mock-docs";

interface OfflineState {
  nextId: number;
  docs: DocumentOut[];
  processedIds: number[];
}

function readState(): OfflineState {
  const fallback: OfflineState = { nextId: 1, docs: [], processedIds: [] };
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

export function offlineHasProcessed(documentId: number): boolean {
  return readState().processedIds.includes(documentId);
}

export function offlineProcessDocument(documentId: number): ProcessResponse {
  const state = readState();
  if (!state.processedIds.includes(documentId)) {
    state.processedIds.push(documentId);
    writeState(state);
  }
  return {
    document_id: documentId,
    doc_type: "INVOICE",
    extraction_id: null,
    decision_id: `offline-${documentId}`,
    proposed_action: "NO_ACTION",
    confidence: "UNCERTAIN",
    rule_results: [],
  };
}

export function offlineGetResults(documentId: number): ResultsOut | null {
  if (!offlineHasProcessed(documentId)) return null;
  return {
    document_id: documentId,
    doc_type: "INVOICE",
    extraction_id: null,
    extraction_version: null,
    decision_id: `offline-${documentId}`,
    processed_at: new Date().toISOString(),
    fields: {},
    rule_results: [],
  };
}
