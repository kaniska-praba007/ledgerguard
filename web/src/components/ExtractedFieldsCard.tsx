"use client";

import { useTranslations } from "next-intl";
import { AlertTriangle } from "lucide-react";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import type { ExtractedField } from "@/lib/api/documents";
import { formatINR } from "@/lib/format";
import { cn } from "cn";

const FIELD_ORDER = [
  "supplier_name",
  "supplier_gstin",
  "supplier_address",
  "recipient_name",
  "recipient_gstin",
  "recipient_address",
  "recipient_state",
  "delivery_address",
  "invoice_number",
  "invoice_date",
  "place_of_supply",
  "reverse_charge",
  "document_nature",
  "original_invoice_number",
  "original_invoice_date",
  "taxable_value",
  "cgst_amount",
  "sgst_amount",
  "igst_amount",
  "tax_amount",
  "tax_rate",
  "total_value",
  "hsn_code",
  "description",
  "quantity",
  "unit",
  "irn",
];

const MONEY_FIELDS = new Set([
  "taxable_value",
  "cgst_amount",
  "sgst_amount",
  "igst_amount",
  "tax_amount",
  "total_value",
  "unit_price",
]);

export const LOW_CONFIDENCE_FLOOR = 0.8;

export function isLowConfidence(confidence: number, uncertain: boolean): boolean {
  return uncertain || confidence < LOW_CONFIDENCE_FLOOR;
}

export function ExtractedFieldsCard({
  fields,
}: {
  fields: Record<string, ExtractedField>;
}) {
  const t = useTranslations("billDetail");

  const entries = Object.entries(fields)
    .filter(([key]) => key !== "line_items")
    .sort(([a], [b]) => {
      const ia = FIELD_ORDER.indexOf(a);
      const ib = FIELD_ORDER.indexOf(b);
      if (ia === -1 && ib === -1) return a.localeCompare(b);
      if (ia === -1) return 1;
      if (ib === -1) return -1;
      return ia - ib;
    });

  return (
    <Card>
      <CardHeader>
        <CardTitle>{t("extractedTitle")}</CardTitle>
        <CardDescription>{t("extractedSubtitle")}</CardDescription>
      </CardHeader>
      <CardContent>
        {entries.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            {t("noFieldsExtracted")}
          </p>
        ) : (
          <dl className="grid gap-2.5 sm:grid-cols-2">
            {entries.map(([key, field]) => {
              const low = isLowConfidence(field.confidence, field.uncertain);
              const pct = Math.round(field.confidence * 100);
              const rawValue =
                typeof field.value === "string" ? field.value : null;
              const displayValue = rawValue
                ? MONEY_FIELDS.has(key)
                  ? formatINR(rawValue)
                  : rawValue
                : null;
              const label = t.has(`fields.${key}`)
                ? t(`fields.${key}`)
                : key.replace(/_/g, " ");

              return (
                <div
                  key={key}
                  className={cn(
                    "rounded-lg border p-3 transition-colors",
                    low
                      ? "border-amber-400 bg-amber-50/90"
                      : "border-border bg-muted/20"
                  )}
                >
                  <div className="flex items-center justify-between gap-2">
                    <dt className="text-xs font-medium text-muted-foreground">
                      {label}
                    </dt>
                    <div className="flex items-center gap-1">
                      {low && (
                        <Badge
                          variant="outline"
                          className="h-4 border-amber-400 bg-amber-100 px-1.5 text-[10px] font-semibold text-amber-950"
                        >
                          <AlertTriangle className="size-2.5" />
                          {t("lowConfidenceTag")}
                        </Badge>
                      )}
                      <span
                        className={cn(
                          "text-[11px] font-medium tabular-nums",
                          low ? "text-amber-900" : "text-muted-foreground"
                        )}
                      >
                        {t("confidence", { pct })}
                      </span>
                    </div>
                  </div>
                  <dd className="mt-1 break-words text-sm font-semibold text-foreground">
                    {displayValue ?? (
                      <span className="font-normal italic text-muted-foreground">
                        {t("missingValue")}
                      </span>
                    )}
                  </dd>
                </div>
              );
            })}
          </dl>
        )}
      </CardContent>
    </Card>
  );
}
