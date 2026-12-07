"use client";

import { useTranslations } from "next-intl";
import { AlertTriangle } from "lucide-react";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type { ExtractedField, LineEntry } from "@/lib/api/documents";
import { formatINR, formatPercent } from "@/lib/format";
import { cn } from "cn";

type LineRow = Record<string, LineEntry>;

interface LineCellProps {
  entry?: LineEntry;
  money?: boolean;
  percent?: boolean;
  alignRight?: boolean;
}

function LineCell({
  entry,
  money = false,
  percent = false,
  alignRight = false,
}: LineCellProps) {
  const t = useTranslations("billDetail");

  if (!entry) {
    return (
      <TableCell
        className={cn("text-muted-foreground", alignRight && "text-right")}
      >
        —
      </TableCell>
    );
  }

  const low = entry.uncertain;
  const pct = Math.round(entry.confidence * 100);
  const display =
    entry.value !== null && entry.value !== undefined && entry.value !== ""
      ? money
        ? formatINR(entry.value)
        : percent
          ? formatPercent(entry.value)
          : entry.value
      : "—";

  return (
    <TableCell
      title={t("confidence", { pct })}
      className={cn(
        alignRight && "text-right tabular-nums",
        low && "bg-amber-100/80 ring-1 ring-inset ring-amber-400"
      )}
    >
      <div className="font-medium text-foreground">{display}</div>
      {low && (
        <div
          className={cn(
            "mt-0.5 inline-flex items-center gap-0.5 text-[10px] font-semibold text-amber-950",
            alignRight && "justify-end"
          )}
        >
          <AlertTriangle className="size-2.5 shrink-0" />
          <span>{pct}%</span>
        </div>
      )}
    </TableCell>
  );
}

export function LineItemsTable({
  lineItemsField,
  flaggedLines,
}: {
  lineItemsField?: ExtractedField;
  flaggedLines: Map<number, "FAIL" | "UNCERTAIN">;
}) {
  const t = useTranslations("billDetail");

  const rows: LineRow[] = Array.isArray(lineItemsField?.value)
    ? lineItemsField.value
    : [];

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between gap-2">
        <CardTitle>{t("lineItemsTitle")}</CardTitle>
        {lineItemsField && (
          <span className="text-xs text-muted-foreground">
            {t("confidence", {
              pct: Math.round(lineItemsField.confidence * 100),
            })}
          </span>
        )}
      </CardHeader>
      <CardContent>
        {rows.length === 0 ? (
          <p className="text-sm text-muted-foreground">{t("lineItemsEmpty")}</p>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="w-10">{t("colLine")}</TableHead>
                <TableHead>{t("colHsn")}</TableHead>
                <TableHead className="min-w-[160px]">
                  {t("colDescription")}
                </TableHead>
                <TableHead className="text-right">{t("colQty")}</TableHead>
                <TableHead className="text-right">
                  {t("colUnitPrice")}
                </TableHead>
                <TableHead className="text-right">{t("colTaxable")}</TableHead>
                <TableHead className="text-right">{t("colCgstRate")}</TableHead>
                <TableHead className="text-right">{t("colCgst")}</TableHead>
                <TableHead className="text-right">{t("colSgstRate")}</TableHead>
                <TableHead className="text-right">{t("colSgst")}</TableHead>
                <TableHead className="text-right">{t("colIgstRate")}</TableHead>
                <TableHead className="text-right">{t("colIgst")}</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {rows.map((row, idx) => {
                const lineNum = idx + 1;
                const flag = flaggedLines.get(lineNum);
                return (
                  <TableRow
                    key={lineNum}
                    className={cn(
                      flag === "FAIL" && "bg-red-50/70",
                      flag === "UNCERTAIN" && "bg-amber-50/70"
                    )}
                  >
                    <TableCell className="font-medium text-muted-foreground">
                      {lineNum}
                    </TableCell>
                    <LineCell entry={row.hsn_code} />
                    <LineCell entry={row.description} />
                    <LineCell entry={row.quantity} alignRight />
                    <LineCell entry={row.unit_price} money alignRight />
                    <LineCell entry={row.taxable_value} money alignRight />
                    <LineCell entry={row.cgst_rate} percent alignRight />
                    <LineCell entry={row.cgst_amount} money alignRight />
                    <LineCell entry={row.sgst_rate} percent alignRight />
                    <LineCell entry={row.sgst_amount} money alignRight />
                    <LineCell entry={row.igst_rate} percent alignRight />
                    <LineCell entry={row.igst_amount} money alignRight />
                  </TableRow>
                );
              })}
            </TableBody>
          </Table>
        )}
      </CardContent>
    </Card>
  );
}
