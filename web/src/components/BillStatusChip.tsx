"use client";

import { useTranslations } from "next-intl";
import { AlertTriangle, CheckCircle2, Clock, Loader2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import type { BillStatusKey } from "@/lib/bill-status";
import { cn } from "cn";

const STATUS_STYLE: Record<
  BillStatusKey,
  { className: string; Icon: typeof Clock; spin?: boolean }
> = {
  uploaded: {
    className: "border-slate-300 bg-slate-100 text-slate-800",
    Icon: Clock,
  },
  reading: {
    className: "border-sky-300 bg-sky-100 text-sky-900",
    Icon: Loader2,
    spin: true,
  },
  checked: {
    className: "border-emerald-300 bg-emerald-100 text-emerald-900",
    Icon: CheckCircle2,
  },
  needs_you: {
    className: "border-amber-300 bg-amber-100 text-amber-950",
    Icon: AlertTriangle,
  },
};

export function BillStatusChip({ status }: { status: BillStatusKey }) {
  const t = useTranslations("status");
  const { className, Icon, spin } = STATUS_STYLE[status];

  return (
    <Badge variant="outline" className={cn("gap-1 font-medium", className)}>
      <Icon className={cn("size-3", spin && "animate-spin")} />
      {t(status)}
    </Badge>
  );
}
