import { defineRouting } from "next-intl/routing";

// Tamil first: the hero owner and bookkeeper work in Tamil. The CA's screens link to /en.
// Detection is off so a browser's English preference doesn't override the persona default.
export const routing = defineRouting({
  locales: ["ta", "kn", "hi", "en"],
  defaultLocale: "ta",
  localeDetection: false,
});

export type AppLocale = (typeof routing.locales)[number];
