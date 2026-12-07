"use client";

import { useEffect, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import {
  AlertCircle,
  ArrowLeft,
  Download,
  Clock,
  FileText,
} from "lucide-react";
import { Link } from "@/i18n/navigation";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { BillStatusChip } from "@/components/BillStatusChip";
import {
  getDocument,
  getDocumentFileUrl,
  type DocumentOut,
} from "@/lib/api/documents";
import { deriveBillStatus } from "@/lib/bill-status";
import { formatDateTime, formatFileSize } from "@/lib/format";
import { hasMockProcessStarted } from "@/lib/mock/process-state";

export function BillDetailClient({ documentId }: { documentId: number }) {
  const t = useTranslations("billDetail");
  const locale = useLocale();

  const [doc, setDoc] = useState<DocumentOut | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    getDocument(documentId)
      .then((result) => {
        if (active) {
          setDoc(result);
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

  const fileUrl = getDocumentFileUrl(documentId);

  return (
    <div className="space-y-5">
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
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="min-w-0">
              <h1 className="truncate text-xl font-bold tracking-tight sm:text-2xl">
                {doc.original_filename}
              </h1>
              <p className="text-xs text-muted-foreground">
                #{doc.id} · {formatDateTime(doc.uploaded_at, locale)}
              </p>
            </div>
            <BillStatusChip
              status={deriveBillStatus({
                processingStarted: hasMockProcessStarted(doc.id),
              })}
            />
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            {/* Original file preview */}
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
              <CardContent>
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
                    src={fileUrl}
                    title={doc.original_filename}
                    className="h-[65vh] w-full rounded-lg border border-border bg-white"
                  />
                ) : (
                  <div className="flex flex-col items-center justify-center gap-2 rounded-lg border border-dashed border-border py-12 text-center text-sm text-muted-foreground">
                    <FileText className="size-8" />
                    <p>{t("previewUnsupported")}</p>
                  </div>
                )}
              </CardContent>
            </Card>

            {/* File metadata + waiting notice until PR #32 merges */}
            <div className="space-y-4">
              <Card>
                <CardHeader>
                  <CardTitle>{t("fileInfo")}</CardTitle>
                </CardHeader>
                <CardContent className="space-y-2.5 text-sm">
                  <div className="flex justify-between gap-4">
                    <span className="text-muted-foreground">{t("fileName")}</span>
                    <span className="truncate font-medium">
                      {doc.original_filename}
                    </span>
                  </div>
                  <div className="flex justify-between gap-4">
                    <span className="text-muted-foreground">
                      {t("uploadedAt")}
                    </span>
                    <span className="font-medium">
                      {formatDateTime(doc.uploaded_at, locale)}
                    </span>
                  </div>
                  <div className="flex justify-between gap-4">
                    <span className="text-muted-foreground">{t("fileSize")}</span>
                    <span className="font-medium">
                      {formatFileSize(doc.size)}
                    </span>
                  </div>
                  <div className="space-y-1 pt-1">
                    <span className="text-muted-foreground">
                      {t("fingerprint")}
                    </span>
                    <p className="break-all rounded bg-muted px-2 py-1 font-mono text-xs">
                      {doc.sha256}
                    </p>
                  </div>
                </CardContent>
              </Card>

              <Alert>
                <Clock className="size-4" />
                <AlertTitle>{t("pendingResultsTitle")}</AlertTitle>
                <AlertDescription>
                  {t("pendingResultsBody")}
                </AlertDescription>
              </Alert>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
