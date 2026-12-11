"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import {
  AlertCircle,
  ArrowLeft,
  Clock,
  Download,
  FileText,
  Loader2,
  Play,
  RefreshCw,
} from "lucide-react";
import { Link } from "@/i18n/navigation";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { BillStatusChip } from "@/components/BillStatusChip";
import { ExtractedFieldsCard } from "@/components/ExtractedFieldsCard";
import { LineItemsTable } from "@/components/LineItemsTable";
import {
  RuleResultsList,
  extractFlaggedLines,
} from "@/components/RuleResultsList";
import {
  downloadDocumentFile,
  getDocument,
  fetchDocumentFileUrl,
  getDocumentResults,
  processDocument,
  type DocumentOut,
  type ResultsOut,
} from "@/lib/api/documents";
import { deriveBillStatus } from "@/lib/bill-status";
import { useResultsPolling } from "@/lib/use-results-polling";
import { formatDateTime, formatFileSize } from "@/lib/format";

export function BillDetailClient({ documentId }: { documentId: number }) {
  const t = useTranslations("billDetail");
  const tReading = useTranslations("reading");
  const locale = useLocale();

  const [doc, setDoc] = useState<DocumentOut | null>(null);
  const [results, setResults] = useState<ResultsOut | null>(null);
  const [loading, setLoading] = useState(true);
  const [starting, setStarting] = useState(false);
  const [run, setRun] = useState<number | null>(null);
  const [alreadyRunning, setAlreadyRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [processError, setProcessError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([getDocument(documentId), getDocumentResults(documentId)])
      .then(([docData, resultsData]) => {
        if (active) {
          setDoc(docData);
          setResults(resultsData);
          if (resultsData?.status === "PROCESSING") setRun(1);
          setError(null);
        }
      })
      .catch((err: unknown) => {
        if (active) {
          setError(err instanceof Error ? err.message : t("notFound"));
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [documentId, t]);

  const pollState = useResultsPolling(documentId, run, setResults);
  const processing = starting || pollState === "polling";

  const handleProcess = useCallback(async () => {
    setStarting(true);
    setProcessError(null);
    try {
      const { alreadyRunning } = await processDocument(documentId);
      setAlreadyRunning(alreadyRunning);
      setRun((n) => (n ?? 0) + 1);
    } catch (err) {
      setProcessError(
        err instanceof Error ? err.message : "Failed to run check"
      );
    } finally {
      setStarting(false);
    }
  }, [documentId]);

  const handleDownload = useCallback(
    async (filename: string) => {
      try {
        await downloadDocumentFile(documentId, filename);
      } catch (err) {
        setProcessError(err instanceof Error ? err.message : "Download failed");
      }
    },
    [documentId]
  );

  const [fileUrl, setFileUrl] = useState<string>();
  useEffect(() => {
    let url: string | undefined;
    let gone = false;
    fetchDocumentFileUrl(documentId).then(
      (made) => {
        if (gone) {
          URL.revokeObjectURL(made);
          return;
        }
        url = made;
        setFileUrl(made);
      },
      () => setFileUrl(undefined)
    );
    return () => {
      gone = true;
      if (url) URL.revokeObjectURL(url);
    };
  }, [documentId]);
  const flaggedLines = useMemo(
    () =>
      results
        ? extractFlaggedLines(results.rule_results)
        : new Map<number, "FAIL" | "UNCERTAIN">(),
    [results]
  );

  const status = deriveBillStatus({
    results,
    processingStarted: processing,
  });
  const failed = !processing && results?.status === "FAILED";
  // A first run that is not DONE has nothing to show yet.
  const shown =
    results && (results.status === "DONE" || results.processed_at)
      ? results
      : null;

  return (
    <div className="space-y-6">
      <Link
        href="/bills"
        className="inline-flex items-center gap-1.5 text-sm font-medium text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="size-4" />
        {t("backToBills")}
      </Link>

      {loading && (
        <Card>
          <CardContent className="py-12 text-center text-sm text-muted-foreground">
            {t("loading")}
          </CardContent>
        </Card>
      )}

      {error && (
        <Alert variant="destructive">
          <AlertCircle className="size-4" />
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      {doc && (
        <>
          {/* Title & status bar */}
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="min-w-0 space-y-1">
              <div className="flex flex-wrap items-center gap-2">
                <h1 className="truncate text-xl font-bold tracking-tight sm:text-2xl">
                  {doc.original_filename}
                </h1>
                {results?.doc_type && (
                  <Badge variant="secondary">
                    {t(`docType.${results.doc_type}`)}
                  </Badge>
                )}
              </div>
              <p className="text-xs text-muted-foreground">
                #{doc.id} · {formatDateTime(doc.uploaded_at, locale)} ·{" "}
                {formatFileSize(doc.size)}
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <BillStatusChip status={status} />
              <Button
                type="button"
                variant={results ? "outline" : "default"}
                size="sm"
                disabled={processing}
                onClick={() => void handleProcess()}
              >
                {processing ? (
                  <Loader2 className="size-4 animate-spin" />
                ) : results ? (
                  <RefreshCw className="size-4" />
                ) : (
                  <Play className="size-4" />
                )}
                {processing
                  ? t("checking")
                  : results
                    ? t("rerunCheck")
                    : t("runCheck")}
              </Button>
            </div>
          </div>

          {processError && (
            <Alert variant="destructive">
              <AlertCircle className="size-4" />
              <AlertDescription>{processError}</AlertDescription>
            </Alert>
          )}

          {(processing || pollState === "timed_out") && (
            <Alert role="status">
              <Clock className="size-4" />
              <AlertTitle className="flex flex-wrap items-center gap-2">
                {tReading("inProgress")}
                <BillStatusChip status="reading" />
              </AlertTitle>
              {(pollState === "timed_out" || alreadyRunning) && (
                <AlertDescription>
                  {pollState === "timed_out"
                    ? tReading("takingLong")
                    : tReading("already")}
                </AlertDescription>
              )}
            </Alert>
          )}

          {failed && (
            <Alert variant="destructive">
              <AlertCircle className="size-4" />
              <AlertTitle>{tReading("failed")}</AlertTitle>
              <AlertDescription className="space-y-2">
                {results.error && <p>{results.error}</p>}
                {shown && <p>{tReading("showingEarlier")}</p>}
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={() => void handleProcess()}
                >
                  <RefreshCw className="size-4" />
                  {tReading("retry")}
                </Button>
              </AlertDescription>
            </Alert>
          )}

          {/* Side-by-side: original bill (left) + extracted fields (right) */}
          <div className="grid gap-6 lg:grid-cols-2 lg:items-start">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between gap-2">
                <CardTitle>{t("originalTitle")}</CardTitle>
                <button
                  type="button"
                  onClick={() => void handleDownload(doc.original_filename)}
                  className="inline-flex cursor-pointer items-center gap-1 text-xs font-medium text-primary hover:underline"
                >
                  <Download className="size-3.5" />
                  {t("downloadOriginal")}
                </button>
              </CardHeader>
              <CardContent className="space-y-3">
                {fileUrl && doc.mime.startsWith("image/") ? (
                  <div className="overflow-hidden rounded-lg border border-border bg-muted/30">
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img
                      src={fileUrl}
                      alt={doc.original_filename}
                      className="max-h-[70vh] w-full object-contain"
                    />
                  </div>
                ) : fileUrl && doc.mime === "application/pdf" ? (
                  <iframe
                    src={`${fileUrl}#view=FitH`}
                    title={doc.original_filename}
                    className="h-[68vh] w-full rounded-lg border border-border bg-white"
                  />
                ) : (
                  <div className="flex flex-col items-center justify-center gap-2 rounded-lg border border-dashed border-border py-12 text-center text-sm text-muted-foreground">
                    <FileText className="size-8" />
                    <p>{t("previewUnsupported")}</p>
                  </div>
                )}

                <div className="rounded-md bg-muted/40 p-2.5 text-xs text-muted-foreground">
                  <span className="font-medium text-foreground">
                    {t("fingerprint")}:
                  </span>{" "}
                  <span className="break-all font-mono">{doc.sha256}</span>
                </div>
              </CardContent>
            </Card>

            <div className="space-y-4">
              {shown ? (
                <ExtractedFieldsCard fields={shown.fields} />
              ) : results || processing ? null : (
                <Alert>
                  <Clock className="size-4" />
                  <AlertTitle>{t("notProcessedTitle")}</AlertTitle>
                  <AlertDescription className="space-y-3">
                    <p>{t("notProcessedBody")}</p>
                    <Button
                      type="button"
                      size="sm"
                      disabled={processing}
                      onClick={() => void handleProcess()}
                    >
                      {processing ? (
                        <Loader2 className="size-4 animate-spin" />
                      ) : (
                        <Play className="size-4" />
                      )}
                      {processing ? t("checking") : t("runCheck")}
                    </Button>
                  </AlertDescription>
                </Alert>
              )}
            </div>
          </div>

          {/* Line items table + rule results */}
          {shown && (
            <>
              <LineItemsTable
                lineItemsField={shown.fields.line_items}
                flaggedLines={flaggedLines}
              />
              <RuleResultsList ruleResults={shown.rule_results} />
            </>
          )}
        </>
      )}
    </div>
  );
}
