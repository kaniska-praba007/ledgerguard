"use client";

import { useCallback, useEffect, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { ArrowLeft, CheckCircle2, ExternalLink, RefreshCw, Send } from "lucide-react";
import { Link } from "@/i18n/navigation";
import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { SessionHeaderControls } from "@/components/session/SessionHeaderControls";
import { useRoleGuard } from "@/components/session/useRoleGuard";
import { createTelegramLink, disconnectChannel, fetchMyChannels, StoryApiError } from "@/lib/api/story";
import { useIsMock } from "@/components/session/SessionProvider";
import { formatDateTime } from "@/lib/format";
import { HOME_BY_ROLE } from "@/lib/session/session";
import { useStory, useStoryStatus } from "@/lib/story/repo";
import type { ChannelLinkCode, MyChannels } from "@/lib/story/types";
import { ComplianceLine } from "./ComplianceLine";
import { HeaderDate } from "./HeaderDate";
import { KaavalMascot } from "./KaavalMascot";
import { LiveSnapshotBoundary } from "./LiveSnapshotBoundary";
import { SampleMark } from "./SampleMark";
import { StoryButton, storyButtonClass } from "./StoryButton";
import { KillSwitchBanner, StoryEmpty, StoryLoading, StoryStatusBanner } from "./StoryStates";

/**
 * C-Connections (F-13): the Connect Telegram card.
 * Keeps link codes strictly in component state (never localStorage/sessionStorage or logs)
 * and re-fetches on resetGeneration / window focus so links survive demo resets cleanly.
 */
export function ConnectionsScreen() {
  const t = useTranslations("story.connections");
  const tShell = useTranslations("story.shell");
  const { story, me, killSwitch } = useStoryStatus();
  useRoleGuard(["owner", "family", "bookkeeper", "ca"]);

  const backHref = HOME_BY_ROLE[me?.role ?? "owner"];

  return (
    <div className="@container/app flex min-h-dvh flex-1 flex-col bg-paper text-ink">
      <ComplianceLine />
      {killSwitch && <KillSwitchBanner />}

      <header className="relative z-30 border-b border-paper-edge bg-surface/95 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-2 px-3 py-2">
          <div className="flex min-w-0 items-center gap-2">
            <Link
              href={backHref}
              aria-label={t("backHome")}
              className="inline-flex min-h-10 min-w-10 shrink-0 items-center justify-center rounded-full text-ink-soft hover:bg-navy/5 hover:text-ink focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none"
            >
              <ArrowLeft className="size-5" aria-hidden="true" />
            </Link>
            <KaavalMascot variant="head" className="size-7 shrink-0" />
            <div className="leading-tight">
              <p className="font-display whitespace-nowrap text-[0.95rem] font-semibold tracking-tight text-navy sm:text-base">
                {tShell("kaavalName")}
              </p>
              {story && (
                <p className="hidden whitespace-nowrap text-xs text-ink-soft @3xl/app:block">
                  {story.business.name}, {story.business.town}
                </p>
              )}
            </div>
          </div>
          <div className="no-print flex shrink-0 items-center gap-2">
            <HeaderDate responsive className="text-xs font-medium text-ink-soft sm:text-sm" />
            <SessionHeaderControls compact className="hidden sm:flex" />
            <LanguageSwitcher className="shrink-0" />
          </div>
        </div>
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-2 border-t border-paper-edge/60 px-3 py-1.5 text-xs text-ink-soft @3xl/app:hidden">
          {story ? (
            <p className="font-medium leading-snug text-ink">
              {story.business.name}, {story.business.town}
            </p>
          ) : (
            <span />
          )}
          <SessionHeaderControls className="sm:hidden" />
        </div>
      </header>

      <main className="mx-auto w-full max-w-2xl flex-1 px-4 pt-6 pb-16">
        <LiveSnapshotBoundary>
          <ConnectionsContent />
        </LiveSnapshotBoundary>
      </main>
    </div>
  );
}

function ConnectionsContent() {
  const t = useTranslations("story.connections");
  const locale = useLocale();
  const { story, effectivePersonId, resetGeneration } = useStory();
  const mockActive = useIsMock();

  const [refreshNonce, setRefreshNonce] = useState(0);
  const [loaded, setLoaded] = useState<{ key: string; data: MyChannels } | null>(null);
  const [loadError, setLoadError] = useState<{ key: string; err: StoryApiError | Error } | null>(null);
  const [linkCode, setLinkCode] = useState<ChannelLinkCode | null>(null);
  const [busy, setBusy] = useState<"connect" | "disconnect" | null>(null);
  const [actionError, setActionError] = useState<StoryApiError | Error | null>(null);

  const requestKey = !mockActive ? `${effectivePersonId}|${resetGeneration}|${refreshNonce}` : "";

  const refresh = useCallback(() => {
    setRefreshNonce((n) => n + 1);
  }, []);

  useEffect(() => {
    if (mockActive || !requestKey) return;
    let cancelled = false;

    fetchMyChannels(effectivePersonId)
      .then((data) => {
        if (cancelled) return;
        setLoaded({ key: requestKey, data });
        setLoadError(null);
        if (data.linked.some((c) => c.channel === "telegram")) {
          setLinkCode(null);
        }
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setLoadError({
          key: requestKey,
          err: err instanceof Error ? err : new Error("Failed to load channels"),
        });
      });

    return () => {
      cancelled = true;
    };
  }, [mockActive, requestKey, effectivePersonId]);

  useEffect(() => {
    if (mockActive) return;
    const onFocus = () => refresh();
    const onVisibility = () => {
      if (document.visibilityState === "visible") refresh();
    };
    window.addEventListener("focus", onFocus);
    document.addEventListener("visibilitychange", onVisibility);
    return () => {
      window.removeEventListener("focus", onFocus);
      document.removeEventListener("visibilitychange", onVisibility);
    };
  }, [mockActive, refresh]);

  const channels = !mockActive && loaded?.key === requestKey ? loaded.data : null;
  const activeError = !mockActive && loadError?.key === requestKey ? loadError.err : null;
  const loading = !mockActive && !channels && !activeError;
  const linkedTelegram = channels?.linked.find((c) => c.channel === "telegram") ?? null;

  const handleConnect = async () => {
    if (mockActive || busy) return;
    setBusy("connect");
    setActionError(null);
    try {
      const code = await createTelegramLink(effectivePersonId);
      setLinkCode(code);
    } catch (err: unknown) {
      setActionError(err instanceof Error ? err : new Error("Failed to create Telegram link"));
    } finally {
      setBusy(null);
    }
  };

  const handleDisconnect = async () => {
    if (mockActive || busy) return;
    setBusy("disconnect");
    setActionError(null);
    try {
      const next = await disconnectChannel(effectivePersonId, "telegram");
      setLoaded({ key: requestKey, data: next });
      setLinkCode(null);
    } catch (err: unknown) {
      setActionError(err instanceof Error ? err : new Error("Failed to disconnect Telegram"));
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="space-y-5">
      <header>
        <h1 className="text-2xl font-semibold text-ink">{t("title")}</h1>
        <p className="mt-1 text-sm text-ink-soft">{t("subtitle")}</p>
      </header>

      {loading && <StoryLoading className="px-0 py-2" />}

      {!loading && activeError && !channels && <StoryStatusBanner error={activeError} onRetry={refresh} />}

      {mockActive ? (
        <section className="space-y-4 rounded-2xl border border-ink/15 bg-white p-5 shadow-sm" aria-labelledby="tg-heading">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2.5">
              <span className="flex size-10 items-center justify-center rounded-full bg-paper text-ink">
                <Send className="size-5" aria-hidden="true" />
              </span>
              <h2 id="tg-heading" className="text-lg font-semibold text-ink">
                {t("telegramTitle")}
              </h2>
            </div>
            {story.business.sample && <SampleMark />}
          </div>
          <p className="text-sm text-ink-soft">{t("telegramBody")}</p>
          {story.business.sample && (
            <p className="text-xs text-ink-soft">{t("sampleOnly", { business: story.business.name })}</p>
          )}
          <p className="rounded-lg border border-dashed border-ink/25 bg-paper/50 px-3 py-2 text-xs text-ink-soft">
            {t("mockNote")}
          </p>
        </section>
      ) : channels ? (
        !channels.available.includes("telegram") ? (
          <StoryEmpty message={t("unavailable")} />
        ) : (
          <section className="space-y-4 rounded-2xl border border-ink/15 bg-white p-5 shadow-sm" aria-labelledby="tg-heading">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2.5">
                <span className="flex size-10 items-center justify-center rounded-full bg-paper text-ink">
                  <Send className="size-5" aria-hidden="true" />
                </span>
                <div>
                  <h2 id="tg-heading" className="text-lg font-semibold text-ink">
                    {t("telegramTitle")}
                  </h2>
                </div>
              </div>
              <div className="flex items-center gap-2">
                {story.business.sample && <SampleMark />}
                {linkedTelegram && (
                  <span className="inline-flex items-center gap-1 rounded-full bg-settled/12 px-2.5 py-0.5 text-xs font-semibold text-settled">
                    <CheckCircle2 className="size-3.5" aria-hidden="true" />
                    {t("connectedBadge")}
                  </span>
                )}
              </div>
            </div>

            {story.business.sample && (
              <p className="text-xs text-ink-soft">{t("sampleOnly", { business: story.business.name })}</p>
            )}

            {actionError && (
              <StoryStatusBanner error={actionError} onRetry={() => setActionError(null)} compact />
            )}

            {linkedTelegram ? (
              <div className="space-y-4">
                <div className="space-y-1 rounded-xl border border-settled/25 bg-settled/6 px-4 py-3 text-sm">
                  <p className="font-medium text-ink">
                    {t("linkedSince", { date: formatDateTime(linkedTelegram.linkedAt, locale) })}
                  </p>
                  <p className="text-xs text-ink-soft">{t("commandsHint")}</p>
                </div>
                <StoryButton
                  variant="secondary"
                  disabled={busy !== null}
                  onClick={handleDisconnect}
                  className="min-h-11"
                >
                  {busy === "disconnect" ? t("disconnecting") : t("disconnectButton")}
                </StoryButton>
              </div>
            ) : linkCode ? (
              <div className="space-y-4">
                <p className="text-sm text-ink-soft">{t("linkHint")}</p>
                <div className="flex flex-col gap-2.5 sm:flex-row sm:items-center">
                  <a
                    href={linkCode.deepLink}
                    target="_blank"
                    rel="noopener noreferrer"
                    className={storyButtonClass("primary", "min-h-11 w-full sm:w-auto")}
                  >
                    <ExternalLink className="size-4" aria-hidden="true" />
                    {t("openTelegram")}
                  </a>
                  <StoryButton
                    variant="secondary"
                    onClick={refresh}
                    className="min-h-11 w-full sm:w-auto"
                  >
                    <RefreshCw className="size-4" aria-hidden="true" />
                    {t("refreshStatus")}
                  </StoryButton>
                </div>
              </div>
            ) : (
              <div className="space-y-4">
                <p className="text-sm text-ink-soft">{t("telegramBody")}</p>
                <StoryButton
                  variant="primary"
                  disabled={busy !== null}
                  onClick={handleConnect}
                  className="min-h-11 w-full sm:w-auto"
                >
                  {busy === "connect" ? t("creatingLink") : t("connectButton")}
                </StoryButton>
              </div>
            )}
          </section>
        )
      ) : null}
    </div>
  );
}
