"use client";

import { useRef, useState } from "react";
import { useTranslations } from "next-intl";
import {
  Camera,
  CheckCircle2,
  FileUp,
  AlertCircle,
  Loader2,
  ArrowRight,
  CopyCheck,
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
import {
  ACCEPTED_MIME_TYPES,
  MAX_UPLOAD_BYTES,
  processDocument,
  uploadDocuments,
  type UploadResponse,
} from "@/lib/api/documents";
import { formatFileSize } from "@/lib/format";
import { cn } from "cn";

interface UploadedEntry {
  item: UploadResponse;
  processError: string | null;
}

export function UploadClient() {
  const t = useTranslations("upload");

  const cameraInputRef = useRef<HTMLInputElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [dragging, setDragging] = useState(false);
  const [busy, setBusy] = useState(false);
  const [validationErrors, setValidationErrors] = useState<string[]>([]);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [uploaded, setUploaded] = useState<UploadedEntry[]>([]);

  async function handleFiles(fileList: FileList | null) {
    if (!fileList || fileList.length === 0) return;

    setValidationErrors([]);
    setUploadError(null);

    const validFiles: File[] = [];
    const errors: string[] = [];

    for (const file of Array.from(fileList)) {
      if (file.size === 0) {
        errors.push(t("emptyFile", { name: file.name }));
        continue;
      }
      if (file.size > MAX_UPLOAD_BYTES) {
        errors.push(
          t("fileTooLarge", {
            name: file.name,
            size: formatFileSize(file.size),
          })
        );
        continue;
      }
      if (file.type && !ACCEPTED_MIME_TYPES.has(file.type)) {
        errors.push(t("unsupportedType", { name: file.name }));
        continue;
      }
      validFiles.push(file);
    }

    if (errors.length > 0) {
      setValidationErrors(errors);
    }

    if (validFiles.length === 0) return;

    setBusy(true);
    try {
      const batch = await uploadDocuments(validFiles);
      const entries: UploadedEntry[] = [];

      for (const item of batch.items) {
        let processError: string | null = null;
        if (item.duplicate_of === null || item.duplicate_of === undefined) {
          try {
            await processDocument(item.document.id);
          } catch (err) {
            processError =
              err instanceof Error ? err.message : "Processing failed";
          }
        }
        entries.push({ item, processError });
      }

      setUploaded((prev) => [...entries, ...prev]);
    } catch (err) {
      setUploadError(
        t("uploadFailed", {
          reason: err instanceof Error ? err.message : "Unknown error",
        })
      );
    } finally {
      setBusy(false);
      if (cameraInputRef.current) cameraInputRef.current.value = "";
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  }

  function onDrop(e: React.DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setDragging(false);
    void handleFiles(e.dataTransfer.files);
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">{t("title")}</h1>
        <p className="text-sm text-muted-foreground">{t("subtitle")}</p>
      </div>

      {/* Camera-first card for mobile */}
      <Card className="border-primary/25 bg-primary/[0.03] sm:hidden">
        <CardContent className="space-y-3 py-5">
          <input
            ref={cameraInputRef}
            type="file"
            accept="image/*"
            capture="environment"
            className="hidden"
            onChange={(e) => void handleFiles(e.target.files)}
          />
          <Button
            type="button"
            size="lg"
            className="h-14 w-full text-base font-semibold"
            disabled={busy}
            onClick={() => cameraInputRef.current?.click()}
          >
            {busy ? (
              <Loader2 className="size-5 animate-spin" />
            ) : (
              <Camera className="size-5" />
            )}
            {busy ? t("uploading") : t("cameraButton")}
          </Button>
          <p className="text-center text-xs text-muted-foreground">
            {t("cameraHint")}
          </p>
        </CardContent>
      </Card>

      {/* Multi-file dropzone */}
      <Card>
        <CardContent className="pt-6">
          <input
            ref={fileInputRef}
            type="file"
            multiple
            accept="image/jpeg,image/png,image/webp,application/pdf"
            className="hidden"
            onChange={(e) => void handleFiles(e.target.files)}
          />
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={onDrop}
            className={cn(
              "flex flex-col items-center justify-center gap-3 rounded-xl border-2 border-dashed px-4 py-10 text-center transition-colors",
              dragging
                ? "border-primary bg-primary/5"
                : "border-border bg-muted/20 hover:border-primary/40"
            )}
          >
            <div className="flex size-12 items-center justify-center rounded-full bg-primary/10 text-primary">
              {busy ? (
                <Loader2 className="size-6 animate-spin" />
              ) : (
                <FileUp className="size-6" />
              )}
            </div>
            <div className="space-y-1">
              <p className="text-sm font-medium">{t("dropTitle")}</p>
              <p className="text-xs text-muted-foreground">{t("dropHint")}</p>
            </div>
            <Button
              type="button"
              variant="outline"
              disabled={busy}
              onClick={() => fileInputRef.current?.click()}
            >
              {busy ? t("uploading") : t("chooseFiles")}
            </Button>
          </div>
        </CardContent>
      </Card>

      {validationErrors.length > 0 && (
        <Alert variant="destructive">
          <AlertCircle className="size-4" />
          <AlertTitle>{t("resultsHeading")}</AlertTitle>
          <AlertDescription>
            <ul className="list-disc space-y-1 pl-4">
              {validationErrors.map((msg, idx) => (
                <li key={idx}>{msg}</li>
              ))}
            </ul>
          </AlertDescription>
        </Alert>
      )}

      {uploadError && (
        <Alert variant="destructive">
          <AlertCircle className="size-4" />
          <AlertDescription>{uploadError}</AlertDescription>
        </Alert>
      )}

      {uploaded.length > 0 && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between gap-3">
            <div>
              <CardTitle>{t("resultsHeading")}</CardTitle>
              <CardDescription>{uploaded.length} file(s)</CardDescription>
            </div>
            <Link
              href="/"
              className="inline-flex items-center gap-1 text-sm font-medium text-primary hover:underline"
            >
              {t("viewAllBills")}
              <ArrowRight className="size-4" />
            </Link>
          </CardHeader>
          <CardContent className="space-y-2.5">
            {uploaded.map(({ item, processError }, idx) => {
              const isDup =
                item.duplicate_of !== null && item.duplicate_of !== undefined;
              return (
                <div
                  key={`${item.document.id}-${idx}`}
                  className="flex flex-col gap-2 rounded-lg border border-border bg-muted/20 p-3 sm:flex-row sm:items-center sm:justify-between"
                >
                  <div className="flex items-start gap-2.5">
                    {isDup ? (
                      <CopyCheck className="mt-0.5 size-4 shrink-0 text-amber-700" />
                    ) : processError ? (
                      <AlertCircle className="mt-0.5 size-4 shrink-0 text-destructive" />
                    ) : (
                      <CheckCircle2 className="mt-0.5 size-4 shrink-0 text-emerald-700" />
                    )}
                    <div className="space-y-0.5 text-sm">
                      <div className="font-medium">
                        {item.document.original_filename}
                      </div>
                      <p className="text-xs text-muted-foreground">
                        {isDup
                          ? t("duplicateNotice", {
                              id: item.duplicate_of ?? item.document.id,
                            })
                          : processError
                            ? t("processFailed", {
                                id: item.document.id,
                                reason: processError,
                              })
                            : t("processStarted")}
                      </p>
                    </div>
                  </div>
                  <Link
                    href={`/bills/${item.document.id}`}
                    className="inline-flex items-center gap-1 text-xs font-medium text-primary hover:underline"
                  >
                    {t("openBill", { id: item.document.id })}
                    <ArrowRight className="size-3.5" />
                  </Link>
                </div>
              );
            })}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
