import { intlLocaleFor } from "@/lib/format";

type DateStyle = "weekday" | "day" | "full" | "month" | "shortMonth";

const OPTIONS: Record<DateStyle, Intl.DateTimeFormatOptions> = {
  // "Fri 11 Dec": the owner hears weekdays near the date (R9 voice rule 4).
  weekday: { weekday: "short", day: "numeric", month: "short" },
  day: { day: "numeric", month: "short" },
  full: { day: "numeric", month: "short", year: "numeric" },
  month: { month: "long", year: "numeric" },
  shortMonth: { month: "short" },
};

/** Formats an ISO date (yyyy-mm-dd) in the reader's language. Always UTC, so the day never shifts. */
export function formatStoryDate(iso: string, locale: string, style: DateStyle = "day"): string {
  const date = new Date(`${iso}T00:00:00Z`);
  if (Number.isNaN(date.getTime())) return iso;
  const options: Intl.DateTimeFormatOptions = { ...OPTIONS[style], timeZone: "UTC" };
  // Abbreviated weekdays read poorly in Tamil, Kannada and Hindi ("வெள்."); spell them out.
  if (style === "weekday" && locale !== "en") options.weekday = "long";
  return new Intl.DateTimeFormat(intlLocaleFor(locale), options).format(date);
}

/** Rupees as the shop writes them: "90600.00" -> "₹90,600". Display only; no arithmetic. */
export { formatINR as rupees } from "@/lib/format";

/** The digits of a percent string: "18" -> "18%", "28.00" -> "28%". */
export function pct(raw: string): string {
  return `${raw.replace(/\.0+$/, "")}%`;
}
