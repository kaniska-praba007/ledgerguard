"use client";

import { KaavalMascot, type KaavalVariant } from "./KaavalMascot";
import { Sheet } from "./Sheet";

/**
 * Kaaval's bottom sheet (<dialog> via Sheet): pairs a Kaaval pose with structured explanation
 * and actions. Never uses window.alert or window.confirm.
 */
export function KaavalSheet({
  open,
  onClose,
  title,
  pose = "head",
  children,
}: {
  open: boolean;
  onClose: () => void;
  title: React.ReactNode;
  pose?: KaavalVariant;
  children: React.ReactNode;
}) {
  return (
    <Sheet
      open={open}
      onClose={onClose}
      title={
        <span className="flex items-center gap-2.5">
          <KaavalMascot variant={pose} size={pose === "head" ? "sm" : "md"} />
          <span>{title}</span>
        </span>
      }
    >
      {children}
    </Sheet>
  );
}
