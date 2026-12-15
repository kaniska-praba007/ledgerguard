export interface LiveDocumentContext {
  clientId: number | null;
  personId: string | null;
}

let liveDocumentContext: LiveDocumentContext = {
  clientId: null,
  personId: null,
};

/** Synchronised by StoryProvider so /bills, /bills/[id], and /upload follow the active sample session. */
export function setLiveDocumentContext(next: LiveDocumentContext): void {
  liveDocumentContext = next;
}

export function getLiveDocumentContext(): LiveDocumentContext {
  return liveDocumentContext;
}

export function resolveDocumentClientId(fallbackClientId: string): string {
  return liveDocumentContext.clientId &&
    Number.isInteger(liveDocumentContext.clientId) &&
    liveDocumentContext.clientId > 0
    ? String(liveDocumentContext.clientId)
    : fallbackClientId;
}

export function resolveDocumentPersonId(fallbackPersonId: string): string {
  return liveDocumentContext.personId || fallbackPersonId;
}

export function buildDocumentApiUrl(
  apiUrl: string,
  fallbackClientId: string,
  path: string,
  extraParams?: Record<string, string | number | undefined>
): string {
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  const params = new URLSearchParams();
  params.set("client_id", resolveDocumentClientId(fallbackClientId));
  if (extraParams) {
    for (const [key, value] of Object.entries(extraParams)) {
      if (value !== undefined) {
        params.set(key, String(value));
      }
    }
  }
  return `${apiUrl}${normalizedPath}?${params.toString()}`;
}
