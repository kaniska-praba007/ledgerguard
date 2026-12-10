const INDIAN_INT_FORMAT = new Intl.NumberFormat("en-IN");

/**
 * Format a numeric string or number using Indian grouping (e.g. ₹1,80,000)
 * without converting large decimal strings through IEEE-754 floats.
 */
export function formatINR(value: string | number | null | undefined): string {
  if (value === null || value === undefined) return "—";
  const raw = String(value).trim();
  if (!raw) return "—";

  const match = /^(-?)(\d+)(?:\.(\d+))?$/.exec(raw.replace(/,/g, ""));
  if (!match) return raw;

  const [, sign, intPart, fracPart] = match;
  const grouped = INDIAN_INT_FORMAT.format(BigInt(intPart));
  const trimmedFrac = fracPart ? fracPart.replace(/0+$/, "") : "";
  const decimals = trimmedFrac ? `.${trimmedFrac.slice(0, 2).padEnd(2, "0")}` : "";
  return `${sign}₹${grouped}${decimals}`;
}

export function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

/** BCP 47 locale for Intl formatters: "ta" -> "ta-IN". Unknown locales fall back to en-IN. */
export function intlLocaleFor(locale: string): string {
  return ["ta", "kn", "hi"].includes(locale) ? `${locale}-IN` : "en-IN";
}

export function formatDateTime(iso: string, locale: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  const intlLocale = intlLocaleFor(locale);
  return new Intl.DateTimeFormat(intlLocale, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

/** A printed percentage as a string: "14" -> "14%", "2.50" -> "2.5%", "0.00" -> "0%". */
export function formatPercent(value: string): string {
  const raw = value.trim();
  if (!/^\d+(\.\d+)?$/.test(raw)) return raw;
  return `${raw.includes(".") ? raw.replace(/\.?0+$/, "") : raw}%`;
}
