const STORAGE_KEY = "ledgerguard:mock-processed-doc-ids";

const inMemoryProcessedIds = new Set<number>();

function readStoredIds(): Set<number> {
  if (typeof window === "undefined") {
    return inMemoryProcessedIds;
  }
  try {
    const raw = window.sessionStorage.getItem(STORAGE_KEY);
    if (!raw) return inMemoryProcessedIds;
    const parsed = JSON.parse(raw);
    if (Array.isArray(parsed)) {
      for (const id of parsed) {
        if (typeof id === "number") inMemoryProcessedIds.add(id);
      }
    }
  } catch {
    // Ignore storage read errors in restricted browsers.
  }
  return inMemoryProcessedIds;
}

export function markMockProcessStarted(documentId: number): void {
  const ids = readStoredIds();
  ids.add(documentId);
  if (typeof window !== "undefined") {
    try {
      window.sessionStorage.setItem(STORAGE_KEY, JSON.stringify([...ids]));
    } catch {
      // Ignore storage write errors.
    }
  }
}

export function hasMockProcessStarted(documentId: number): boolean {
  return readStoredIds().has(documentId);
}
