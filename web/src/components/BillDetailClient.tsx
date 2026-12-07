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
  getDocument,
  getDocumentFileUrl,
  getDocumentResults,
  processDocument,
  type DocumentOut,
  type ResultsOut,
} from "@/lib/api/documents";
import { deriveBillStatus } from "@/lib/bill-status";
import { formatDateTime, formatFileSize } from "@/lib/format";

export function BillDetailClient({ documentId }: { documentId: number }) {
  const t = useTranslations("billDetail");
  const locale = useLocale();

  const [doc, setDoc] = useState<DocumentOut | null>(null);
  const [results, setResults] = useState<ResultsOut | null>(null);
  const [loading, setLoading] = useState(true);
  const [processing, setProcessing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [processError, setProcessError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([getDocument(documentId), getDocumentResults(documentId)])
      .then(([docData, resultsData]) => {
        if (active) {
          setDoc(docData);
          setResults(resultsData);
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

  const handleProcess = useCallback(async () => {
    setProcessing(true);
    setProcessError(null);
    try {
      await processDocument(documentId);
      const updated = await getDocumentResults(documentId);
      setResults(updated);
    } catch (err) {
      setProcessError(
        err instanceof Error ? err.message : "Failed to run check"
      );
    } finally {
      setProcessing(false);
    }
  }, [documentId]);

  const fileUrl = getDocumentFileUrl(documentId);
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

  return (
    <div className="space-y-6">
      <Link
        href="/"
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

          {/* Side-by-side: original bill (left) + extracted fields (right) */}
          <div className="grid gap-6 lg:grid-cols-2 lg:items-start">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between gap-2">
                <CardTitle>{t("originalTitle")}</CardTitle>
                <a
                  href={fileUrl}
                  download={doc.original_filename}
                  className="inline-flex items-center gap-1 text-xs font-medium text-primary hover:underline"
                >
                  <Download className="size-3.5" />
                  {t("downloadOriginal")}
                </a>
              </CardHeader>
              <CardContent className="space-y-3">
                {doc.mime.startsWith("image/") ? (
                  <div className="overflow-hidden rounded-lg border border-border bg-muted/30">
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img
                      src={fileUrl}
                      alt={doc.original_filename}
                      className="max-h-[70vh] w-full object-contain"
                    />
                  </div>
                ) : doc.mime === "application/pdf" ? (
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
              {results ? (
                <ExtractedFieldsCard fields={results.fields} />
              ) : (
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
          {results && (
            <>
              <LineItemsTable
                lineItemsField={results.fields.line_items}
                flaggedLines={flaggedLines}
              />
              <RuleResultsList ruleResults={results.rule_results} />
            </>
          )}
        </>
      )}
    </div>
  );
}
