"use client";

import { useLocale, useTranslations } from "next-intl";
import { AlertCircle, Clock, Inbox, PauseCircle, RefreshCw, ShieldAlert } from "lucide-react";
import { StoryApiError } from "@/lib/api/story";
import { clearDemoBusinessId } from "@/lib/demo/demo";
import { cn } from "cn";
import { StoryButton } from "./StoryButton";

export function StoryLoading({ waking = false, className }: { waking?: boolean; className?: string }) {
  const t = useTranslations("story.states");
  return (
    <div
      role="status"
      aria-live="polite"
      aria-busy="true"
      className={cn("mx-auto w-full max-w-3xl space-y-4 px-4 py-6", className)}
    >
      <div className="h-7 w-44 animate-pulse rounded-md bg-ink/10 motion-reduce:animate-none" />
      <div className="grid gap-3 sm:grid-cols-2">
        <div className="h-24 animate-pulse rounded-xl bg-ink/10 motion-reduce:animate-none" />
        <div className="h-24 animate-pulse rounded-xl bg-ink/10 motion-reduce:animate-none" />
      </div>
      <div className="h-32 animate-pulse rounded-xl bg-ink/10 motion-reduce:animate-none" />
      <p className="text-sm text-ink-soft">{waking ? t("waking") : t("loading")}</p>
    </div>
  );
}

export function StoryEmpty({
  message,
  icon: Icon = Inbox,
  className,
}: {
  message?: string;
  icon?: (p: { className?: string }) => React.ReactNode;
  className?: string;
}) {
  const t = useTranslations("story.states");
  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center gap-2 rounded-xl border border-dashed border-ink/20 bg-white/60 px-4 py-8 text-center text-ink-soft",
        className
      )}
    >
      <Icon className="size-7 text-ink-soft/80" aria-hidden="true" />
      <p className="text-sm font-medium text-ink">{message ?? t("emptyDefault")}</p>
    </div>
  );
}

export function StoryError({
  onRetry,
  lastLoadedAt,
  compact = false,
  className,
}: {
  onRetry?: () => void;
  lastLoadedAt?: Date | null;
  compact?: boolean;
  className?: string;
}) {
  const t = useTranslations("story.states");
  const locale = useLocale();
  const timeText = lastLoadedAt
    ? new Intl.DateTimeFormat(locale, { hour: "2-digit", minute: "2-digit" }).format(lastLoadedAt)
    : null;

  return (
    <div
      role="alert"
      className={cn(
        "flex flex-wrap items-center justify-between gap-3 rounded-xl border border-bahi/30 bg-bahi/5 px-4 py-3 text-ink",
        !compact && "mx-auto my-6 max-w-xl",
        className
      )}
    >
      <div className="flex items-start gap-2.5">
        <AlertCircle className="mt-0.5 size-5 shrink-0 text-bahi" aria-hidden="true" />
        <div>
          <p className="text-sm font-semibold">{t("errorTitle")}</p>
          {timeText && <p className="text-xs text-ink-soft">{t("staleAt", { time: timeText })}</p>}
        </div>
      </div>
      {onRetry && (
        <StoryButton variant="secondary" onClick={onRetry} className="min-h-11 shrink-0">
          <RefreshCw className="size-4" aria-hidden="true" />
          {t("retry")}
        </StoryButton>
      )}
    </div>
  );
}

export function StoryRefused({
  status,
  reason,
  compact = false,
  className,
}: {
  status: 403 | 409;
  reason?: string;
  compact?: boolean;
  className?: string;
}) {
  const t = useTranslations("story.states");
  const locale = useLocale();
  const fallback = status === 403 ? t("refused403") : t("refused409");
  const message = locale === "en" && reason ? reason : fallback;
  return (
    <div
      role="alert"
      className={cn(
        "flex items-start gap-2.5 rounded-xl border border-bahi/30 bg-bahi/5 px-4 py-3 text-ink",
        !compact && "mx-auto my-6 max-w-xl",
        className
      )}
    >
      <ShieldAlert className="mt-0.5 size-5 shrink-0 text-bahi" aria-hidden="true" />
      <div>
        <p className="text-sm font-semibold">{t("refusedTitle")}</p>
        <p className="text-sm text-ink-soft">{message}</p>
      </div>
    </div>
  );
}

