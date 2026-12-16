"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import {
  FileText,
  ImageIcon,
  PlusCircle,
  RefreshCw,
  ArrowRight,
  AlertCircle,
} from "lucide-react";
import { Link } from "@/i18n/navigation";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { BillStatusChip } from "@/components/BillStatusChip";
import { useOptionalLiveStoryContext } from "@/components/story/StoryProvider";
import {
  getDocumentResults,
  listDocuments,
  resolveDocumentClientId,
  type DocumentOut,
  type ResultsOut,
} from "@/lib/api/documents";
import {
  deriveBillNeedsReason,
  deriveBillStatus,
  sortBillEntries,
  type BillStatusKey,
} from "@/lib/bill-status";
import { ENV } from "@/lib/env";
import {
  POLL_INTERVAL_MS,
  POLL_LIMIT_MS,
} from "@/lib/use-results-polling";
import { formatDateTime, formatFileSize, formatINR } from "@/lib/format";
import { formatStoryDate } from "@/lib/story/format";
import { isChaseClosed } from "@/lib/story/repo";
import type { Bill as StoryBill, StorySnapshot } from "@/lib/story/types";
import { cn } from "cn";

type FilterValue = "all" | BillStatusKey;

const FILTERS: FilterValue[] = [
  "all",
  "uploaded",
  "reading",
  "checked",
  "needs_you",
];

interface BillEntry {
  doc: DocumentOut;
  results: ResultsOut | null;
  status: BillStatusKey;
  reason: string | null;
  storyBill?: StoryBill;
}

/** A bill the snapshot already checked: "needs you" while any case on it is open, else "checked". */
function storyBillStatus(story: StorySnapshot, bill: StoryBill): BillStatusKey {
  const open = story.cases.some((c) => {
    if (!("billId" in c) || c.billId !== bill.id) return false;
    if (c.kind === "supplier_chase") return !isChaseClosed(c);
    return (c as { status?: string }).status !== "closed";
  });
  return open ? "needs_you" : "checked";
}

