"use client";

import { useCallback, useEffect, useState } from "react";
import { NextIntlClientProvider, useTranslations } from "next-intl";
import { AlertTriangle, CheckCircle2, Link2Off, ShieldCheck } from "lucide-react";
import { StoryApiError } from "@/lib/api/story";
import { fetchSupplierPage, submitSupplierResponse, type SupplierChoice } from "@/lib/api/supplier";
import { formatStoryDate, rupees } from "@/lib/story/format";
import type { IsoDate, Lang, SupplierPageOut } from "@/lib/story/types";
import en from "../../../messages/story/en";
import hi from "../../../messages/story/hi";
import kn from "../../../messages/story/kn";
import ta from "../../../messages/story/ta";
import type { DeepStrings } from "../../../messages/story/types";
import { KaavalMascot, MascotSurface } from "./KaavalMascot";
import { StoryButton } from "./StoryButton";
import { StoryError, StoryLoading, StoryRateLimited } from "./StoryStates";

const STORY_MESSAGES: Record<Lang, DeepStrings<typeof en>> = {
  en,
  ta,
  kn,
  hi,
};

const NOTE_MAX_LENGTH = 500;
const WAKING_DELAY_MS = 5000;

type StoredReply =
  | { kind: "recorded"; choice: SupplierChoice; recordedOn: IsoDate }
  | { kind: "already_answered" };

function replyStorageKey(token: string): string {
  return `lg:supplier-reply:${token}`;
}

function readStoredReply(token: string): StoredReply | null {
  try {
    const raw = window.sessionStorage.getItem(replyStorageKey(token));
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Partial<StoredReply> & { choice?: unknown; recordedOn?: unknown };
    if (parsed.kind === "already_answered") {
      return { kind: "already_answered" };
    }
    if (
      (parsed.choice === "added" || parsed.choice === "something_wrong") &&
      typeof parsed.recordedOn === "string"
    ) {
      return { kind: "recorded", choice: parsed.choice, recordedOn: parsed.recordedOn };
    }
  } catch {
    // Ignore storage errors on restricted browsers.
  }
  return null;
}

function writeStoredReply(token: string, reply: StoredReply): void {
  try {
    window.sessionStorage.setItem(replyStorageKey(token), JSON.stringify(reply));
  } catch {
    // Ignore storage errors on restricted browsers.
  }
}

function isBadOrExpiredLink(err: unknown): boolean {
  return err instanceof StoryApiError && (err.status === 404 || err.status === 410 || err.status === 403);
}

export function SupplierPageClient({ token }: { token: string }) {
  const [data, setData] = useState<SupplierPageOut | null>(null);
  const [loadError, setLoadError] = useState<StoryApiError | Error | null>(null);
  const [reloadNonce, setReloadNonce] = useState(0);
  const [settledKey, setSettledKey] = useState<string | null>(null);
  const [wakingKey, setWakingKey] = useState<string | null>(null);
  const [storedReply, setStoredReply] = useState<StoredReply | null>(null);

  const requestKey = `${token}|${reloadNonce}`;
  const loading = settledKey !== requestKey;
  const waking = loading && wakingKey === requestKey;

  const retry = useCallback(() => {
    setReloadNonce((n) => n + 1);
  }, []);

  useEffect(() => {
    let cancelled = false;
    const key = requestKey;

    const wakingTimer = window.setTimeout(() => {
      if (!cancelled) setWakingKey(key);
    }, WAKING_DELAY_MS);

    fetchSupplierPage(token)
      .then((page) => {
        if (cancelled) return;
        setData(page);
        setLoadError(null);
        setStoredReply(readStoredReply(token));
        setSettledKey(key);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setData(null);
        setLoadError(err instanceof Error ? err : new Error("Request failed"));
        setSettledKey(key);
      })
      .finally(() => {
        window.clearTimeout(wakingTimer);
      });

    return () => {
      cancelled = true;
      window.clearTimeout(wakingTimer);
    };
  }, [token, requestKey]);

  const lang: Lang = data?.lang ?? "en";

  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);

  return (
    <MascotSurface mode="head-only">
      <NextIntlClientProvider locale={lang} messages={{ story: STORY_MESSAGES[lang] }}>
        <SupplierComplianceStrip lang={lang} />
        <main lang={lang} className="mx-auto flex w-full max-w-lg flex-1 flex-col justify-center px-4 py-6 sm:py-10">
          {loading ? (
            <SupplierLoading waking={waking} />
          ) : loadError ? (
            <SupplierLoadError error={loadError} onRetry={retry} />
          ) : data ? (
            <SupplierCard
              token={token}
              data={data}
              lang={lang}
              initialReply={storedReply}
              onReplyRecorded={(reply) => {
                writeStoredReply(token, reply);
                setStoredReply(reply);
              }}
            />
          ) : null}
        </main>
      </NextIntlClientProvider>
    </MascotSurface>
  );
}

