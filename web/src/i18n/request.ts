import { getRequestConfig } from "next-intl/server";
import { hasLocale } from "next-intl";
import { routing } from "./routing";

export default getRequestConfig(async ({ requestLocale }) => {
  const requested = await requestLocale;
  const locale = hasLocale(routing.locales, requested)
    ? requested
    : routing.defaultLocale;

  // Bill screens' chrome (JSON) plus the story screens' copy (typed TS, under "story").
  const [base, story] = await Promise.all([
    import(`../../messages/${locale}.json`),
    import(`../../messages/story/${locale}.ts`),
  ]);

  return {
    locale,
    messages: { ...base.default, story: story.default },
  };
});
