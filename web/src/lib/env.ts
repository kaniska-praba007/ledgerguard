export type MockMode = "partial" | "true" | "false";

function parseMockMode(raw: string | undefined): MockMode {
  if (raw === "true" || raw === "false" || raw === "partial") {
    return raw;
  }
  return "partial";
}

export const ENV = {
  apiUrl: (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(
    /\/+$/,
    ""
  ),
  demoClientId: process.env.NEXT_PUBLIC_DEMO_CLIENT_ID ?? "1",
  useMock: parseMockMode(process.env.NEXT_PUBLIC_USE_MOCK),
} as const;

export function isMockActive(): boolean {
  return ENV.useMock !== "false";
}
