export type MockMode = "true" | "false";
export type SessionMode = "mock" | "sample" | "own";

export const SESSION_STORAGE_KEY = "lg.session.v2";

// Anything other than "true" means the real backend when no explicit browser session exists.
function parseMockMode(raw: string | undefined): MockMode {
  return raw === "true" ? "true" : "false";
}

export const ENV = {
  apiUrl: (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(
    /\/+$/,
    ""
  ),
  demoClientId: process.env.NEXT_PUBLIC_DEMO_CLIENT_ID ?? "1",
  demoBusinessId: process.env.NEXT_PUBLIC_DEMO_BUSINESS_ID ?? "sri-murugan",
  // Demo sign-in until real sign-in exists: a person of the demo client (`just seed`).
  demoPersonId: process.env.NEXT_PUBLIC_DEMO_PERSON_ID ?? "demo-owner",
  useMock: parseMockMode(process.env.NEXT_PUBLIC_USE_MOCK),
  voiceEnabled:
    process.env.NEXT_PUBLIC_VOICE === "true" ||
    process.env.NEXT_PUBLIC_VOICE === "1",
  telegramBotUsername: (process.env.NEXT_PUBLIC_TELEGRAM_BOT_USERNAME ?? "")
    .replace(/^@/, "")
    .trim(),
} as const;

export function readStoredSessionMode(): SessionMode | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.sessionStorage.getItem(SESSION_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as { mode?: unknown };
    if (parsed.mode === "mock" || parsed.mode === "sample" || parsed.mode === "own") {
      return parsed.mode;
    }
    return null;
  } catch {
    return null;
  }
}

export function getEffectiveMode(): SessionMode {
  const stored = readStoredSessionMode();
  if (stored) return stored;
  return ENV.useMock === "true" ? "mock" : "sample";
}

export function isMockActive(): boolean {
  return getEffectiveMode() === "mock";
}