export function StoryRateLimited({
  retryAfterSeconds = 60,
  onRetry,
  compact = false,
  className,
}: {
  retryAfterSeconds?: number;
  onRetry?: () => void;
  compact?: boolean;
  className?: string;
}) {
  const t = useTranslations("story.states");
  const minutes = Math.max(1, Math.ceil(retryAfterSeconds / 60));
  return (
    <div
      role="alert"
      className={cn(
        "flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-600/30 bg-amber-50 px-4 py-3 text-ink",
        !compact && "mx-auto my-6 max-w-xl",
        className
      )}
    >
      <div className="flex items-start gap-2.5">
        <Clock className="mt-0.5 size-5 shrink-0 text-amber-800" aria-hidden="true" />
        <div>
          <p className="text-sm font-semibold">{t("rateLimitedTitle")}</p>
          <p className="text-sm text-ink-soft">{t("rateLimitedBody", { minutes })}</p>
        </div>
      </div>
      {onRetry && (
        <StoryButton variant="secondary" onClick={onRetry} className="min-h-11 shrink-0">
          <RefreshCw className="size-4" aria-hidden="true" />
          {t("retry")}
        </StoryButton>
      )}
    </div>
  );
}

export function StoryDemoReset({
  onReload,
  compact = false,
  className,
}: {
  onReload?: () => void;
  compact?: boolean;
  className?: string;
}) {
  const t = useTranslations("story.states");
  const reload =
    onReload ??
    (() => {
      clearDemoBusinessId();
      window.location.reload();
    });
  return (
    <div
      role="alert"
      className={cn(
        "flex flex-wrap items-center justify-between gap-3 rounded-xl border border-ink/20 bg-white px-4 py-3 text-ink",
        !compact && "mx-auto my-6 max-w-xl",
        className
      )}
    >
      <p className="text-sm font-semibold">{t("demoResetTitle")}</p>
      <StoryButton variant="primary" onClick={reload} className="min-h-11 shrink-0">
        <RefreshCw className="size-4" aria-hidden="true" />
        {t("reload")}
      </StoryButton>
    </div>
  );
}

export function KillSwitchBanner({ className }: { className?: string }) {
  const t = useTranslations("story.states");
  return (
    <div
      role="status"
      className={cn(
        "no-print flex items-center justify-center gap-2 border-b border-amber-700/20 bg-amber-100 px-3 py-1.5 text-xs font-medium text-amber-950",
        className
      )}
    >
      <PauseCircle className="size-4 shrink-0" aria-hidden="true" />
      <span>{t("killSwitchBanner")}</span>
    </div>
  );
}

export function StoryStatusBanner({
  error,
  lastLoadedAt,
  onRetry,
  compact = false,
  className,
}: {
  error: StoryApiError | Error;
  lastLoadedAt?: Date | null;
  onRetry?: () => void;
  compact?: boolean;
  className?: string;
}) {
  if (error instanceof StoryApiError) {
    if (error.status === 410) {
      return <StoryDemoReset compact={compact} className={className} />;
    }
    if (error.status === 429) {
      return (
        <StoryRateLimited
          retryAfterSeconds={error.retryAfterSeconds}
          onRetry={onRetry}
          compact={compact}
          className={className}
        />
      );
    }
    if (error.status === 403 || error.status === 409) {
      return <StoryRefused status={error.status} reason={error.detail} compact={compact} className={className} />;
    }
  }
  return <StoryError onRetry={onRetry} lastLoadedAt={lastLoadedAt} compact={compact} className={className} />;
}