export function BillListClient() {
  const t = useTranslations("bills");
  const tStatus = useTranslations("status");
  const tReading = useTranslations("reading");
  const locale = useLocale();
  const live = useOptionalLiveStoryContext();
  const liveBusinessId = live?.businessId ?? "";
  const livePersonId = live?.effectivePersonId ?? "";
  const liveResetGeneration = live?.resetGeneration ?? 0;
  const activeClientId = resolveDocumentClientId();

  const [entries, setEntries] = useState<Array<{ doc: DocumentOut; results: ResultsOut | null }>>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<FilterValue>("all");
  const [refreshTick, setRefreshTick] = useState(0);

  const [stalledIds, setStalledIds] = useState<string | null>(null);

  const handleRefresh = useCallback(() => {
    setLoading(true);
    setError(null);
    setRefreshTick((n) => n + 1);
  }, []);

  useEffect(() => {
    let active = true;
    listDocuments()
      .then(async (docs) => {
        const withResults = await Promise.all(
          docs.map(async (doc) => {
            try {
              const results = await getDocumentResults(doc.id);
              return { doc, results };
            } catch {
              return { doc, results: null };
            }
          })
        );
        if (active) {
          setEntries(withResults);
          setError(null);
        }
      })
      .catch((err: unknown) => {
        if (active) {
          setError(err instanceof Error ? err.message : "Failed to load bills");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [refreshTick, liveBusinessId, livePersonId, liveResetGeneration]);

  // Rows still being read are re-checked until they finish or the time limit passes.
  const readingIds = entries
    .filter((e) => e.results?.status === "PROCESSING")
    .map((e) => e.doc.id)
    .join(",");

  useEffect(() => {
    if (!readingIds) return;
    let active = true;
    let timer: number;
    const deadline = Date.now() + POLL_LIMIT_MS;

    const poll = async () => {
      const updates = new Map<number, ResultsOut>();
      await Promise.all(
        readingIds.split(",").map(async (id) => {
          try {
            const results = await getDocumentResults(Number(id));
            if (results) updates.set(Number(id), results);
          } catch {
            // Try again on the next tick.
          }
        })
      );
      if (!active) return;
      setEntries((prev) =>
        prev.map((e) => ({ ...e, results: updates.get(e.doc.id) ?? e.results }))
      );
      if (Date.now() >= deadline) {
        setStalledIds(readingIds);
        return;
      }
      timer = window.setTimeout(() => void poll(), POLL_INTERVAL_MS);
    };
    timer = window.setTimeout(() => void poll(), POLL_INTERVAL_MS);

    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [readingIds, refreshTick]);

  // Sample shop: the snapshot already knows each stored bill (same SHA-256), so the owner sees
  // supplier, bill number, bill date and amount instead of a file name and the seeding time.
  const story = live?.story ?? null;
  const storyBillBySha = useMemo(
    () => new Map<string, StoryBill>((story?.bills ?? []).map((b) => [b.sha256, b])),
    [story]
  );

  const bills: BillEntry[] = useMemo(() => {
    return sortBillEntries(
      entries.map(({ doc, results }) => {
        const storyBill = storyBillBySha.get(doc.sha256);
        const derived = deriveBillStatus({ results });
        return {
          doc,
          results,
          storyBill,
          status: !results && storyBill && story ? storyBillStatus(story, storyBill) : derived,
          reason: deriveBillNeedsReason(results),
        };
      })
    );
  }, [entries, storyBillBySha, story]);

  const filtered = useMemo(() => {
    if (filter === "all") return bills;
    return bills.filter((item) => item.status === filter);
  }, [bills, filter]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">{t("title")}</h1>
          <p className="text-sm text-muted-foreground">{t("subtitle")}</p>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={handleRefresh}
            disabled={loading}
          >
            <RefreshCw className={cn("size-4", loading && "animate-spin")} />
            {t("refresh")}
          </Button>
          <Link
            href="/upload"
            className="inline-flex h-9 items-center gap-1.5 rounded-lg bg-primary px-3.5 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90"
          >
            <PlusCircle className="size-4" />
            {t("addBill")}
          </Link>
        </div>
      </div>

      <div className="flex flex-wrap gap-2">
        {FILTERS.map((key) => {
          const active = filter === key;
          const count =
            key === "all"
              ? bills.length
              : bills.filter((b) => b.status === key).length;
          return (
            <button
              key={key}
              type="button"
              onClick={() => setFilter(key)}
              className={cn(
                "inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium transition-colors cursor-pointer",
                active
                  ? "border-primary bg-primary text-primary-foreground"
                  : "border-border bg-card text-muted-foreground hover:bg-muted hover:text-foreground"
              )}
            >
              <span>{tStatus(key)}</span>
              <span
                className={cn(
                  "rounded-full px-1.5 py-0.2 text-[11px]",
                  active ? "bg-primary-foreground/20" : "bg-muted"
                )}
              >
                {count}
              </span>
            </button>
          );
        })}
      </div>

      {readingIds !== "" && stalledIds === readingIds && (
        <Alert role="status">
          <AlertCircle className="size-4" />
          <AlertDescription>{tReading("takingLong")}</AlertDescription>
        </Alert>
      )}

      {error && (
        <Alert variant="destructive">
          <AlertCircle className="size-4" />
          <AlertTitle>{t("errorTitle")}</AlertTitle>
          <AlertDescription className="space-y-1">
            <p>{error}</p>
            <p className="text-xs opacity-90">
              {t("errorHint", {
                apiUrl: ENV.apiUrl,
                clientId: activeClientId,
              })}
            </p>
          </AlertDescription>
        </Alert>
      )}

      {loading && entries.length === 0 && !error && (
        <Card>
          <CardContent className="py-12 text-center text-sm text-muted-foreground">
            {t("loading")}
          </CardContent>
        </Card>
      )}

      {!loading && !error && bills.length === 0 && (
        <Card>
          <CardHeader className="text-center">
            <CardTitle>{t("emptyTitle")}</CardTitle>
            <CardDescription>{t("emptyBody")}</CardDescription>
          </CardHeader>
          <CardContent className="flex justify-center pb-6">
            <Link
              href="/upload"
              className="inline-flex h-10 items-center gap-2 rounded-lg bg-primary px-4 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90"
            >
              <PlusCircle className="size-4" />
              {t("addBill")}
            </Link>
          </CardContent>
        </Card>
      )}

      {!loading && bills.length > 0 && filtered.length === 0 && (
        <Card>
          <CardContent className="py-10 text-center text-sm text-muted-foreground">
            {t("emptyFiltered")}
          </CardContent>
        </Card>
      )}

      {filtered.length > 0 && (
        <div className="grid gap-3">
          {filtered.map(({ doc, status, reason, storyBill }) => {
            const supplierName = storyBill
              ? (story?.suppliers.find((sp) => sp.id === storyBill.supplierId)?.name ?? null)
              : null;
            const isImage = doc.mime.startsWith("image/");
            const Icon = isImage ? ImageIcon : FileText;
            return (
              <Link
                key={doc.id}
                href={`/bills/${doc.id}`}
                className="group block min-h-11 rounded-xl outline-none focus-visible:ring-2 focus-visible:ring-brass"
              >
                <Card className="transition-colors group-hover:border-primary/40 group-hover:bg-accent/20">
                  <CardContent className="flex min-h-11 flex-col gap-3 py-4 sm:flex-row sm:items-center sm:justify-between">
                    <div className="flex min-w-0 items-start gap-3">
                      <div className="flex size-10 shrink-0 items-center justify-center rounded-lg bg-muted text-muted-foreground">
                        <Icon className="size-5" />
                      </div>
                      <div className="min-w-0 space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="truncate font-medium text-foreground">
                            {storyBill
                              ? [supplierName, t("billNumber", { number: storyBill.invoiceNumber })]
                                  .filter(Boolean)
                                  .join(" · ")
                              : doc.original_filename}
                          </span>
                          <span className="text-xs text-muted-foreground">
                            #{doc.id}
                          </span>
                        </div>
                        <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted-foreground">
                          {storyBill ? (
                            <>
                              <span>
                                {t("billDated", {
                                  date: formatStoryDate(storyBill.invoiceDate, locale, "day"),
                                })}
                              </span>
                              <span className="font-medium text-foreground">
                                {formatINR(storyBill.total)}
                              </span>
                            </>
                          ) : (
                            <>
                              <span>
                                {t("uploadedOn", {
                                  date: formatDateTime(doc.uploaded_at, locale),
                                })}
                              </span>
                              <span>{formatFileSize(doc.size)}</span>
                              <span>{t("channel", { channel: doc.channel })}</span>
                            </>
                          )}
                        </div>
                        {status === "needs_you" && reason && (
                          <p className="truncate text-xs font-medium text-amber-900" title={reason}>
                            {reason}
                          </p>
                        )}
                      </div>
                    </div>

                    <div className="flex items-center justify-between gap-3 sm:justify-end">
                      <BillStatusChip status={status} />
                      <span className="inline-flex items-center gap-1 text-xs font-medium text-primary">
                        {t("openBill")}
                        <ArrowRight className="size-3.5 transition-transform group-hover:translate-x-0.5" />
                      </span>
                    </div>
                  </CardContent>
                </Card>
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
}
