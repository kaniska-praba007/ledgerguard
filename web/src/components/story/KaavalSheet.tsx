"use client";

import { KaavalMascot, type KaavalVariant } from "./KaavalMascot";
import { Sheet } from "./Sheet";
import { StoryButton } from "./StoryButton";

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
  modal = true,
}: {
  open: boolean;
  onClose: () => void;
  title: React.ReactNode;
  pose?: KaavalVariant;
  children: React.ReactNode;
  modal?: boolean;
}) {
  return (
    <Sheet
      open={open}
      onClose={onClose}
      modal={modal}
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

/**
 * In-app confirmation sheet used before act() for approvals (never window.alert/confirm).
 * Explains exactly what will happen next before the human confirms.
 */
export function KaavalConfirmSheet({
  open,
  onClose,
  onConfirm,
  title,
  description,
  confirmLabel,
  cancelLabel,
  pose = "watch",
  busy = false,
}: {
  open: boolean;
  onClose: () => void;
  onConfirm: () => void | Promise<void>;
  title: string;
  description: string;
  confirmLabel: string;
  cancelLabel: string;
  pose?: KaavalVariant;
  busy?: boolean;
}) {
  return (
    <KaavalSheet open={open} onClose={onClose} title={title} pose={pose}>
      <div className="space-y-4">
        <p className="text-base leading-relaxed text-ink">{description}</p>
        <div className="flex flex-wrap justify-end gap-2 border-t border-paper-edge pt-3">
          <StoryButton variant="quiet" disabled={busy} onClick={onClose}>
            {cancelLabel}
          </StoryButton>
          <StoryButton
            variant="primary"
            disabled={busy}
            onClick={() => void onConfirm()}
          >
            {confirmLabel}
          </StoryButton>
        </div>
      </div>
    </KaavalSheet>
  );
}
