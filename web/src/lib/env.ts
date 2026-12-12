export type MockMode = "true" | "false";

// Anything other than "true" means the real backend: a mock is only ever used when asked for.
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
} as const;

export function isMockActive(): boolean {
  return ENV.useMock === "true";
}
