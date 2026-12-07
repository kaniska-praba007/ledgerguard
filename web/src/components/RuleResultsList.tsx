"use client";

import { useTranslations } from "next-intl";
import { AlertTriangle, CheckCircle2, XCircle } from "lucide-react";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import type { PackRef, RuleResultView, RuleStatus } from "@/lib/api/documents";
import { cn } from "cn";

interface EvidenceLineRow {
  line: number;
  status: string;
  hsn_code?: string;
  heads_off?: string[];
  reason?: string;
}

function getNumberArray(val: unknown): number[] {
  if (!Array.isArray(val)) return [];
  return val.filter((x): x is number => typeof x === "number");
}

function getStringArray(val: unknown): string[] {
  if (!Array.isArray(val)) return [];
  return val.filter((x): x is string => typeof x === "string");
}

/** MISSING_FIELD evidence: {field name: [line numbers]}. */
function getMissingLines(val: unknown): number[] {
  if (typeof val !== "object" || val === null) return [];
  return Object.values(val).flatMap(getNumberArray);
}

function getEvidenceLines(val: unknown): EvidenceLineRow[] {
  if (!Array.isArray(val)) return [];
  return val.filter(
    (item): item is EvidenceLineRow =>
      typeof item === "object" &&
      item !== null &&
      typeof (item as { line?: unknown }).line === "number"
  );
}

/** Lines named by a failing or uncertain rule. A failure outranks an uncertainty. */
export function extractFlaggedLines(
  ruleResults: RuleResultView[]
): Map<number, "FAIL" | "UNCERTAIN"> {
  const flagged = new Map<number, "FAIL" | "UNCERTAIN">();
  const flag = (line: number, status: "FAIL" | "UNCERTAIN") => {
    if (flagged.get(line) !== "FAIL") flagged.set(line, status);
  };
  for (const rule of ruleResults) {
    const status = rule.status;
    if (status === "PASS") continue;
    const ev = rule.evidence_refs;
    const failing = getNumberArray(ev.failing_lines);
    const unconfirmed = getNumberArray(ev.unconfirmed_lines);
    if (typeof ev.line === "number") flag(ev.line, status);
    for (const n of failing) flag(n, "FAIL");
    for (const n of unconfirmed) flag(n, "UNCERTAIN");
    for (const n of getMissingLines(ev.missing_lines)) flag(n, status);
  }
  return flagged;
}

const RULE_STATUS_STYLE: Record<
  RuleStatus,
  { badgeClass: string; cardClass: string; Icon: typeof CheckCircle2 }
> = {
  PASS: {
    badgeClass: "border-emerald-300 bg-emerald-100 text-emerald-900",
    cardClass: "border-border bg-card",
    Icon: CheckCircle2,
  },
  FAIL: {
    badgeClass: "border-red-300 bg-red-100 text-red-900",
    cardClass: "border-red-300 bg-red-50/60",
    Icon: XCircle,
  },
  UNCERTAIN: {
    badgeClass: "border-amber-300 bg-amber-100 text-amber-950",
    cardClass: "border-amber-300 bg-amber-50/70",
    Icon: AlertTriangle,
  },
};

function RulePackBadge({ pack }: { pack: PackRef }) {
  const t = useTranslations("billDetail");
  const statusLabel =
    pack.status === "UNVERIFIED"
      ? t("packUnverified")
      : pack.status === "VERIFIED"
        ? t("packVerified")
        : t("packDesignChoice");

  return (
    <Badge
      variant="outline"
      className={cn(
        "font-mono text-[11px] font-normal",
        pack.status === "UNVERIFIED"
          ? "border-amber-300 bg-amber-50 text-amber-950"
          : "border-border bg-muted/60 text-muted-foreground"
      )}
    >
      {pack.id} · v{pack.version} · {statusLabel}
    </Badge>
  );
}