function SupplierComplianceStrip({ lang }: { lang: Lang }) {
  const t = useTranslations("story.supplierPage");
  return (
    <div className="no-print border-b border-brass/35 bg-navy px-3 py-1 text-[0.7rem] leading-5 text-paper">
      <p className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-2" lang={lang}>
        <span className="font-medium">{t("complianceStrip")}</span>
        <span className="rounded-sm border border-dashed border-brass/70 px-1.5 text-[#f6ead2]">
          {t("simulatedLabel")}
        </span>
      </p>
    </div>
  );
}

function SupplierLoading({ waking }: { waking: boolean }) {
  const t = useTranslations("story.supplierPage");
  return (
    <section className="rounded-2xl border border-ink/15 bg-white p-4 shadow-sm">
      <div className="mb-2 flex items-center justify-end">
        <span className="rounded-sm border border-dashed border-ink/40 bg-paper px-1.5 py-0.5 text-[0.7rem] font-medium text-ink-soft">
          {t("simulatedLabel")}
        </span>
      </div>
      <StoryLoading waking={waking} className="px-1 py-2" />
    </section>
  );
}

function SupplierLoadError({ error, onRetry }: { error: StoryApiError | Error; onRetry: () => void }) {
  const t = useTranslations("story.supplierPage");

  if (isBadOrExpiredLink(error)) {
    return (
      <section className="rounded-2xl border border-ink/15 bg-white p-6 shadow-sm">
        <div className="mb-4 flex items-center justify-between gap-2">
          <span className="inline-flex size-10 items-center justify-center rounded-full bg-bahi/10 text-bahi">
            <Link2Off className="size-5" aria-hidden="true" />
          </span>
          <span className="rounded-sm border border-dashed border-ink/40 bg-paper px-1.5 py-0.5 text-[0.7rem] font-medium text-ink-soft">
            {t("simulatedLabel")}
          </span>
        </div>
        <h1 className="text-lg font-semibold text-ink">{t("badLinkTitle")}</h1>
        <p className="mt-1.5 text-sm leading-relaxed text-ink-soft">{t("badLinkBody")}</p>
      </section>
    );
  }

  if (error instanceof StoryApiError && error.status === 503) {
    return (
      <section className="rounded-2xl border border-ink/15 bg-white p-6 shadow-sm">
        <div className="mb-4 flex items-center justify-between gap-2">
          <span className="inline-flex size-10 items-center justify-center rounded-full bg-amber-100 text-amber-800">
            <AlertTriangle className="size-5" aria-hidden="true" />
          </span>
          <span className="rounded-sm border border-dashed border-ink/40 bg-paper px-1.5 py-0.5 text-[0.7rem] font-medium text-ink-soft">
            {t("simulatedLabel")}
          </span>
        </div>
        <p className="text-sm font-medium text-ink">{t("notConfigured")}</p>
      </section>
    );
  }

  if (error instanceof StoryApiError && error.status === 429) {
    return (
      <div className="space-y-3">
        <div className="flex justify-end">
          <span className="rounded-sm border border-dashed border-ink/40 bg-white px-1.5 py-0.5 text-[0.7rem] font-medium text-ink-soft">
            {t("simulatedLabel")}
          </span>
        </div>
        <StoryRateLimited retryAfterSeconds={error.retryAfterSeconds} onRetry={onRetry} compact />
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <div className="flex justify-end">
        <span className="rounded-sm border border-dashed border-ink/40 bg-white px-1.5 py-0.5 text-[0.7rem] font-medium text-ink-soft">
          {t("simulatedLabel")}
        </span>
      </div>
      <StoryError onRetry={onRetry} compact />
    </div>
  );
}

function SupplierCard({
  token,
  data,
  lang,
  initialReply,
  onReplyRecorded,
}: {
  token: string;
  data: SupplierPageOut;
  lang: Lang;
  initialReply: StoredReply | null;
  onReplyRecorded: (reply: StoredReply) => void;
}) {
  const t = useTranslations("story.supplierPage");
  const [note, setNote] = useState("");
  const [submitting, setSubmitting] = useState<SupplierChoice | null>(null);
  const [submitError, setSubmitError] = useState<StoryApiError | Error | null>(null);
  const [reply, setReply] = useState<StoredReply | null>(initialReply);

  const handleSubmit = async (choice: SupplierChoice) => {
    if (submitting) return;
    setSubmitting(choice);
    setSubmitError(null);
    try {
      const res = await submitSupplierResponse(token, { choice, note });
      const recorded: StoredReply = { kind: "recorded", choice, recordedOn: res.recordedOn };
      setReply(recorded);
      onReplyRecorded(recorded);
    } catch (err: unknown) {
      if (err instanceof StoryApiError && err.status === 409) {
        const already: StoredReply = { kind: "already_answered" };
        setReply(already);
        onReplyRecorded(already);
      } else {
        setSubmitError(err instanceof Error ? err : new Error("Submit failed"));
      }
    } finally {
      setSubmitting(null);
    }
  };

  const formattedDate = formatStoryDate(data.billDate, lang, "full");
  const formattedTotal = data.total !== null ? rupees(data.total) : "—";

  return (
    <section className="overflow-hidden rounded-2xl border border-ink/15 bg-white shadow-sm" aria-labelledby="supplier-heading">
      <header className="flex items-center justify-between gap-3 border-b border-ink/10 bg-paper/60 px-5 py-3.5">
        <div className="flex items-center gap-2 text-sm font-semibold text-ink">
          <KaavalMascot variant="head" className="size-5 shrink-0" />
          <span className="truncate">{data.businessName}</span>
        </div>
        <span className="shrink-0 rounded-sm border border-dashed border-ink/40 bg-white px-1.5 py-0.5 text-[0.7rem] font-medium text-ink-soft">
          {t("simulatedLabel")}
        </span>
      </header>

      <div className="space-y-5 p-5">
        <h1 id="supplier-heading" className="text-xl leading-snug font-semibold text-ink">
          {t("heading")}
        </h1>

        <dl className="divide-y divide-ink/10 rounded-xl border border-ink/12 bg-paper/40 px-4">
          <DetailRow label={t("fromBusiness")} value={data.businessName} />
          <DetailRow label={t("supplierName")} value={data.supplierName} />
          <DetailRow label={t("billNo")} value={data.billNo} mono />
          <DetailRow label={t("billDate")} value={formattedDate} />
          <DetailRow label={t("total")} value={formattedTotal} figures />
        </dl>

        {reply ? (
          <div role="status" className="pop-in space-y-2 rounded-xl border border-settled/30 bg-settled/10 p-4 text-ink">
            <div className="flex items-start gap-2.5">
              <CheckCircle2 className="mt-0.5 size-5 shrink-0 text-settled" aria-hidden="true" />
              <div className="space-y-1">
                <p className="text-base font-semibold text-settled">{t("thankYouTitle")}</p>
                <p className="text-sm font-medium text-ink">
                  {reply.kind === "already_answered"
                    ? t("thankYouAlready")
                    : reply.choice === "added"
                      ? t("thankYouAdded", { date: formatStoryDate(reply.recordedOn, lang, "full") })
                      : t("thankYouWrong", { date: formatStoryDate(reply.recordedOn, lang, "full") })}
                </p>
                <p className="text-xs leading-relaxed text-ink-soft">{t("thankYouNote")}</p>
              </div>
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            <div className="space-y-1.5">
              <label htmlFor="supplier-note" className="block text-sm font-medium text-ink">
                {t("noteLabel")}
              </label>
              <textarea
                id="supplier-note"
                rows={3}
                maxLength={NOTE_MAX_LENGTH}
                value={note}
                disabled={submitting !== null}
                onChange={(e) => setNote(e.target.value)}
                placeholder={t("notePlaceholder")}
                className="w-full rounded-xl border border-ink/20 bg-white px-3 py-2.5 text-sm text-ink placeholder:text-ink-soft/70 focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none disabled:opacity-60"
              />
            </div>

            {submitError && <SupplierSubmitError error={submitError} />}

            <div className="flex flex-col gap-2.5 sm:flex-row">
              <StoryButton
                variant="primary"
                disabled={submitting !== null}
                onClick={() => handleSubmit("added")}
                className="min-h-12 w-full sm:flex-1"
              >
                {submitting === "added" ? t("sending") : t("added")}
              </StoryButton>
              <StoryButton
                variant="secondary"
                disabled={submitting !== null}
                onClick={() => handleSubmit("something_wrong")}
                className="min-h-12 w-full sm:flex-1"
              >
                {submitting === "something_wrong" ? t("sending") : t("somethingWrong")}
              </StoryButton>
            </div>
          </div>
        )}
      </div>

      <footer className="flex items-start gap-2 border-t border-ink/10 bg-paper/50 px-5 py-3 text-xs leading-relaxed text-ink-soft">
        <ShieldCheck className="mt-0.5 size-4 shrink-0 text-ink-soft" aria-hidden="true" />
        <p>{t("privacyNotice", { business: data.businessName })}</p>
      </footer>
    </section>
  );
}

function SupplierSubmitError({ error }: { error: StoryApiError | Error }) {
  const t = useTranslations("story.supplierPage");
  if (isBadOrExpiredLink(error)) {
    return (
      <div role="alert" className="rounded-xl border border-bahi/30 bg-bahi/5 px-3.5 py-2.5 text-sm text-ink">
        <p className="font-semibold">{t("badLinkTitle")}</p>
        <p className="text-xs text-ink-soft">{t("badLinkBody")}</p>
      </div>
    );
  }
  if (error instanceof StoryApiError && error.status === 429) {
    return <StoryRateLimited retryAfterSeconds={error.retryAfterSeconds} compact />;
  }
  return <StoryError compact />;
}

function DetailRow({
  label,
  value,
  mono = false,
  figures = false,
}: {
  label: string;
  value: string;
  mono?: boolean;
  figures?: boolean;
}) {
  return (
    <div className="flex items-baseline justify-between gap-4 py-2.5">
      <dt className="text-sm text-ink-soft">{label}</dt>
      <dd
        className={
          figures
            ? "figures text-base text-ink"
            : mono
              ? "font-mono text-sm font-semibold text-ink"
              : "text-right text-sm font-medium text-ink"
        }
      >
        {value}
      </dd>
    </div>
  );
}
