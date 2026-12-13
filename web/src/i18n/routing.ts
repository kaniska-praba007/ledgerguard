import { defineRouting } from "next-intl/routing";

// English first ("/" -> "/en"); language switch stays visible on every page.
export const routing = defineRouting({
  locales: ["en", "ta", "kn", "hi"],
  defaultLocale: "en",
  localeDetection: false,
});

export type AppLocale = (typeof routing.locales)[number];