export function RuleResultsList({
  ruleResults,
}: {
  ruleResults: RuleResultView[];
}) {
  const t = useTranslations("billDetail");

  return (
    <Card>
      <CardHeader>
        <CardTitle>{t("rulesTitle")}</CardTitle>
        <CardDescription>{t("rulesSubtitle")}</CardDescription>
      </CardHeader>
      <CardContent>
        {ruleResults.length === 0 ? (
          <p className="text-sm text-muted-foreground">{t("rulesEmpty")}</p>
        ) : (
          <div className="space-y-3">
            {ruleResults.map((rule) => {
              const { badgeClass, cardClass, Icon } =
                RULE_STATUS_STYLE[rule.status];
              const ev = rule.evidence_refs;
              const failingLines = getNumberArray(ev.failing_lines);
              const unconfirmedLines = getNumberArray(ev.unconfirmed_lines);
              const singleLine = typeof ev.line === "number" ? ev.line : null;
              const lineDetails = getEvidenceLines(ev.lines).filter(
                (l) => l.status !== "PASS"
              );
              const flaggedFields = [
                ...getStringArray(ev.low_confidence_fields),
                ...getStringArray(ev.missing_fields),
              ];

              return (
                <div
                  key={rule.id}
                  className={cn("rounded-lg border p-4 space-y-2.5", cardClass)}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge
                        variant="outline"
                        className={cn("gap-1 font-semibold", badgeClass)}
                      >
                        <Icon className="size-3" />
                        {rule.status === "PASS"
                          ? t("rulePass")
                          : rule.status === "FAIL"
                            ? t("ruleFail")
                            : t("ruleUncertain")}
                      </Badge>
                      <span className="font-mono text-xs font-semibold text-foreground">
                        {rule.rule_id}
                      </span>
                    </div>
                    <RulePackBadge pack={rule.pack_ref} />
                  </div>

                  <p className="text-sm font-medium text-foreground">
                    {rule.message}
                  </p>

                  {(rule.expected || rule.actual) && (
                    <div className="flex flex-wrap gap-x-6 gap-y-1 text-xs text-muted-foreground">
                      {rule.expected && (
                        <span>
                          <strong className="font-medium text-foreground">
                            {t("expected")}:
                          </strong>{" "}
                          {rule.expected}
                        </span>
                      )}
                      {rule.actual && (
                        <span>
                          <strong className="font-medium text-foreground">
                            {t("actual")}:
                          </strong>{" "}
                          {rule.actual}
                        </span>
                      )}
                    </div>
                  )}

                  {/* Line-level details for failing or uncertain lines */}
                  {(singleLine !== null && rule.status !== "PASS") ||
                  failingLines.length > 0 ||
                  unconfirmedLines.length > 0 ||
                  lineDetails.length > 0 ? (
                    <div className="flex flex-wrap gap-1.5 pt-0.5 text-xs">
                      {singleLine !== null && rule.status !== "PASS" && (
                        <Badge
                          variant="outline"
                          className="border-red-300 bg-red-100/80 text-red-900"
                        >
                          {t("lineLabel", { line: singleLine })}
                        </Badge>
                      )}
                      {lineDetails.length > 0
                        ? lineDetails.map((row) => (
                            <Badge
                              key={row.line}
                              variant="outline"
                              className={cn(
                                row.status === "FAIL"
                                  ? "border-red-300 bg-red-100/80 text-red-900"
                                  : "border-amber-300 bg-amber-100/80 text-amber-950"
                              )}
                            >
                              {t("lineLabel", { line: row.line })}
                              {row.hsn_code ? ` (HSN ${row.hsn_code})` : ""}
                              {row.heads_off && row.heads_off.length > 0
                                ? `: ${row.heads_off.join(", ")}`
                                : row.reason
                                  ? `: ${row.reason}`
                                  : ""}
                            </Badge>
                          ))
                        : (
                            <>
                              {failingLines.map((ln) => (
                                <Badge
                                  key={`fail-${ln}`}
                                  variant="outline"
                                  className="border-red-300 bg-red-100/80 text-red-900"
                                >
                                  {t("lineLabel", { line: ln })}
                                </Badge>
                              ))}
                              {unconfirmedLines.map((ln) => (
                                <Badge
                                  key={`unc-${ln}`}
                                  variant="outline"
                                  className="border-amber-300 bg-amber-100/80 text-amber-950"
                                >
                                  {t("lineLabel", { line: ln })}
                                </Badge>
                              ))}
                            </>
                          )}
                    </div>
                  ) : null}

                  {flaggedFields.length > 0 && (
                    <div className="text-xs text-muted-foreground">
                      <span className="font-medium text-foreground">
                        {t("fieldsFlagged")}:
                      </span>{" "}
                      {flaggedFields.join(", ")}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
